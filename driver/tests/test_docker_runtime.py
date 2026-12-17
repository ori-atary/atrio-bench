"""The Docker CLI runtime's command lines, checked without starting Docker."""

import io
import subprocess
import unittest

from driver.runtime import EOF, DockerCliRuntime
from driver.tests.fakes import FAKE_KEY


class Recorder:
    def __init__(self, stdout=b"cid123\n"):
        self.calls = []
        self.stdout = stdout

    def run(self, cmd, **kw):
        self.calls.append((cmd, kw))
        return subprocess.CompletedProcess(cmd, 0, self.stdout, b"")

    def popen(self, cmd, **kw):
        self.calls.append((cmd, kw))

        class P:
            stdout = io.BytesIO(b'{"type":"system"}\n{"type":"result"}\n')
            stderr = io.BytesIO(b"")

            def wait(self, timeout=None):
                return 0

            def poll(self):
                return 0
        return P()


class DockerCliRuntimeTest(unittest.TestCase):
    def test_key_never_on_the_command_line(self):
        rec = Recorder()
        rt = DockerCliRuntime(run=rec.run, popen=rec.popen)
        rt.exec("c1", ["true"], env={"A": "1"}, secret_env={"ANTHROPIC_API_KEY": FAKE_KEY},
                user="agent", workdir="/work/repo")
        h = rt.exec_stream("c1", ["true"], secret_env={"ANTHROPIC_API_KEY": FAKE_KEY})
        for cmd, kw in rec.calls:
            self.assertNotIn(FAKE_KEY, " ".join(cmd))
            self.assertIn("ANTHROPIC_API_KEY", cmd)  # passed as -e NAME, no value
            self.assertEqual(kw["env"]["ANTHROPIC_API_KEY"], FAKE_KEY)  # value in client env only
        cmd = rec.calls[0][0]
        self.assertEqual(cmd[:8], ["docker", "exec", "-u", "agent", "-w", "/work/repo", "-e", "A=1"])
        self.assertEqual(cmd[-2:], ["c1", "true"])
        self.assertEqual(h.read_line(1), '{"type":"system"}')
        self.assertEqual(h.read_line(1), '{"type":"result"}')
        self.assertIs(h.read_line(1), EOF)

    def test_start_copy_and_remove_lines(self):
        rec = Recorder()
        rt = DockerCliRuntime(run=rec.run, popen=rec.popen)
        self.assertEqual(rt.start("img:1", "atrio-bench-r1", None, {"atrio-bench.run": "r1"}),
                         "cid123")
        rt.copy_in("c1", "local.txt", "/tmp/x")
        rt.copy_out("c1", "/tmp/y", "out.txt")
        rt.stop_and_remove("c1")
        cmds = [c for c, _ in rec.calls]
        self.assertEqual(cmds[0], ["docker", "run", "-d", "--name", "atrio-bench-r1", "--label",
                                   "atrio-bench.run=r1", "img:1", "sleep", "infinity"])
        self.assertEqual(cmds[1], ["docker", "cp", "local.txt", "c1:/tmp/x"])
        self.assertEqual(cmds[2], ["docker", "cp", "c1:/tmp/y", "out.txt"])
        self.assertEqual(cmds[3], ["docker", "rm", "-f", "c1"])

    def test_restart_stops_at_once_then_starts_the_same_container(self):
        rec = Recorder()
        DockerCliRuntime(run=rec.run, popen=rec.popen).restart("c1")
        self.assertEqual([c for c, _ in rec.calls], [["docker", "stop", "-t", "0", "c1"],
                                                     ["docker", "start", "c1"]])


if __name__ == "__main__":
    unittest.main()
