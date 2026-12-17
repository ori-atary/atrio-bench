"""A whole run against the fake runtime: launch, stops, collection, and the key kept out."""

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from driver.config import parse_config
from driver.credential import EnvKeySource, KeySource
from driver.run import (SETTINGS_PATH, AcceptanceHook, Continuation, Run, Turn)
from driver.tests.fakes import (FAKE_KEY, FakeClock, FakeRuntime, FakeSession, fixture_json,
                                fixture_lines)
from driver.tests.test_config import base, raw


class FakeKeySource(KeySource):
    def __init__(self, key: str = FAKE_KEY) -> None:
        self.key = key

    def get_key(self) -> str:
        return self.key


class Scripted(Continuation):
    """Returns the given turns in order, then nothing; keeps what it was called with."""

    def __init__(self, *turns):
        self.turns = list(turns)
        self.seen = []

    def next_turn(self, ctx, last_result):
        self.seen.append(last_result)
        return self.turns.pop(0) if self.turns else None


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

    def run_with(self, sessions, cfg_over=None, key=FAKE_KEY, **kw):
        self.cfg = parse_config(raw(base(**(cfg_over or {}))))
        self.rt = FakeRuntime(self.clock, sessions, **kw.pop("rt", {}))
        self.dir = self.tmp / self.cfg.run_id
        try:
            self.summary = Run(self.cfg, self.rt, FakeKeySource(key), self.tmp, clock=self.clock,
                               **kw).execute()
        finally:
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
                         ["container_started", "agent_user", "settings_written", "cli_version",
                          "launch",
                          "session_end", "stop", "collect", "container_removed", "secret_check"])
        self.assertTrue(all("ts" in e for e in self.log))
        self.assertTrue(self.rt.removed)
        self.assert_no_key_anywhere()

    def test_launch_line_env_and_settings(self):
        self.run_with([FakeSession(fixture_lines("stream_plain.jsonl"))])
        _, argv, env, secret_env, workdir = self.rt.stream_calls()[0]
        cli = argv[argv.index("claude"):]
        self.assertEqual(cli, ["claude", "-p", "--output-format", "stream-json", "--verbose",
                               "--model", "sonnet", "--max-budget-usd", "20",
                               "--settings", "/etc/atrio-bench/settings.json",
                               "--", "Solve the task."])
        self.assertNotIn("--permission-mode", argv)
        self.assertEqual(env["CLAUDE_CONFIG_DIR"], "/tmp/atrio-bench-cc-config/smoke-001")
        self.assertEqual(env["CLAUDE_CODE_SUBPROCESS_ENV_SCRUB"], "1")
        self.assertEqual(secret_env, {"ANTHROPIC_API_KEY": FAKE_KEY})
        self.assertNotIn(FAKE_KEY, " ".join(argv))
        self.assertEqual(workdir, "/work/repo")
        # The settings are written as root, outside the agent-writable CLAUDE_CONFIG_DIR.
        settings = json.loads(self.rt.files[SETTINGS_PATH])
        self.assertEqual(self.rt.file_owner[SETTINGS_PATH], "0")
        self.assertFalse(SETTINGS_PATH.startswith("/tmp/atrio-bench-cc-config"))
        self.assertEqual(settings["permissions"]["defaultMode"], "bypassPermissions")
        self.assertEqual(settings["permissions"]["deny"], ["Read(//proc/**)"])
        self.assertEqual(self.events("launch")[0]["argv"], cli)

    def test_a_prompt_beginning_with_a_dash_is_not_a_flag(self):
        self.run_with([FakeSession(fixture_lines("stream_plain.jsonl"))],
                      {"prompt": "--help is not what I mean"})
        argv = self.rt.stream_calls()[0][1]
        self.assertEqual(argv[-2:], ["--", "--help is not what I mean"])

    def test_a_root_agent_user_is_refused_before_any_launch(self):
        s = self.run_with([FakeSession(fixture_lines("stream_plain.jsonl"))],
                          {"container_user": "agent"}, rt={"uid": "0"})
        self.assertEqual(s["stop"]["reason"], "error")
        self.assertIn("root", s["stop"]["error"])
        self.assertEqual(self.rt.stream_calls(), [])
        self.assertTrue(self.rt.removed)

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
        self.assertEqual(argv2[-4:], ["--resume", "sess-aaaa", "--", "Use the second option."])
        answer = self.events("answer")[0]
        self.assertEqual((answer["n"], answer["reply"]), (1, "Use the second option."))
        self.assertEqual(s["tokens"]["total_tokens"], 18975)  # latest figure, not 16870 + 18975
        self.assertEqual(len(self.events("launch")), 2)

    def test_sigkill_inside_the_container_before_the_local_kill(self):
        lines = fixture_lines("stream_plain.jsonl")
        s = self.run_with([FakeSession(lines[:3], after="hang", responds_to=())],
                          {"wall_clock_limit_s": 100, "interrupt_grace_s": 5})
        self.assertEqual(self.rt.handles[0].signals, ["INT", "TERM", "KILL"])
        self.assertTrue(self.rt.handles[0].killed)
        self.assertEqual([e["signal"] for e in self.events("signal")],
                         ["SIGINT", "SIGTERM", "SIGKILL", "local kill"])
        self.assertEqual(s["stop"]["reason"], "wall_clock")

    def test_an_interruption_ends_the_session_and_removes_the_container(self):
        lines = fixture_lines("stream_plain.jsonl")
        with self.assertRaises(KeyboardInterrupt):
            self.run_with([FakeSession(lines[:3], after="hang",
                                       raise_after=KeyboardInterrupt())])
        h = self.rt.handles[0]
        self.assertEqual(h.signals, ["KILL"])  # the session inside the container is killed
        self.assertTrue(h.killed)              # and the local client
        self.assertTrue(self.rt.removed)
        self.assertEqual(self.rt.calls[-1], ("stop_and_remove", "fake-container"))
        summary = json.loads((self.dir / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["stop"], {"reason": "interrupted", "error": "KeyboardInterrupt"})
        self.assertTrue((self.dir / "repo.bundle").is_file())
        self.assert_no_key_anywhere()

    def test_a_system_exit_between_sessions_still_removes_the_container(self):
        class Exits(Continuation):
            def next_turn(self, ctx, last_result):
                raise SystemExit(3)
        with self.assertRaises(SystemExit):
            self.run_with([FakeSession(fixture_lines("stream_plain.jsonl"))], continuation=Exits())
        self.assertTrue(self.rt.removed)
        self.assertEqual(self.rt.handles[0].signals, [])  # no session was running

    # -- error results ---------------------------------------------------------------------------
    def _with_result(self, **fields):
        lines = fixture_lines("stream_plain.jsonl")
        r = json.loads(lines[-1])
        r.update(fields)
        return lines[:-1] + [json.dumps(r)]

    def test_a_budget_result_is_a_stop_of_its_own_and_not_answered(self):
        cont = Scripted(Turn(prompt="answer", resume_session="sess-aaaa"))
        s = self.run_with([FakeSession(self._with_result(subtype="error_max_budget_usd",
                                                         is_error=True))], continuation=cont)
        self.assertEqual(s["stop"], {"reason": "max_budget_usd", "session": 1,
                                     "subtype": "error_max_budget_usd", "is_error": True})
        self.assertEqual(cont.seen, [])
        self.assertEqual(len(self.rt.stream_calls()), 1)
        self.assertEqual(self.events("answer"), [])
        self.assertEqual(self.events("stop")[0]["reason"], "max_budget_usd")
        rec = s["sessions"][0]
        self.assertEqual((rec["result_subtype"], rec["result_is_error"]),
                         ("error_max_budget_usd", True))

    def test_an_error_result_is_a_stop_of_its_own(self):
        for fields in ({"subtype": "error_max_turns"}, {"subtype": "error_during_execution"},
                       {"subtype": "success", "is_error": True}):
            with self.subTest(fields=fields):
                shutil.rmtree(self.tmp / "smoke-001", ignore_errors=True)
                cont = Scripted(Turn(prompt="answer", resume_session="sess-aaaa"))
                s = self.run_with([FakeSession(self._with_result(**fields))], continuation=cont)
                self.assertEqual(s["stop"]["reason"], "error_result")
                self.assertEqual(s["stop"]["subtype"], fields["subtype"])
                self.assertEqual(cont.seen, [])

    def test_a_session_with_no_result_is_a_stop_of_its_own(self):
        cont = Scripted(Turn(prompt="answer", resume_session="sess-aaaa"))
        s = self.run_with([FakeSession(fixture_lines("stream_plain.jsonl")[:-1])],
                          continuation=cont)
        self.assertEqual(s["stop"], {"reason": "no_result", "session": 1})
        self.assertEqual(cont.seen, [])

    # -- the budget across resumes, and the token sum over sessions ------------------------------
    def test_multi_session_sum_and_budget_carried_across_resumes(self):
        # Hand-worked: sess-aaaa 16870 after launch 1 (0.05 USD), 18975 cumulative after its
        # resume (0.08 USD); sess-bbbb 4958 (0.02 USD). Run total 18975 + 4958 = 23933, not
        # 16870 + 18975 + 4958. Launch budgets: 20, 20 - 0.05, 20 - 0.08.
        cont = Scripted(Turn(prompt="Use the second option.", resume_session="sess-aaaa"),
                        Turn(prompt="Check the work."))
        s = self.run_with([FakeSession(fixture_lines("stream_plain.jsonl")),
                           FakeSession([json.dumps(fixture_json("result_resumed.json"))]),
                           FakeSession(fixture_lines("stream_session_b.jsonl"))],
                          continuation=cont)
        self.assertEqual(s["stop"], {"reason": "session_end", "session": 3})
        self.assertEqual(s["tokens"]["total_tokens"], 23933)
        self.assertEqual({k: v["tokens"] for k, v in s["tokens"]["sessions"].items()},
                         {"sess-aaaa": 18975, "sess-bbbb": 4958})
        recs = s["sessions"]
        self.assertEqual([r["session_tokens_cumulative"] for r in recs], [16870, 18975, 4958])
        self.assertEqual([r["launch_tokens"] for r in recs], [16870, 2105, 4958])
        self.assertEqual(sum(r["launch_tokens"] for r in recs), s["tokens"]["total_tokens"])
        self.assertNotIn("tokens", recs[0])
        budgets = [c[1][c[1].index("--max-budget-usd") + 1] for c in self.rt.stream_calls()]
        self.assertEqual(budgets, ["20", "19.95", "19.92"])
        self.assertEqual([e["max_budget_usd"] for e in self.events("launch")], [20, 19.95, 19.92])
        self.assertAlmostEqual(s["tokens"]["spent_usd"], 0.10)
        self.assertEqual(s["tokens"]["warnings"], [])

    def test_no_launch_once_the_run_budget_is_spent(self):
        cont = Scripted(Turn(prompt="Use the second option.", resume_session="sess-aaaa"))
        s = self.run_with([FakeSession(fixture_lines("stream_plain.jsonl"))],
                          {"max_budget_usd": 0.05}, continuation=cont)
        self.assertEqual(s["stop"], {"reason": "max_budget_usd", "limit_usd": 0.05,
                                     "spent_usd": 0.05})
        self.assertEqual(len(self.rt.stream_calls()), 1)

    def test_a_resumed_figure_not_above_the_last_is_warned(self):
        # As on Claude Code before v2.1.277: the resumed result holds only its own launch.
        own = dict(fixture_json("result_resumed.json"),
                   modelUsage={"main-model-id": {"inputTokens": 5, "outputTokens": 100,
                                                 "cacheReadInputTokens": 2000,
                                                 "cacheCreationInputTokens": 0}})
        s = self.run_with([FakeSession(fixture_lines("stream_plain.jsonl")),
                           FakeSession([json.dumps(own)])], continuation=AnswerOnce())
        self.assertTrue(any("resumed launch 2" in w and "2.1.277" in w
                            for w in s["tokens"]["warnings"]))

    def test_an_old_cli_version_is_warned(self):
        s = self.run_with([FakeSession(fixture_lines("stream_plain.jsonl"))],
                          rt={"cli_version": "2.1.276 (Claude Code)"})
        self.assertTrue(any("2.1.277 or later" in w for w in s["tokens"]["warnings"]))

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

    def test_the_key_is_stripped_before_use_and_before_redaction(self):
        lines = fixture_lines("stream_plain.jsonl")
        leak = json.dumps({"type": "assistant", "session_id": "sess-aaaa",
                           "message": {"id": "m-x", "content": f"echo shows {FAKE_KEY}"}})
        self.run_with([FakeSession(lines[:2] + [leak] + lines[2:])], key=f"  {FAKE_KEY} \n")
        self.assertEqual(self.rt.stream_calls()[0][3], {"ANTHROPIC_API_KEY": FAKE_KEY})
        self.assert_no_key_anywhere()
        self.assertIn("[REDACTED]", (self.dir / "sessions/01/stream.jsonl").read_text())

    def test_the_env_key_source_strips_the_key(self):
        with mock.patch.dict(os.environ, {"ATRIO_BENCH_TEST_KEY": f"{FAKE_KEY}\r\n"}):
            self.assertEqual(EnvKeySource("ATRIO_BENCH_TEST_KEY").get_key(), FAKE_KEY)
        with mock.patch.dict(os.environ, {"ATRIO_BENCH_TEST_KEY": " \n"}):
            with self.assertRaises(RuntimeError):
                EnvKeySource("ATRIO_BENCH_TEST_KEY").get_key()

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
