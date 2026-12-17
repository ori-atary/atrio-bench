"""A whole run against the fake runtime: launch, stops, collection, and the key kept out."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from driver.config import parse_config
from driver.credential import KeySource
from driver.run import (AcceptanceHook, Continuation, Run, Turn)
from driver.tests.fakes import (FAKE_KEY, FakeClock, FakeRuntime, FakeSession, fixture_json,
                                fixture_lines)
from driver.tests.test_config import base, raw


class FakeKeySource(KeySource):
    def get_key(self) -> str:
        return FAKE_KEY


class Accepts(AcceptanceHook):
    def task_accepted(self, ctx):
        return True


class AnswerOnce(Continuation):
    """Resumes the session once with a scripted answer, then nothing."""

    def __init__(self):
        self.done = False

    def next_turn(self, ctx, last_result):
        if self.done:
            return None
        self.done = True
        return Turn(prompt="Use the second option.", resume_session=last_result["session_id"],
                    answer={"run": ctx.config.run_id, "n": 1, "question": last_result["result"],
                            "reply": "Use the second option.", "fallback": False})


class RunTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.clock = FakeClock()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_with(self, sessions, cfg_over=None, **kw):
        self.cfg = parse_config(raw(base(**(cfg_over or {}))))
        self.rt = FakeRuntime(self.clock, sessions, **kw.pop("rt", {}))
        self.summary = Run(self.cfg, self.rt, FakeKeySource(), self.tmp, clock=self.clock,
                           **kw).execute()
        self.dir = self.tmp / self.cfg.run_id
        self.log = [json.loads(l) for l in
                    (self.dir / "driver.jsonl").read_text(encoding="utf-8").splitlines()]
        return self.summary

    def events(self, kind):
        return [e for e in self.log if e["event"] == kind]

    def assert_no_key_anywhere(self):
        for p in self.dir.rglob("*"):
            if p.is_file():
                self.assertNotIn(FAKE_KEY.encode(), p.read_bytes(), str(p))

    # -- the plain arm --------------------------------------------------------------------------
    def test_plain_arm_stops_at_the_session_end_and_collects(self):
        s = self.run_with([FakeSession(fixture_lines("stream_plain.jsonl"))])
        self.assertEqual(s["stop"]["reason"], "session_end")
        self.assertEqual(s["tokens"]["total_tokens"], 16870)
        self.assertEqual((self.dir / "config.json").read_bytes(), self.cfg.raw)
        self.assertEqual(len((self.dir / "sessions/01/stream.jsonl").read_text().splitlines()), 6)
        self.assertEqual(json.loads((self.dir / "sessions/01/results.json").read_text())[0]
                         ["session_id"], "sess-aaaa")
        self.assertTrue((self.dir / "repo.bundle").is_file())
        self.assertEqual(s["sessions"][0]["transcript"], "transcripts/-work-repo/sess-aaaa.jsonl")
        self.assertEqual(s["cli_version"], "9.9.9 (fake)")
        self.assertEqual([e["event"] for e in self.log],
                         ["container_started", "settings_written", "cli_version", "launch",
                          "session_end", "stop", "collect", "container_removed", "secret_check"])
        self.assertTrue(all("ts" in e for e in self.log))
        self.assertTrue(self.rt.removed)
        self.assert_no_key_anywhere()

    def test_launch_line_env_and_settings(self):
        self.run_with([FakeSession(fixture_lines("stream_plain.jsonl"))])
        _, argv, env, secret_env, workdir = self.rt.stream_calls()[0]
        cli = argv[argv.index("claude"):]
        self.assertEqual(cli, ["claude", "-p", "--output-format", "stream-json", "--verbose",
                               "--model", "sonnet", "--max-budget-usd", "20", "Solve the task."])
        self.assertNotIn("--permission-mode", argv)
        self.assertEqual(env["CLAUDE_CONFIG_DIR"], "/tmp/atrio-bench-cc-config/smoke-001")
        self.assertEqual(env["CLAUDE_CODE_SUBPROCESS_ENV_SCRUB"], "1")
        self.assertEqual(secret_env, {"ANTHROPIC_API_KEY": FAKE_KEY})
        self.assertNotIn(FAKE_KEY, " ".join(argv))
        self.assertEqual(workdir, "/work/repo")
        settings = json.loads(self.rt.files["/tmp/atrio-bench-cc-config/smoke-001/settings.json"])
        self.assertEqual(settings["permissions"]["defaultMode"], "bypassPermissions")
        self.assertEqual(self.events("launch")[0]["argv"], cli)

    def test_each_run_has_its_own_config_folder(self):
        self.run_with([FakeSession(fixture_lines("stream_plain.jsonl"))])
        first = self.rt.stream_calls()[0][2]["CLAUDE_CONFIG_DIR"]
        self.run_with([FakeSession(fixture_lines("stream_plain.jsonl"))],
                      {"run_id": "smoke-002"})
        self.assertNotEqual(first, self.rt.stream_calls()[0][2]["CLAUDE_CONFIG_DIR"])

    # -- the stops ------------------------------------------------------------------------------
    def test_wall_clock_stop_sends_sigint_and_keeps_the_last_result(self):
        lines = fixture_lines("stream_plain.jsonl")
        s = self.run_with([FakeSession(lines[:3], after="hang", on_signal_lines=[lines[-1]])],
                          {"wall_clock_limit_s": 100})
        self.assertEqual(s["stop"]["reason"], "wall_clock")
        self.assertEqual(self.rt.handles[0].signals, ["INT"])
        self.assertEqual(s["tokens"]["total_tokens"], 16870)
        self.assertEqual(self.events("stop")[0]["reason"], "wall_clock")
        self.assertGreaterEqual(self.events("stop")[0]["elapsed_s"], 100)

    def test_sigterm_after_the_grace_when_sigint_is_ignored(self):
        lines = fixture_lines("stream_plain.jsonl")
        s = self.run_with([FakeSession(lines[:3], after="hang", responds_to=("TERM",))],
                          {"wall_clock_limit_s": 100, "interrupt_grace_s": 5})
        self.assertEqual(self.rt.handles[0].signals, ["INT", "TERM"])
        self.assertEqual(s["stop"]["reason"], "wall_clock")
        # No result came: the session's figure is the live lower bound, and it says so.
        sess = s["tokens"]["sessions"]["sess-aaaa"]
        self.assertEqual(sess["tokens"], 6210)
        self.assertIn("lower bound", sess["source"])

    def test_token_safety_stop_fires_inside_a_turn(self):
        s = self.run_with([FakeSession(fixture_lines("stream_plain.jsonl"), after="hang")],
                          {"token_safety_stop": 10000})
        self.assertEqual(s["stop"]["reason"], "token_safety_stop")
        self.assertTrue(s["stop"]["includes_live_estimate"])
        self.assertEqual(s["stop"]["at_tokens"], 12530)
        self.assertEqual(self.rt.handles[0].signals, ["INT"])

    def test_token_safety_stop_on_a_result(self):
        s = self.run_with([FakeSession(fixture_lines("stream_plain.jsonl"))],
                          {"token_safety_stop": 15000})
        self.assertEqual(s["stop"]["reason"], "token_safety_stop")
        self.assertEqual(s["stop"]["at_tokens"], 16870)

    def test_acceptance_hook_stops_the_run(self):
        s = self.run_with([FakeSession(fixture_lines("stream_plain.jsonl"))],
                          acceptance=Accepts())
        self.assertEqual(s["stop"]["reason"], "task_accepted")

    def test_an_answer_resumes_the_session_and_is_logged(self):
        resumed = json.dumps(fixture_json("result_resumed.json"))
        s = self.run_with([FakeSession(fixture_lines("stream_plain.jsonl")),
                           FakeSession([resumed])], continuation=AnswerOnce())
        self.assertEqual(s["stop"]["reason"], "session_end")
        argv2 = self.rt.stream_calls()[1][1]
        self.assertEqual(argv2[-3:], ["--resume", "sess-aaaa", "Use the second option."])
        answer = self.events("answer")[0]
        self.assertEqual((answer["n"], answer["reply"]), (1, "Use the second option."))
        self.assertEqual(s["tokens"]["total_tokens"], 18975)  # latest figure, not 16870 + 18975
        self.assertEqual(len(self.events("launch")), 2)

    def test_an_error_still_collects_and_removes(self):
        s = self.run_with([], rt={"fail_stream": True})
        self.assertEqual(s["stop"]["reason"], "error")
        self.assertTrue((self.dir / "repo.bundle").is_file())
        self.assertTrue(self.rt.removed)

    # -- the key --------------------------------------------------------------------------------
    def test_the_key_is_kept_out_of_every_record(self):
        lines = fixture_lines("stream_plain.jsonl")
        leak = json.dumps({"type": "assistant", "session_id": "sess-aaaa",
                           "message": {"id": "m-x", "content": f"env shows {FAKE_KEY}"}})
        s = self.run_with(
            [FakeSession(lines[:2] + [leak] + lines[2:])],
            rt={"bundle": b"PACK\x00\xff" + FAKE_KEY.encode(),
                "transcripts": {"-work-repo/sess-aaaa.jsonl":
                                f'{{"text":"{FAKE_KEY}"}}\n'.encode()}})
        self.assert_no_key_anywhere()
        self.assertIn("[REDACTED]", (self.dir / "sessions/01/stream.jsonl").read_text())
        self.assertFalse((self.dir / "repo.bundle").exists())
        found = {e["file"]: e["action"] for e in self.events("secret_found")}
        self.assertEqual(found, {"repo.bundle": "dropped: binary file",
                                 "transcripts/-work-repo/sess-aaaa.jsonl": "redacted"})
        self.assertTrue(self.events("secret_check")[0]["clean"])
        self.assertEqual(s["collected"]["repo.bundle"], "dropped")

    def test_a_config_holding_the_key_is_refused(self):
        cfg = parse_config(raw(base(prompt=f"use {FAKE_KEY}")))
        with self.assertRaises(ValueError):
            Run(cfg, FakeRuntime(self.clock, []), FakeKeySource(), self.tmp,
                clock=self.clock).execute()
        self.assertFalse((self.tmp / cfg.run_id).exists())

    def test_an_existing_run_folder_is_not_overwritten(self):
        (self.tmp / "smoke-001").mkdir()
        cfg = parse_config(raw(base()))
        with self.assertRaises(FileExistsError):
            Run(cfg, FakeRuntime(self.clock, []), FakeKeySource(), self.tmp,
                clock=self.clock).execute()


if __name__ == "__main__":
    unittest.main()
