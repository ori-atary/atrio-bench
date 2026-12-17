"""ChainSWE's adapter: tasks, the leak-free repository, the chain, predictions and scoring.

The chain runs against the fake runtime. The repository's shell steps also run for real, against
local git repositories made in a temporary folder, when ``sh`` and ``git`` are on the path; they
are skipped otherwise. Nothing here starts a container, runs ChainSWE's code or uses the network.
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from driver.benchmarks import chainswe as cs
from driver.config import ConfigError, parse_config
from driver.credential import KeySource
from driver.runtime import ExecResult
from driver.tests.fakes import (FAKE_KEY, FIXTURES, FakeClock, FakeRuntime, FakeSession,
                                fixture_lines)

ROWS = FIXTURES / "chainswe_rows.jsonl"
CID = "owner_proj_20240101_0000000000000000"
H = ["%040x" % (0xA0 + i) for i in range(6)]  # commit ids the fake hands out, in order


def seq():
    return cs.load_sequence(ROWS, CID)


def chain_cfg(**over) -> dict:
    d = {"chain_id": "chain-001", "dataset_file": "chainswe_rows.jsonl", "split": "len_3",
         "continuous_id": CID, "arm": "plain", "arm_kind": "single", "model": "sonnet",
         "permission_mode": "bypassPermissions", "container_user": "agent",
         "step_wall_clock_limit_s": 1800, "token_safety_stop": 1000000, "max_budget_usd": 20}
    d.update(over)
    return d


def raw(d):
    return json.dumps(d, indent=1).encode("utf-8")


class Key(KeySource):
    def get_key(self):
        return FAKE_KEY


def with_result(**fields):
    lines = fixture_lines("stream_plain.jsonl")
    r = json.loads(lines[-1])
    r.update(fields)
    return lines[:-1] + [json.dumps(r)]


class ChainFake(FakeRuntime):
    """The fake runtime, plus answers to the adapter's shell steps, told apart by ``$0``.

    ``lingering`` holds the processes the agent left running: each is called on every command
    the driver runs in the container, as a process left behind keeps working while the driver
    does, and the process check lists one pid for each. A restart ends them all, as a container's
    stop ends every process in it, unless ``restart_kills`` is false."""

    def __init__(self, clock, sessions, **kw):
        super().__init__(clock, sessions, **kw)
        self.answers = {}
        self.heads = list(H[1:])
        self.diffs = []
        self.copied = {}
        self.workdir = "/"
        self.lingering = []
        self.restart_kills = True
        self.bundles = []

    def restart(self, container):
        super().restart(container)
        if self.restart_kills:
            self.lingering.clear()

    def step_calls(self, name=None):
        return [c for c in self.calls if c[0] == "step" and (name is None or c[1] == name)]

    def exec(self, container, argv, env=None, secret_env=None, user=None, workdir=None,
             timeout=None):
        for proc in list(self.lingering):
            proc(self)
        if argv[:2] == ["sh", "-c"] and len(argv) > 3 and argv[3].startswith("atrio-bench-"):
            name = argv[3][len("atrio-bench-"):]
            self.calls.append(("step", name, list(argv[4:]), user))
            a = self.answers.get(name)
            if callable(a):
                return a(argv[4:])
            if a is not None:
                return a
            if name == "rebuild":
                return ExecResult(0, f"{'e' * 40} {'e' * 40} {H[0]}\n", "")
            if name == "end":
                return ExecResult(0, self.heads.pop(0) + "\n", "")
            if name == "diff":
                return ExecResult(0, self.diffs.pop(0) if self.diffs else "", "")
            if name == "agent-processes":
                return ExecResult(0, "".join(f"{4242 + i}\n" for i in range(len(self.lingering))),
                                  "")
            if name == "bundle":
                refs = argv[6:]
                self.bundles.append(refs)
                return ExecResult(0, "".join(f"{x.split('=')[1]} {cs.CHAIN_REFS}{x.split('=')[0]}\n"
                                             for x in refs), "")
            return ExecResult(0, "", "")
        if argv == ["pwd"]:
            return ExecResult(0, self.workdir + "\n", "")
        return super().exec(container, argv, env, secret_env, user, workdir, timeout)

    def copy_out(self, container, container_path, local_path):
        if container_path == cs.CHAIN_BUNDLE_PATH:
            self.calls.append(("copy_out", container_path, local_path))
            Path(local_path).write_bytes(f"bundle {len(self.bundles)}".encode())
            return
        super().copy_out(container, container_path, local_path)

    def copy_in(self, container, local_path, container_path):
        super().copy_in(container, local_path, container_path)
        for p in Path(local_path).iterdir():
            self.copied[p.name] = p.read_text(encoding="utf-8")


# -- tasks ----------------------------------------------------------------------------------------
class TaskTest(unittest.TestCase):
    def test_a_row_is_read_in_list_order_with_its_fields(self):
        s = seq()
        self.assertEqual((s.repo, s.docker_image, s.source), ("owner/proj",
                                                              "example/proj-image:frozen",
                                                              "swebench"))
        self.assertEqual([b.instance_id for b in s.bugs],
                         ["owner__proj-101", "owner__proj-102", "owner__proj-103"])
        self.assertTrue(s.bugs[1].problem_statement.startswith("Bug 2: division by zero"))
        self.assertEqual(len(s.sha256), 64)

    def test_the_rows_api_answer_is_read_and_a_truncated_row_refused(self):
        row = json.loads(ROWS.read_text(encoding="utf-8").splitlines()[1])
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        api = {"features": [], "rows": [{"row_idx": 0, "row": row, "truncated_cells": []}]}
        (tmp / "a.json").write_text(json.dumps(api), encoding="utf-8")
        self.assertEqual(cs.load_sequence(tmp / "a.json", CID).continuous_id, CID)
        api["rows"][0]["truncated_cells"] = ["bug_fixes"]
        (tmp / "b.json").write_text(json.dumps(api), encoding="utf-8")
        with self.assertRaises(cs.ChainSWEError):
            cs.load_sequence(tmp / "b.json", CID)

    def test_a_missing_sequence_is_refused(self):
        with self.assertRaises(cs.ChainSWEError):
            cs.load_sequence(ROWS, "no-such-sequence")

    def test_bad_rows_are_refused(self):
        good = seq().row
        cases = {
            "order disagrees": lambda r: r["bug_fixes"][0].update(order=2),
            "ids disagree": lambda r: r["swebench_instance_ids"].reverse(),
            "length disagrees": lambda r: r.update(length=4),
            "missing test_patch": lambda r: r["bug_fixes"][1].pop("test_patch"),
            "F2P not a list": lambda r: r["bug_fixes"][2].update(FAIL_TO_PASS="t"),
            "empty problem": lambda r: r["bug_fixes"][0].update(problem_statement="  "),
            "no bugs": lambda r: r.update(bug_fixes=[]),
            "bad base": lambda r: r.update(base_commit="HEAD"),
        }
        for name, change in cases.items():
            with self.subTest(name):
                r = json.loads(json.dumps(good))
                change(r)
                with self.assertRaises(cs.ChainSWEError):
                    cs.parse_row(r)

    def test_the_repository_folder_follows_the_runner_and_scorer_rule(self):
        s = seq()
        self.assertEqual(cs.detect_repo_dir(s, "/elsewhere"), "/testbed")  # cd in test_cmds
        r = json.loads(json.dumps(s.row))
        r["bug_fixes"][0]["test_cmds"] = "pytest -rA tests"
        s2 = cs.parse_row(r)
        self.assertEqual(cs.detect_repo_dir(s2, "/app/src"), "/app/src")
        self.assertEqual(cs.detect_repo_dir(s2, "/"), "/testbed")
        r["source"] = "swebench-pro"
        self.assertEqual(cs.detect_repo_dir(cs.parse_row(r), None), "/app")

    def test_the_split_is_a_config_value_and_checked(self):
        self.assertEqual(cs.parse_chain_config(raw(chain_cfg(split="unique"))).split, "unique")
        for over in ({"split": "test"}, {"mode": "interleaved"}, {"container_user": "root"},
                     {"container_user": "0:0"}, {"container_user": "--from=0 x"},
                     {"token_safety_stop": None},
                     {"patch_source": "working_tree"}, {"arm_kind": "both"},
                     {"arm_kind": None}, {"repo_dir": "testbed"}):
            with self.subTest(over):
                with self.assertRaises(ConfigError):
                    cs.parse_chain_config(raw(chain_cfg(**over)))
        c = cs.parse_chain_config(raw(chain_cfg(token_safety_stop=None, smoke_run=True)))
        self.assertIsNone(c.token_safety_stop)

    def test_the_rows_url_names_the_split_and_fetches_nothing(self):
        self.assertIn("split=len_4", cs.rows_api_url("len_4", 100, 50))
        with self.assertRaises(cs.ChainSWEError):
            cs.rows_api_url("train")

    def test_each_step_config_carries_the_bugs_own_text_and_what_is_left(self):
        s, c = seq(), cs.parse_chain_config(raw(chain_cfg()))
        rc = parse_config(cs.step_config(c, s, s.bugs[1], "/testbed", 1234, 5.5))
        self.assertEqual(rc.prompt, s.bugs[1].problem_statement)
        self.assertEqual((rc.run_id, rc.task_id, rc.image), ("step-02", "owner__proj-102",
                                                             "example/proj-image:frozen"))
        self.assertEqual((rc.token_safety_stop, rc.max_budget_usd, rc.wall_clock_limit_s),
                         (1234, 5.5, 1800.0))

    def test_a_prompt_too_long_for_one_argument_is_refused(self):
        s, c = seq(), cs.parse_chain_config(raw(chain_cfg()))
        r = json.loads(json.dumps(s.row))
        r["bug_fixes"][0]["problem_statement"] = "x" * (cs.MAX_PROMPT_BYTES + 1)
        s2 = cs.parse_row(r)
        with self.assertRaises(cs.ChainSWEError):
            cs.step_config(c, s2, s2.bugs[0], "/testbed", None, 1)


# -- the leak-free repository, against the fake ---------------------------------------------------
class RepositoryStepsTest(unittest.TestCase):
    def setUp(self):
        self.rt = ChainFake(FakeClock(), [])
        self.seq = seq()

    def prepare(self):
        return cs.prepare_repository(self.rt, "fake-container", self.seq, "/testbed", "agent")

    def test_the_steps_their_order_and_their_users(self):
        rec = self.prepare()
        self.assertEqual([(c[1], c[3]) for c in self.rt.step_calls()], [
            ("chown", "0"), ("rebuild", "agent"), ("other-repos", "0"),
            ("leakcheck-clear", "0"), ("leakcheck-lock", "0"), ("leakcheck", "0"),
            ("leakcheck-remove", "0")])
        self.assertEqual(self.rt.step_calls("chown")[0][2], ["agent", "/testbed"])
        self.assertEqual(self.rt.step_calls("rebuild")[0][2], ["/testbed", self.seq.base_commit])
        self.assertEqual(rec["task_head"], H[0])
        # The patches went into the root-only folder, which was locked before the check and
        # removed after it.
        copies = [c for c in self.rt.calls if c[0] == "copy_in"]
        self.assertEqual([c[2] for c in copies], [cs.LEAKCHECK_DIR])
        self.assertEqual(self.rt.copied["test-1.patch"], self.seq.bugs[1].row["test_patch"])
        self.assertEqual(self.rt.copied["gold-2.patch"], self.seq.bugs[2].row["patch"])
        self.assertEqual(self.rt.step_calls("leakcheck")[0][2], ["/testbed", cs.LEAKCHECK_DIR, "3"])
        self.assertEqual(self.rt.step_calls("leakcheck-remove")[0][2], [cs.LEAKCHECK_DIR])

    def test_a_rebuilt_tree_unlike_the_base_is_a_leak_stop(self):
        self.rt.answers["rebuild"] = ExecResult(0, f"{'e' * 40} {'f' * 40} {H[0]}\n", "")
        with self.assertRaises(cs.LeakError):
            self.prepare()

    def test_a_failed_rebuild_is_an_error_not_a_clean_repository(self):
        self.rt.answers["rebuild"] = ExecResult(128, "", "fatal: bad object")
        with self.assertRaises(cs.ChainSWEError):
            self.prepare()
        self.assertEqual(self.rt.step_calls("other-repos"), [])

    def test_another_repository_holding_the_base_is_a_leak_stop(self):
        self.rt.answers["other-repos"] = ExecResult(0, "/root/cache/proj.git\n", "")
        with self.assertRaises(cs.LeakError):
            self.prepare()
        self.assertEqual([c for c in self.rt.calls if c[0] == "copy_in"], [])

    def test_a_scan_that_could_not_run_is_an_error(self):
        self.rt.answers["other-repos"] = ExecResult(3, "", "")
        with self.assertRaises(cs.ChainSWEError) as e:
            self.prepare()
        self.assertNotIsInstance(e.exception, cs.LeakError)

    def test_a_hidden_test_already_in_the_tree_is_a_leak_and_the_patches_still_go(self):
        self.rt.answers["leakcheck"] = ExecResult(0, "present test 1\n", "")
        with self.assertRaises(cs.LeakError):
            self.prepare()
        self.assertEqual(len(self.rt.step_calls("leakcheck-remove")), 1)

    def test_a_git_error_in_the_leak_check_is_not_read_as_clean(self):
        self.rt.answers["leakcheck"] = ExecResult(4, "error test 0 128\n", "")
        with self.assertRaises(cs.ChainSWEError) as e:
            self.prepare()
        self.assertNotIsInstance(e.exception, cs.LeakError)
        self.assertEqual(len(self.rt.step_calls("leakcheck-remove")), 1)


# -- the shell steps, for real, against local git repositories ------------------------------------
SH, GIT = shutil.which("sh"), shutil.which("git")


@unittest.skipUnless(SH and GIT, "needs sh and git on the path")
class ShellStepsTest(unittest.TestCase):
    """Runs the adapter's own scripts with sh on a repository built here: the history is gone,
    the tree is the base's, and a step's diff applies to the base."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        # Hermetic git: no system or user configuration (autocrlf, hooks, identity).
        self.env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=str(self.tmp / "no-gitconfig"),
                        GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@invalid",
                        GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@invalid")
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.git("init", "-q")
        self.write("calc.py", "x = 0\n")
        self.write("setup.py", "# setup\n")
        self.write(".gitignore", "build/\n")
        self.write("tests/test_calc.py", "def test_ok(): pass\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "one")
        self.git("tag", "v0.9")
        self.base = self.git("rev-parse", "HEAD").strip()
        self.write("calc.py", "x = 1\n")
        self.git("commit", "-q", "-am", "the target fix")
        self.git("tag", "v1.0")
        self.future = self.git("rev-parse", "HEAD").strip()
        self.git("checkout", "-q", self.base)
        self.write("build/ext.so", "built\n")  # ignored: stays, as the scorer's clean keeps it
        self.write("stray.txt", "untracked\n")  # untracked: removed, as the scorer's clean does

    def write(self, rel, text, root=None):
        p = (root or self.repo) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)

    def git(self, *args, cwd=None):
        return subprocess.run([GIT, *args], cwd=cwd or self.repo, env=self.env, check=True,
                              capture_output=True, text=True).stdout

    def sh(self, script, name, *args):
        p = subprocess.run([SH, "-c", script, f"atrio-bench-{name}", *args], env=self.env,
                           capture_output=True)
        return ExecResult(p.returncode, p.stdout.decode("utf-8", "replace"),
                          p.stderr.decode("utf-8", "replace"))

    def rebuild(self, repo=None):
        r = self.sh(cs.S_REBUILD, "rebuild", (repo or self.repo).as_posix(), self.base)
        self.assertEqual(r.code, 0, r.stderr)
        return r.stdout.split()

    def test_the_rebuild_keeps_the_base_tree_and_drops_every_other_commit_and_tag(self):
        base_tree, new_tree, head = self.rebuild()
        self.assertEqual(base_tree, new_tree)
        self.assertEqual(self.git("log", "--all", "--format=%H").split(), [head])
        self.assertEqual(self.git("tag").strip(), "")
        self.assertEqual(self.git("for-each-ref", "--format=%(refname)").split(),
                         ["refs/heads/main"])
        r = subprocess.run([GIT, "cat-file", "-e", self.future], cwd=self.repo, env=self.env,
                           capture_output=True)
        self.assertNotEqual(r.returncode, 0, "the target commit is still in the repository")
        self.assertEqual((self.repo / "calc.py").read_text(), "x = 0\n")
        self.assertTrue((self.repo / "build/ext.so").exists())
        self.assertFalse((self.repo / "stray.txt").exists())
        self.assertEqual(self.git("status", "--porcelain").strip(), "")

    def test_the_leak_check_tells_present_from_absent_and_from_an_error(self):
        self.rebuild()
        d = self.tmp / "patches"
        d.mkdir()
        fix = "--- a/calc.py\n+++ b/calc.py\n@@ -1 +1 @@\n-x = 0\n+x = 1\n"
        undone = "--- a/calc.py\n+++ b/calc.py\n@@ -1 +1 @@\n-x = 1\n+x = 0\n"
        self.write("test-0.patch", fix, root=d)          # not applied yet: absent
        self.write("gold-0.patch", undone, root=d)       # its result is the tree: present
        r = self.sh(cs.S_LEAKCHECK, "leakcheck", self.repo.as_posix(), d.as_posix(), "1")
        self.assertEqual((r.code, r.stdout.split("\n")[0]), (0, "present gold 0"))
        self.write("gold-0.patch", "this is not a patch\n", root=d)
        r = self.sh(cs.S_LEAKCHECK, "leakcheck", self.repo.as_posix(), d.as_posix(), "1")
        self.assertEqual(r.code, 4, r.stdout)  # git's own error, never read as "absent"

    def end(self, ref="HEAD"):
        r = self.sh(cs.S_END, "end", self.repo.as_posix(), ref)
        self.assertEqual(r.code, 0, r.stderr)
        return r.stdout.strip()

    def diff(self, a, b):
        d = self.sh(cs.S_DIFF, "diff", self.repo.as_posix(), a, b)
        self.assertEqual(d.code, 0, d.stderr)
        return d.stdout

    def test_a_steps_diff_applies_to_the_base_whatever_the_repositorys_settings(self):
        self.rebuild()
        lines = "a = 1\n\nb = 2\nx = 0\nc = 3\n\nd = 4\n"
        self.write("lines.py", lines)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "an earlier step's work")
        start = self.end()
        other = self.tmp / "other"
        shutil.copytree(self.repo, other)
        # Settings an agent can write into the repository's own config, each of which would
        # change the diff's form: no prefixes, zero context (which plain git apply refuses),
        # blank context lines as empty lines, copies and renames, an external diff, colour.
        for k, v in (("diff.noprefix", "true"), ("diff.mnemonicPrefix", "true"),
                     ("diff.context", "0"), ("diff.interHunkContext", "5"),
                     ("diff.suppressBlankEmpty", "true"), ("diff.renames", "copies"),
                     ("diff.external", "false"), ("color.diff", "always")):
            self.git("config", k, v)
        self.write("lines.py", lines.replace("x = 0", "x = 2"))
        self.write("new_mod.py", "y = 1\n")
        self.write("data.bin", b"\x00\x01\x02\xff")
        self.write("setup.py", "# changed by the agent\n")
        self.git("mv", "tests/test_calc.py", "tests/test_renamed.py")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "the agent's fix")
        d = self.diff(start, self.end())
        self.assertIn("diff --git a/lines.py b/lines.py", d)
        self.assertIn("@@ -1,7 +1,7 @@", d)  # three lines of context, not zero
        self.assertIn("\n \n", d)  # a blank context line kept as " "
        self.assertNotIn("rename from", d)
        self.assertNotIn("\x1b[", d)
        self.assertNotIn("setup.py", d)
        (self.tmp / "p.diff").write_bytes(d.encode("utf-8"))
        self.git("apply", (self.tmp / "p.diff").as_posix(), cwd=other)  # plain, as the scorer
        self.assertEqual((other / "lines.py").read_text(), lines.replace("x = 0", "x = 2"))
        self.assertEqual((other / "new_mod.py").read_text(), "y = 1\n")
        self.assertEqual((other / "data.bin").read_bytes(), b"\x00\x01\x02\xff")
        self.assertEqual((other / "setup.py").read_text(), "# setup\n")
        self.assertFalse((other / "tests/test_calc.py").exists())
        self.assertTrue((other / "tests/test_renamed.py").exists())

    def test_a_single_arm_ends_at_what_it_committed_and_left_checked_out(self):
        _, _, head0 = self.rebuild()
        self.git("checkout", "-q", "-b", "fix")
        self.write("calc.py", "x = 3\n")
        self.git("commit", "-q", "-am", "agent's fix")
        self.write("calc.py", "x = 4\n")  # uncommitted: not counted
        self.write("new_mod.py", "left untracked\n")  # untracked: not counted
        end = self.end(cs.END_REFS["single"])
        self.assertEqual(end, self.git("rev-parse", "fix").strip())
        d = self.diff(head0, end)
        self.assertIn("+x = 3", d)
        self.assertNotIn("x = 4", d)
        self.assertNotIn("new_mod.py", d)

    def test_the_atrio_arm_ends_at_the_tip_of_main_only(self):
        _, _, head0 = self.rebuild()
        self.git("checkout", "-q", "-b", "issue/fix")
        self.write("calc.py", "x = 3\n")
        self.git("commit", "-q", "-am", "work not merged")
        end = self.end(cs.END_REFS["atrio"])
        self.assertEqual(end, head0)  # unmerged work on a branch: nothing counts
        self.assertEqual(self.diff(head0, end), "")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--no-ff", "-m", "merge", "issue/fix")
        self.git("checkout", "-q", "issue/fix")  # what is checked out does not matter
        end = self.end(cs.END_REFS["atrio"])
        self.assertEqual(end, self.git("rev-parse", "main").strip())
        self.assertIn("+x = 3", self.diff(head0, end))

    def test_a_missing_end_ref_is_an_error_not_an_empty_patch(self):
        self.rebuild()
        self.git("checkout", "-q", "-b", "other")
        self.git("branch", "-q", "-D", "main")
        r = self.sh(cs.S_END, "end", self.repo.as_posix(), cs.END_REFS["atrio"])
        self.assertNotEqual(r.code, 0)

    def test_the_process_check_lists_every_process_of_the_agents_uid(self):
        proc = self.tmp / "proc"
        for pid, uid in (("1", "0\t0\t0\t0"), ("57", "1000\t1000\t1000\t1000"),
                         ("58", "0\t1000\t0\t0"), ("60", "10000\t10000\t10000\t10000")):
            self.write(f"{pid}/status", f"Name:\tx\nState:\tS\nUid:\t{uid}\nGid:\t0\t0\t0\t0\n",
                       root=proc)
        (proc / "59").mkdir()  # a process that ended while the check ran: no status file
        (proc / "self").mkdir()
        r = self.sh(cs.S_AGENT_PROCS, "agent-processes", "1000", proc.as_posix())
        self.assertEqual((r.code, sorted(r.stdout.split())), (0, ["57", "58"]))
        r = self.sh(cs.S_AGENT_PROCS, "agent-processes", "1001", proc.as_posix())
        self.assertEqual((r.code, r.stdout), (0, ""))
        r = self.sh(cs.S_AGENT_PROCS, "agent-processes", "1000", (self.tmp / "none").as_posix())
        self.assertEqual(r.code, 3)  # could not read the table: never an empty answer

    def test_the_bundle_holds_every_steps_end_even_one_no_branch_reaches(self):
        _, _, head0 = self.rebuild()
        self.write("calc.py", "x = 5\n")
        self.git("commit", "-q", "-am", "step 1")
        h1 = self.end()
        self.git("update-ref", "refs/atrio-bench/step-09-end", h1)  # planted: must go
        self.git("reset", "-q", "--hard", head0)  # the agent throws step 1's commit away
        self.write("calc.py", "x = 6\n")
        self.git("commit", "-q", "-am", "step 2")
        h2 = self.end()
        out = self.tmp / "chain.bundle"
        r = self.sh(cs.S_BUNDLE, "bundle", self.repo.as_posix(), out.as_posix(),
                    f"task-start={head0}", f"step-01-end={h1}", f"step-02-end={h2}")
        self.assertEqual(r.code, 0, r.stderr)
        heads = set(r.stdout.splitlines())
        for name, c in (("task-start", head0), ("step-01-end", h1), ("step-02-end", h2)):
            self.assertIn(f"{c} refs/atrio-bench/{name}", heads)
        self.assertFalse(any("step-09-end" in h for h in heads))
        clone = self.tmp / "clone"
        self.git("clone", "-q", "--mirror", out.as_posix(), clone.as_posix(), cwd=self.tmp)
        d = subprocess.run([GIT, "diff", head0, h1], cwd=clone, env=self.env,
                           capture_output=True, text=True)
        self.assertIn("+x = 5", d.stdout)


# -- the chain, against the fake ------------------------------------------------------------------
class ChainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.clock = FakeClock()

    def chain(self, sessions, diffs=None, over=None, setup=None):
        self.cfg = cs.parse_chain_config(raw(chain_cfg(**(over or {}))))
        self.rt = ChainFake(self.clock, sessions)
        self.rt.diffs = list(diffs if diffs is not None else
                             [f"diff --git a/calc.py b/calc.py\n+step {k}\n" for k in (1, 2, 3)])
        if setup:
            setup(self.rt)
        self.dir = self.tmp / self.cfg.chain_id
        return cs.ChainRun(self.cfg, seq(), self.rt, Key(), self.tmp, clock=self.clock).execute()

    def plain(self, n=3):
        return [FakeSession(fixture_lines("stream_plain.jsonl")) for _ in range(n)]

    def predictions(self):
        lines = (self.dir / "predictions.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        return json.loads(lines[0])

    def test_three_steps_in_one_container_each_from_the_last_ones_workspace(self):
        s = self.chain(self.plain())
        self.assertEqual(s["stop"], {"reason": "chain_end", "steps": 3})
        starts = [c for c in self.rt.calls if c[0] == "start"]
        self.assertEqual(len(starts), 1)
        self.assertEqual(starts[0][1], "example/proj-image:frozen")
        self.assertEqual(self.rt.calls[-1], ("stop_and_remove", "fake-container"))
        self.assertEqual([c for c in self.rt.calls if c[0] == "stop_and_remove"],
                         [("stop_and_remove", "fake-container")])
        # Each step's prompt is its bug's own text, after "--"; each runs in the repository.
        streams = self.rt.stream_calls()
        self.assertEqual([c[1][-2:] for c in streams],
                         [["--", b.problem_statement] for b in seq().bugs])
        self.assertEqual({c[4] for c in streams}, {"/testbed"})
        # Step k's diff runs from where step k-1 ended to where step k ended.
        self.assertEqual([c[2][1:] for c in self.rt.step_calls("diff")],
                         [[H[0], H[1]], [H[1], H[2]], [H[2], H[3]]])
        self.assertEqual({c[3] for c in self.rt.step_calls("end")}, {"agent"})
        self.assertEqual([c[2][1] for c in self.rt.step_calls("end")], ["HEAD"] * 3)  # single arm
        # The container's own process runs as root: no process of the agent's uid is expected.
        self.assertEqual(starts[0][3], "0")
        self.assertEqual([st["stop"]["reason"] for st in s["steps"]], ["session_end"] * 3)
        self.assertEqual([st["start_head"] for st in s["steps"]], H[0:3])
        self.assertEqual(s["total_tokens"], 3 * 16870)
        for k in (1, 2, 3):
            self.assertTrue((self.dir / f"steps/step-0{k}/summary.json").is_file())
        self.assertEqual((self.dir / "config.json").read_bytes(), self.cfg.raw)

    def order(self):
        """The driver's actions in the container, in order, by short name."""
        out = []
        for c in self.rt.calls:
            if c[0] == "exec_stream":
                out.append("session")
            elif c[0] == "restart":
                out.append("restart")
            elif c[0] == "step":
                out.append(c[1])
            elif c[0] == "copy_out":
                out.append("copy_out " + c[1])
            elif c[0] == "write":
                out.append("write")
        return out

    def test_each_steps_end_restarts_checks_takes_the_patch_then_removes_its_session_files(self):
        self.chain(self.plain())
        o = [x for x in self.order() if x in (
            "session", "restart", "agent-processes", "end", "diff", "bundle",
            "session-files-remove", "copy_out /tmp/atrio-bench-cc-config/step-01/projects")]
        step = ["session", "restart", "agent-processes", "end", "diff", "bundle",
                "session-files-remove", "agent-processes"]
        self.assertEqual(o, ["agent-processes",
                             "session", "copy_out /tmp/atrio-bench-cc-config/step-01/projects",
                             *step[1:], *step, *step[:-1]])
        # Each step's Claude Code folder is removed as root, after its Run copied it out.
        rm = self.rt.step_calls("session-files-remove")
        self.assertEqual([(c[2], c[3]) for c in rm],
                         [([f"/tmp/atrio-bench-cc-config/step-0{k}"], "0") for k in (1, 2, 3)])
        self.assertEqual({c[3] for c in self.rt.step_calls("agent-processes")}, {"0"})
        self.assertEqual({c[2][0] for c in self.rt.step_calls("agent-processes")}, {"1000"})

    def test_a_process_left_running_cannot_change_the_repository_after_the_patch_is_taken(self):
        def session_leaves_a_process(rt):
            orig = rt.exec_stream

            def exec_stream(*a, **k):
                h = orig(*a, **k)
                if len(rt.stream_calls()) == 1:
                    # Step 1's session leaves a background process that writes into the
                    # repository whenever it gets the chance.
                    rt.lingering.append(lambda r: r.calls.append(("write",)))
                return h
            rt.exec_stream = exec_stream
        s = self.chain(self.plain(), setup=session_leaves_a_process)
        self.assertEqual(s["stop"]["reason"], "chain_end")
        o = self.order()
        # It wrote while step 1's Run was collecting, then the restart ended it: no write after
        # the restart, so none after step 1's end commit and patch, and none in step 2.
        self.assertIn("write", o)
        last_write = max(i for i, x in enumerate(o) if x == "write")
        self.assertLess(last_write, o.index("restart"))
        self.assertLess(o.index("restart"), o.index("end"))
        self.assertEqual(self.rt.lingering, [])

    def test_a_process_the_restart_did_not_end_stops_the_run_unscored(self):
        def survives(rt):
            rt.restart_kills = False
            orig = rt.exec_stream

            def exec_stream(*a, **k):
                h = orig(*a, **k)
                rt.lingering.append(lambda r: None)
                return h
            rt.exec_stream = exec_stream
        s = self.chain(self.plain(), setup=survives)
        self.assertEqual(s["stop"], {"reason": "agent_processes_remain", "step": 1,
                                     "pids": ["4242"]})
        self.assertEqual([st["status"] for st in s["steps"]], ["unverified", "not_run", "not_run"])
        self.assertEqual(self.rt.step_calls("end"), [])  # no patch taken
        self.assertEqual(self.rt.step_calls("diff"), [])
        self.assertEqual(len(self.rt.stream_calls()), 1)  # no next step
        self.assertEqual([p["model_patch"] for p in self.predictions()["bug_fixes"]], [""] * 3)
        self.assertTrue(self.rt.removed)
        log = (self.dir / "chain.jsonl").read_text(encoding="utf-8")
        self.assertIn("processes of the agent's user remain", log)

    def test_a_check_that_could_not_run_or_a_failed_restart_stops_the_run(self):
        for name, setup in (
                ("check", lambda rt: rt.answers.update(
                    {"agent-processes": ExecResult(3, "", "")})),
                ("restart", lambda rt: setattr(rt, "restart", lambda c: (_ for _ in ()).throw(
                    RuntimeError("docker stop failed"))))):
            with self.subTest(name):
                self.tmp = Path(tempfile.mkdtemp())
                self.addCleanup(shutil.rmtree, self.tmp, True)
                s = self.chain(self.plain(), setup=setup)
                self.assertEqual(s["stop"]["reason"], "agent_processes_unverified")
                self.assertEqual(self.rt.step_calls("end"), [])
                self.assertLessEqual(len(self.rt.stream_calls()), 1)

    def test_a_check_that_failed_or_printed_no_pids_is_unverified_not_empty(self):
        # The check before step 1 passes; the one after it fails as it would when the image has
        # no ``cat`` (an error, nothing listed), or prints what is not a pid.
        for name, bad in (("error", ExecResult(0, "", "sh: cat: not found\n")),
                          ("unparsable", ExecResult(0, "Uid:\t1000\n", ""))):
            def setup(rt, bad=bad):
                seen = []

                def answer(args):
                    seen.append(args)
                    return ExecResult(0, "", "") if len(seen) == 1 else bad
                rt.answers["agent-processes"] = answer
            with self.subTest(name):
                self.tmp = Path(tempfile.mkdtemp())
                self.addCleanup(shutil.rmtree, self.tmp, True)
                s = self.chain(self.plain(), setup=setup)
                self.assertEqual(s["stop"]["reason"], "agent_processes_unverified")
                self.assertEqual(s["stop"]["step"], 1)
                self.assertEqual([st["status"] for st in s["steps"]],
                                 ["unverified", "not_run", "not_run"])
                self.assertEqual(self.rt.step_calls("end"), [])  # no patch taken
                self.assertEqual(len(self.rt.stream_calls()), 1)  # no next step
                self.assertEqual([p["model_patch"] for p in self.predictions()["bug_fixes"]],
                                 [""] * 3)
                log = (self.dir / "chain.jsonl").read_text(encoding="utf-8")
                self.assertIn("process check", log)

    def test_the_atrio_arm_ends_each_step_at_the_tip_of_main(self):
        self.chain(self.plain(), over={"arm": "atrio", "arm_kind": "atrio"})
        self.assertEqual([c[2][1] for c in self.rt.step_calls("end")],
                         ["refs/heads/main"] * 3)

    def test_the_last_bundle_holds_every_steps_end_commit(self):
        s = self.chain(self.plain())
        self.assertEqual(self.rt.bundles[-1], [f"task-start={H[0]}", f"step-01-end={H[1]}",
                                               f"step-02-end={H[2]}", f"step-03-end={H[3]}"])
        self.assertEqual((self.dir / "repo.bundle").read_bytes(), b"bundle 3")
        self.assertEqual(s["bundle"]["refs"]["refs/atrio-bench/step-03-end"], H[3])
        self.assertEqual([st["bundle"] for st in s["steps"]], ["repo.bundle"] * 3)
        self.assertEqual(len(self.rt.step_calls("bundle-remove")), 3)

    def test_a_bundle_missing_a_ref_is_logged_and_the_patch_stands(self):
        s = self.chain(self.plain(), setup=lambda rt: rt.answers.update(
            bundle=ExecResult(0, "", "")))
        self.assertEqual(s["stop"]["reason"], "chain_end")
        self.assertEqual([st["bundle"] for st in s["steps"]], ["failed"] * 3)
        self.assertFalse((self.dir / "repo.bundle").exists())
        self.assertEqual(self.predictions()["bug_fixes"][0]["model_patch"],
                         "diff --git a/calc.py b/calc.py\n+step 1\n")

    def test_the_predictions_line_is_in_the_scorers_shape(self):
        self.chain(self.plain())
        p = self.predictions()
        self.assertEqual(set(p), {"continuous_id", "repo", "base_commit", "docker_image", "source",
                                  "date_range", "bug_fixes", "mode", "model_name_or_path"})
        self.assertEqual((p["mode"], p["model_name_or_path"]), ("sequential", "sonnet"))
        for k, b in enumerate(p["bug_fixes"], 1):
            self.assertEqual(set(b), {"swebench_instance_id", "patch", "test_patch", "test_cmds",
                                      "FAIL_TO_PASS", "PASS_TO_PASS", "model_patch"})
            self.assertEqual(b["model_patch"], f"diff --git a/calc.py b/calc.py\n+step {k}\n")
            self.assertEqual(b["patch"], seq().bugs[k - 1].row["patch"])  # gold, kept as given

    def test_the_chains_token_stop_is_carried_into_each_step_and_ends_the_chain(self):
        s = self.chain(self.plain(2), over={"token_safety_stop": 20000})
        step2 = json.loads((self.dir / "steps/step-02/config.json").read_text())
        self.assertEqual(step2["token_safety_stop"], 20000 - 16870)
        self.assertEqual(s["stop"], {"reason": "token_safety_stop", "step": 2})
        self.assertEqual([st["status"] for st in s["steps"]], ["run", "run", "not_run"])
        p = self.predictions()
        self.assertEqual(p["bug_fixes"][1]["model_patch"],
                         "diff --git a/calc.py b/calc.py\n+step 2\n")
        self.assertEqual(p["bug_fixes"][2]["model_patch"], "")

    def test_the_budget_left_is_carried_and_none_left_runs_no_step(self):
        s = self.chain(self.plain(1), over={"max_budget_usd": 0.05})
        self.assertEqual(s["stop"], {"reason": "max_budget_usd", "limit_usd": 0.05,
                                     "before_step": 2})
        self.assertEqual(len(self.rt.stream_calls()), 1)

    def test_a_steps_wall_clock_stop_goes_on_to_the_next_bug(self):
        hang = FakeSession([], after="hang", responds_to=("INT",),
                           on_signal_lines=fixture_lines("stream_plain.jsonl")[1:])
        s = self.chain([hang] + self.plain(2), over={"step_wall_clock_limit_s": 60,
                                                      "interrupt_grace_s": 5})
        self.assertEqual([st["stop"]["reason"] for st in s["steps"]],
                         ["wall_clock", "session_end", "session_end"])
        self.assertEqual(s["stop"]["reason"], "chain_end")

    def test_an_error_result_ends_the_chain_after_its_diff_is_taken(self):
        s = self.chain([FakeSession(with_result(subtype="error_during_execution", is_error=True))])
        self.assertEqual(s["stop"], {"reason": "error_result", "step": 1})
        self.assertEqual(len(self.rt.step_calls("diff")), 1)
        self.assertEqual([st["status"] for st in s["steps"]], ["run", "not_run", "not_run"])

    def test_a_failed_capture_ends_the_chain_and_is_not_an_empty_patch(self):
        s = self.chain(self.plain(), setup=lambda rt: rt.answers.update(
            diff=ExecResult(128, "", "fatal: bad revision")))
        self.assertEqual(s["stop"]["reason"], "capture_failed")
        self.assertEqual(s["steps"][0]["status"], "capture_failed")
        self.assertEqual(len(self.rt.stream_calls()), 1)

    def test_a_leak_stops_before_any_session_and_the_container_still_goes(self):
        s = self.chain(self.plain(), setup=lambda rt: rt.answers.update(
            leakcheck=ExecResult(0, "present test 0\n", "")))
        self.assertEqual(s["stop"]["reason"], "leak")
        self.assertEqual(self.rt.stream_calls(), [])
        self.assertTrue(self.rt.removed)
        self.assertEqual([p["model_patch"] for p in self.predictions()["bug_fixes"]], [""] * 3)

    def test_a_root_agent_is_refused_before_the_repository_is_touched(self):
        self.clock = FakeClock()
        s = self.chain(self.plain(), setup=lambda rt: setattr(rt, "uid", "0"))
        self.assertEqual(s["stop"]["reason"], "error")
        self.assertEqual(self.rt.step_calls(), [])
        self.assertTrue(self.rt.removed)

    def test_an_interruption_removes_the_container_keeps_the_record_and_is_raised(self):
        sessions = [FakeSession(fixture_lines("stream_plain.jsonl")),
                    FakeSession(fixture_lines("stream_plain.jsonl")[:2], after="hang",
                                raise_after=KeyboardInterrupt())]
        with self.assertRaises(KeyboardInterrupt):
            self.chain(sessions)
        s = json.loads((self.dir / "summary.json").read_text())
        self.assertEqual(s["stop"]["reason"], "interrupted")
        self.assertEqual([st["status"] for st in s["steps"]], ["run", "interrupted", "not_run"])
        self.assertTrue(self.rt.removed)
        self.assertEqual([p["model_patch"] for p in self.predictions()["bug_fixes"]],
                         ["diff --git a/calc.py b/calc.py\n+step 1\n", "", ""])

    def test_the_repository_folder_is_detected_when_not_configured(self):
        r = json.loads(json.dumps(seq().row))
        for b in r["bug_fixes"]:
            b["test_cmds"] = "pytest -rA tests"
        rt = ChainFake(self.clock, self.plain())
        rt.workdir = "/work/proj"
        rt.diffs = ["d1", "d2", "d3"]
        cfg = cs.parse_chain_config(raw(chain_cfg()))
        cs.ChainRun(cfg, cs.parse_row(r), rt, Key(), self.tmp, clock=self.clock).execute()
        self.assertEqual({c[4] for c in rt.stream_calls()}, {"/work/proj"})

    def test_an_unreadable_workdir_is_an_error_not_a_default(self):
        r = json.loads(json.dumps(seq().row))
        for b in r["bug_fixes"]:
            b["test_cmds"] = "pytest -rA tests"
        rt = ChainFake(self.clock, self.plain())
        orig = rt.exec

        def exec_(container, argv, *a, **k):
            if argv == ["pwd"]:
                return ExecResult(126, "", "fake: cannot exec")
            return orig(container, argv, *a, **k)
        rt.exec = exec_
        cfg = cs.parse_chain_config(raw(chain_cfg()))
        s = cs.ChainRun(cfg, cs.parse_row(r), rt, Key(), self.tmp, clock=self.clock).execute()
        self.assertEqual(s["stop"]["reason"], "error")
        self.assertEqual(rt.stream_calls(), [])

    def test_the_key_is_in_no_record_and_a_patch_holding_it_is_redacted(self):
        s = self.chain(self.plain(), diffs=[f"+key = '{FAKE_KEY}'\n", "", ""])
        self.assertTrue(s["steps"][0]["patch_redacted"])
        for p in self.dir.rglob("*"):
            if p.is_file():
                self.assertNotIn(FAKE_KEY.encode(), p.read_bytes(), str(p))
        self.assertIn("[REDACTED]", self.predictions()["bug_fixes"][0]["model_patch"])


# -- scoring --------------------------------------------------------------------------------------
class ScoringTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.seq = seq()
        self.pred = cs.predictions_record(self.seq, ["p1", "p2", "p3"], "sequential", "sonnet")
        self.pfile = self.tmp / "predictions.jsonl"
        self.pfile.write_text(json.dumps(self.pred) + "\n", encoding="utf-8")

    def rows(self, **ev_over):
        ev = {"evaluator_version": "strict-model-sequences-v2-standalone",
              "evaluator_sha256": "e" * 64, "validator_version": "strict-sequential-v16",
              "validator_sha256": "v" * 64, "mode": "sequential", "test_timeout": 900,
              "prediction_sha256": cs.prediction_sha256(self.pred)}
        ev.update(ev_over)
        ids = [b.instance_id for b in self.seq.bugs]
        rows = [
            {"instance_id": ids[0], "bug_index": 0, "resolved": True, "test_exit_code": 0,
             "f2p_broken": [], "p2p_broken": [], "other_failures": [], "audit_path": "a",
             "validation_step": {"bug": ids[0], "regression_runs": []}},
            {"instance_id": ids[1], "bug_index": 1, "resolved": False, "test_exit_code": 1,
             "f2p_broken": [], "p2p_broken": ["tests/test_calc.py::test_ok"],
             "other_failures": [], "audit_path": "a", "reason": "validation_failed",
             "failure_stage": "1-regression-0", "details": {}, "regression_of": ids[0]},
            {"instance_id": ids[2], "bug_index": 2, "resolved": False, "test_exit_code": None,
             "f2p_broken": [], "p2p_broken": [], "other_failures": [], "audit_path": "a",
             "reason": "prior_step_failed", "failure_stage": "1-regression-0", "details": {},
             "blocked_by": ids[1]},
        ]
        for r in rows:
            r["continuous_id"] = CID
            r["evaluation"] = ev
        out = self.tmp / "results.jsonl"
        out.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        return out

    def test_the_scorer_command(self):
        argv = cs.scorer_argv("python3", "/opt/SWE-Edit", "p.jsonl", str(self.tmp / "new.jsonl"),
                              "audit", CID)
        self.assertEqual(argv, ["python3", str(Path("/opt/SWE-Edit") / cs.SCORER),
                                "--predictions", "p.jsonl", "--output", str(self.tmp / "new.jsonl"),
                                "--audit-dir", "audit", "--mode", "sequential",
                                "--test-timeout", "900", "--workers", "1", "--continuous-id", CID])
        with self.assertRaises(cs.ChainSWEError):
            cs.scorer_argv("python3", "/opt/SWE-Edit", "p.jsonl", str(self.pfile), "audit", CID)

    def test_scores_per_step_with_a_regression_and_a_blocked_step(self):
        sc = cs.read_scores(self.rows(), self.pfile)
        self.assertEqual([s["resolved"] for s in sc["steps"]], [True, False, False])
        self.assertEqual(sc["steps"][1]["regression_of"], "owner__proj-101")
        self.assertEqual(sc["steps"][2]["blocked_by"], "owner__proj-102")
        self.assertEqual((sc["resolved"], sc["of"], sc["first_failure"], sc["regressions"]),
                         (1, 3, 2, [2]))
        self.assertFalse(sc["chain_resolved"])

    def test_scores_of_other_predictions_or_another_policy_are_refused(self):
        for over in ({"prediction_sha256": "0" * 64}, {"mode": "interleaved"},
                     {"test_timeout": 1800}):
            with self.subTest(over):
                with self.assertRaises(cs.ChainSWEError):
                    cs.read_scores(self.rows(**over), self.pfile)

    def test_a_missing_row_is_refused(self):
        out = self.rows()
        lines = out.read_text().splitlines()
        out.write_text("\n".join(lines[:2]) + "\n")
        with self.assertRaises(cs.ChainSWEError):
            cs.read_scores(out, self.pfile)

    def test_the_command_line_prints_the_scorer_command_and_reads_the_scores(self):
        import contextlib
        import io

        from driver.__main__ import main
        d = self.tmp / "chain"
        d.mkdir()
        (d / "summary.json").write_text(json.dumps({"chain_id": "c", "continuous_id": CID}))
        shutil.copy(self.pfile, d / "predictions.jsonl")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            main(["chainswe", "score-command", "--chain-dir", str(d), "--harness-dir", "/h",
                  "--python", "python3", "--output", str(self.tmp / "r.jsonl"),
                  "--audit-dir", "audit"])
        argv = json.loads(buf.getvalue())
        self.assertEqual(argv[argv.index("--continuous-id") + 1], CID)
        self.assertEqual(argv[argv.index("--predictions") + 1], str(d / "predictions.jsonl"))
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            main(["chainswe", "read-scores", "--chain-dir", str(d), "--output", str(self.rows())])
        self.assertEqual(json.loads(buf.getvalue())["resolved"], 1)
        self.assertEqual(json.loads((d / "summary.json").read_text())["score"]["of"], 3)

    def test_the_scores_go_into_the_chains_record(self):
        d = self.tmp / "chain"
        d.mkdir()
        (d / "summary.json").write_text(json.dumps({"chain_id": "c"}))
        s = cs.attach_scores(d, cs.read_scores(self.rows(), self.pfile))
        self.assertEqual(s["score"]["resolved"], 1)
        self.assertTrue((d / "score.json").is_file())


if __name__ == "__main__":
    unittest.main()
