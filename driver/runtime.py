"""The container runtime, behind an interface.

``ContainerRuntime`` is what the run needs from a container engine: start a container from an
image, run a command in it (to the end, or as a stream of lines), copy files in and out, stop it
and start it again (which ends every process in it), stop and remove it. ``DockerCliRuntime``
does it with the Docker CLI (rootless Docker as user ``bench``, machine/README.md). The tests use
a fake (driver/tests/fakes.py) and never start Docker.

Secrets: ``secret_env`` names variables whose values must not appear on any command line. The
Docker implementation passes them as ``-e NAME`` with no value, and puts the value only in the
environment of the local ``docker`` process; ``docker exec -e NAME`` with no ``=`` takes the
value from the client's environment (Docker CLI reference, ``docker container exec``,
``--env``/``-e``, and ``docker run``, "Set environment variables"). NOT VERIFIED on the
benchmark's machine: nothing has run inside the distribution yet.
"""

from __future__ import annotations

import os
import queue
import subprocess
import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Callable, Mapping


class _Eof:
    def __repr__(self) -> str:
        return "EOF"


EOF = _Eof()  # read_line's answer once the command's output has ended


@dataclass
class ExecResult:
    code: int
    stdout: str
    stderr: str


class ExecHandle(ABC):
    """A command running in a container, read line by line."""

    @abstractmethod
    def read_line(self, timeout: float):
        """The next line of stdout (without its newline); None if none came within ``timeout``
        seconds; ``EOF`` once stdout has ended."""

    @abstractmethod
    def wait(self, timeout: float) -> int | None:
        """The exit code, or None if the command has not ended within ``timeout`` seconds."""

    @abstractmethod
    def kill(self) -> None:
        """End the local side of the command (the last resort after a stop)."""

    @abstractmethod
    def stderr_text(self) -> str:
        """What the command wrote to stderr so far."""


class ContainerRuntime(ABC):
    @abstractmethod
    def start(self, image: str, name: str, user: str | None = None,
              labels: Mapping[str, str] | None = None) -> str:
        """Start a fresh container from ``image`` that stays up; return its id."""

    @abstractmethod
    def exec(self, container: str, argv: list[str], env: Mapping[str, str] | None = None,
             secret_env: Mapping[str, str] | None = None, user: str | None = None,
             workdir: str | None = None, timeout: float | None = None) -> ExecResult:
        """Run ``argv`` in the container to its end."""

    @abstractmethod
    def exec_stream(self, container: str, argv: list[str], env: Mapping[str, str] | None = None,
                    secret_env: Mapping[str, str] | None = None, user: str | None = None,
                    workdir: str | None = None) -> ExecHandle:
        """Start ``argv`` in the container and return a handle on its output."""

    @abstractmethod
    def copy_in(self, container: str, local_path: str, container_path: str) -> None:
        """Copy a local file or folder into the container."""

    @abstractmethod
    def copy_out(self, container: str, container_path: str, local_path: str) -> None:
        """Copy a file or folder out of the container."""

    @abstractmethod
    def stop_and_remove(self, container: str) -> None:
        """Stop the container and remove it."""

    @abstractmethod
    def restart(self, container: str) -> None:
        """Stop the container, which ends every process in it, and start it again; its files
        stay."""


class _PopenHandle(ExecHandle):
    def __init__(self, proc: subprocess.Popen) -> None:
        self._proc = proc
        self._lines: queue.Queue = queue.Queue()
        self._err: list[str] = []
        threading.Thread(target=self._pump_out, daemon=True).start()
        threading.Thread(target=self._pump_err, daemon=True).start()

    def _pump_out(self) -> None:
        for raw in self._proc.stdout:
            self._lines.put(raw.decode("utf-8", "replace").rstrip("\r\n"))
        self._lines.put(EOF)

    def _pump_err(self) -> None:
        for raw in self._proc.stderr:
            self._err.append(raw.decode("utf-8", "replace"))

    def read_line(self, timeout: float):
        try:
            return self._lines.get(timeout=max(timeout, 0.0))
        except queue.Empty:
            return None

    def wait(self, timeout: float) -> int | None:
        try:
            return self._proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            return None

    def kill(self) -> None:
        if self._proc.poll() is None:
            self._proc.kill()

    def stderr_text(self) -> str:
        return "".join(self._err)


class DockerCliRuntime(ContainerRuntime):
    """The Docker CLI. ``run`` and ``popen`` are injectable so tests can check the command lines
    without starting Docker."""

    def __init__(self, docker: str = "docker",
                 run: Callable[..., subprocess.CompletedProcess] = subprocess.run,
                 popen: Callable[..., subprocess.Popen] = subprocess.Popen) -> None:
        self.docker = docker
        self._run = run
        self._popen = popen

    # -- command lines -------------------------------------------------------------------------
    def exec_argv(self, container: str, argv: list[str], env: Mapping[str, str] | None,
                  secret_env: Mapping[str, str] | None, user: str | None,
                  workdir: str | None) -> list[str]:
        cmd = [self.docker, "exec"]
        if user:
            cmd += ["-u", user]
        if workdir:
            cmd += ["-w", workdir]
        for k, v in (env or {}).items():
            cmd += ["-e", f"{k}={v}"]
        for k in (secret_env or {}):
            cmd += ["-e", k]  # no value: the client takes it from its own environment
        return cmd + [container] + list(argv)

    @staticmethod
    def client_env(secret_env: Mapping[str, str] | None) -> dict[str, str]:
        e = dict(os.environ)
        e.update(secret_env or {})
        return e

    # -- the interface -------------------------------------------------------------------------
    def _check(self, cmd: list[str], timeout: float | None = None) -> str:
        p = self._run(cmd, capture_output=True, timeout=timeout)
        if p.returncode != 0:
            err = p.stderr.decode("utf-8", "replace") if isinstance(p.stderr, bytes) else p.stderr
            raise RuntimeError(f"{cmd[0]} {cmd[1]} failed ({p.returncode}): {err.strip()}")
        out = p.stdout
        return out.decode("utf-8", "replace") if isinstance(out, bytes) else (out or "")

    def start(self, image, name, user=None, labels=None):
        cmd = [self.docker, "run", "-d", "--name", name]
        if user:
            cmd += ["--user", user]
        for k, v in (labels or {}).items():
            cmd += ["--label", f"{k}={v}"]
        # The container's own process only keeps it up; the sessions run through exec.
        cmd += [image, "sleep", "infinity"]
        return self._check(cmd).strip()

    def exec(self, container, argv, env=None, secret_env=None, user=None, workdir=None,
             timeout=None):
        cmd = self.exec_argv(container, argv, env, secret_env, user, workdir)
        p = self._run(cmd, capture_output=True, timeout=timeout, env=self.client_env(secret_env))

        def text(b):
            return b.decode("utf-8", "replace") if isinstance(b, bytes) else (b or "")
        return ExecResult(p.returncode, text(p.stdout), text(p.stderr))

    def exec_stream(self, container, argv, env=None, secret_env=None, user=None, workdir=None):
        cmd = self.exec_argv(container, argv, env, secret_env, user, workdir)
        proc = self._popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, env=self.client_env(secret_env))
        return _PopenHandle(proc)

    def copy_in(self, container, local_path, container_path):
        self._check([self.docker, "cp", local_path, f"{container}:{container_path}"])

    def copy_out(self, container, container_path, local_path):
        self._check([self.docker, "cp", f"{container}:{container_path}", local_path])

    def stop_and_remove(self, container):
        self._check([self.docker, "rm", "-f", container])

    def restart(self, container):
        # ``docker stop -t 0``: SIGKILL to the container's main process at once; once it ends,
        # the container stops and every other process in it, those started by ``docker exec``
        # included, ends with it. ``docker start`` runs the main process again on the same
        # filesystem (Docker CLI reference, ``docker container stop`` and ``start``). NOT
        # VERIFIED on the benchmark's machine: the ChainSWE integration steps check it.
        self._check([self.docker, "stop", "-t", "0", container], timeout=300)
        self._check([self.docker, "start", container], timeout=300)
