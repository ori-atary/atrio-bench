"""Test doubles: a clock that moves only when told, and a container runtime that runs nothing."""

from __future__ import annotations

import json
from pathlib import Path

from driver.run import BUNDLE_PATH
from driver.runtime import EOF, ContainerRuntime, ExecHandle, ExecResult

FIXTURES = Path(__file__).parent / "fixtures"

# Not a credential: a marker string the tests look for in every record.
FAKE_KEY = "FAKE-KEY-for-tests-not-a-credential-7f3a"


def fixture_lines(name: str) -> list[str]:
    return (FIXTURES / name).read_text(encoding="utf-8").splitlines()


def fixture_json(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class FakeClock:
    def __init__(self) -> None:
        self.t = 1000.0

    def monotonic(self) -> float:
        return self.t

    def now_iso(self) -> str:
        return f"2026-01-01T00:00:{self.t - 1000.0:09.3f}Z"

    def advance(self, s: float) -> None:
        self.t += s


class FakeSession:
    """A scripted session: lines with the seconds before each, then either the end of output
    ('eof') or silence until a signal ('hang'). On a signal in ``responds_to`` it prints
    ``on_signal_lines`` and ends. SIGKILL always ends it. With ``raise_after``, the read after
    the last line raises that exception in the driver (an operator's Ctrl-C, for example)."""

    def __init__(self, lines, delay: float = 1.0, after: str = "eof",
                 responds_to=("INT",), on_signal_lines=(), exit_code: int = 0,
                 raise_after: BaseException | None = None) -> None:
        self.script = [(delay, l) for l in lines]
        self.after = after
        self.responds_to = tuple(responds_to)
        self.on_signal_lines = list(on_signal_lines)
        self.exit_code = exit_code
        self.raise_after = raise_after


class FakeHandle(ExecHandle):
    def __init__(self, spec: FakeSession, clock: FakeClock) -> None:
        self.pending = list(spec.script)
        self.spec = spec
        self.clock = clock
        self.eof = spec.after == "eof"
        self.signals: list[str] = []
        self.killed = False

    def read_line(self, timeout: float):
        if self.pending:
            delay, line = self.pending[0]
            if delay > timeout:
                self.clock.advance(timeout)
                self.pending[0] = (delay - timeout, line)
                return None
            self.clock.advance(delay)
            self.pending.pop(0)
            return line
        if self.spec.raise_after is not None and not self.eof:
            exc, self.spec.raise_after = self.spec.raise_after, None
            raise exc
        if self.eof:
            return EOF
        self.clock.advance(timeout)
        return None

    def signal(self, sig: str) -> None:
        self.signals.append(sig)
        if sig == "KILL":
            self.pending.clear()
            self.eof = True
        elif sig in self.spec.responds_to:
            self.pending.extend((0.0, l) for l in self.spec.on_signal_lines)
            self.eof = True

    def wait(self, timeout: float):
        return self.spec.exit_code if self.eof or self.killed else None

    def kill(self) -> None:
        self.killed = True
        self.eof = True

    def stderr_text(self) -> str:
        return ""


class FakeRuntime(ContainerRuntime):
    def __init__(self, clock: FakeClock, sessions: list[FakeSession],
                 bundle: bytes = b"# v2 git bundle\nFAKE BUNDLE\x00\x01",
                 transcripts: dict[str, bytes] | None = None, fail_stream: bool = False,
                 cli_version: str = "9.9.9 (fake)", uid: str = "1000") -> None:
        self.clock = clock
        self.cli_version = cli_version
        self.uid = uid
        self.sessions = list(sessions)
        self.bundle = bundle
        self.transcripts = transcripts if transcripts is not None else {
            "-work-repo/sess-aaaa.jsonl": b'{"type":"user","note":"hand-written transcript line"}\n'}
        self.fail_stream = fail_stream
        self.calls: list[tuple] = []
        self.files: dict[str, str] = {}
        self.file_owner: dict[str, str | None] = {}
        self.handles: list[FakeHandle] = []
        self.removed = False

    def start(self, image, name, user=None, labels=None):
        self.calls.append(("start", image, name, user, dict(labels or {})))
        return "fake-container"

    def exec(self, container, argv, env=None, secret_env=None, user=None, workdir=None,
             timeout=None):
        self.calls.append(("exec", list(argv), dict(env or {}), dict(secret_env or {}), user))
        if argv == ["id", "-u"]:
            return ExecResult(0, self.uid + "\n", "")
        if argv[:2] == ["mkdir", "-p"]:
            return ExecResult(0, "", "")
        if argv[:2] == ["sh", "-c"] and "printf" in argv[2]:
            self.files[argv[4]] = argv[5]
            self.file_owner[argv[4]] = user
            return ExecResult(0, "", "")
        if argv[-1:] == ["--version"]:
            return ExecResult(0, self.cli_version + "\n", "")
        if argv[:2] == ["sh", "-c"] and argv[2].startswith("kill -"):
            sig = argv[2].split()[1][1:]
            if self.handles:
                self.handles[-1].signal(sig)
            return ExecResult(0, "", "")
        if argv[0] == "git" and "bundle" in argv:
            self.files[BUNDLE_PATH] = "bundle"
            return ExecResult(0, "", "")
        return ExecResult(127, "", "fake: unknown command")

    def exec_stream(self, container, argv, env=None, secret_env=None, user=None, workdir=None):
        self.calls.append(("exec_stream", list(argv), dict(env or {}), dict(secret_env or {}),
                           workdir))
        if self.fail_stream:
            raise RuntimeError("fake: the session could not start")
        h = FakeHandle(self.sessions.pop(0), self.clock)
        self.handles.append(h)
        return h

    def copy_in(self, container, local_path, container_path):
        self.calls.append(("copy_in", local_path, container_path))

    def copy_out(self, container, container_path, local_path):
        self.calls.append(("copy_out", container_path, local_path))
        if container_path == BUNDLE_PATH:
            Path(local_path).write_bytes(self.bundle)
        elif container_path.endswith("/projects"):
            for rel, data in self.transcripts.items():
                p = Path(local_path) / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(data)
        else:
            raise RuntimeError(f"fake: nothing at {container_path}")

    def stop_and_remove(self, container):
        self.calls.append(("stop_and_remove", container))
        self.removed = True

    def restart(self, container):
        self.calls.append(("restart", container))

    def stream_calls(self) -> list[tuple]:
        return [c for c in self.calls if c[0] == "exec_stream"]
