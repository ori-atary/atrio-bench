"""One run: launch, stops, collection.

A run starts a fresh container from the task's image, gives Claude Code a configuration folder
of its own (``CLAUDE_CONFIG_DIR``), runs ``claude -p`` in it with streamed JSON output, and stops
at the first of:

- ``session_end``: the session ended by itself and nothing asks for another turn (the plain arm);
- ``wall_clock``: the run's wall-clock limit;
- ``token_safety_stop``: the run's tokens reached the safety stop;
- ``task_accepted``: the CTO recorded the task accepted (ATRIO arm; ``AcceptanceHook``, lane D3).

It then collects the run folder:

    <runs_dir>/<run_id>/
      config.json                the configuration file, byte for byte
      driver.jsonl               the driver's log
      sessions/NN/stream.jsonl   the session's stream-json output, line by line
      sessions/NN/results.json   every result message the session printed
      sessions/NN/stderr.txt     the session's stderr
      transcripts/...            CLAUDE_CONFIG_DIR/projects, copied out
      repo.bundle                the final repository (git bundle --all)
      summary.json               the stop, the token sum, the wall clock, the sessions

Scoring is not done here (lane D2).
"""

from __future__ import annotations

import json
import shutil
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

from .config import RunConfig
from .credential import KeySource, Redactor
from .log import DriverLog, utc_now_iso
from .runtime import EOF, ContainerRuntime
from .tokens import LiveEstimate, TokenLedger

# The variable Claude Code reads the API key from in print mode
# (code.claude.com/docs/en/env-vars, ANTHROPIC_API_KEY; headless runs: ATRIO harness facts).
KEY_VARIABLE = "ANTHROPIC_API_KEY"

# Inside the container. Generic paths, so the records carry no machine path.
BUNDLE_PATH = "/tmp/atrio-bench-final.bundle"

# Read deny rules written into the run's settings. `//` anchors at the filesystem root
# (code.claude.com/docs/en/permissions, path patterns); the docs call Read deny rules a
# "best-effort attempt" for Grep and Glob. NOT VERIFIED that they hold in bypassPermissions mode.
READ_DENY = ["Read(//proc/**)"]


class Clock:
    """Wall time for the log, a monotonic clock for the limits. The tests use a fake."""

    def monotonic(self) -> float:
        return time.monotonic()

    def now_iso(self) -> str:
        return utc_now_iso()


@dataclass
class Turn:
    """One session launch: a fresh session, or a resumed one with the next prompt."""
    prompt: str
    resume_session: str | None = None
    answer: dict | None = None  # the scripted CEO's per-question log fields, if this is an answer


@dataclass
class RunContext:
    config: RunConfig
    container: str
    runtime: ContainerRuntime
    ledger: TokenLedger
    sessions: list[dict] = field(default_factory=list)


class AcceptanceHook(ABC):
    """Whether the CTO has recorded the task accepted (ATRIO arm). Lane D3 implements it."""

    @abstractmethod
    def task_accepted(self, ctx: RunContext) -> bool: ...


class NeverAccepted(AcceptanceHook):
    def task_accepted(self, ctx: RunContext) -> bool:
        return False


class Continuation(ABC):
    """What follows a session that ended by itself: another turn, or nothing.

    For the scripted CEO (a later lane) it reads the session's final text as a question and
    returns the answer as a resumed turn, with the per-question log fields in ``Turn.answer``.
    """

    @abstractmethod
    def next_turn(self, ctx: RunContext, last_result: dict | None) -> Turn | None: ...


class NoContinuation(Continuation):
    """The plain arm: the session's own end is the run's end."""

    def next_turn(self, ctx, last_result):
        return None


def session_argv(cfg: RunConfig, turn: Turn) -> list[str]:
    """The Claude Code command line of one session.

    Flags: ``-p`` print mode; ``--output-format stream-json`` with ``--verbose``, as the headless
    page's streaming example pairs them; ``--model``; ``--max-budget-usd``, the spend backstop,
    print mode only; ``--resume <id>`` to continue a session under the same id
    (code.claude.com/docs/en/headless, cli-reference). No ``--permission-mode``: the mode comes
    from the run's settings file.
    """
    argv = [cfg.cli_bin, "-p", "--output-format", "stream-json", "--verbose",
            "--model", cfg.model, "--max-budget-usd", _num(cfg.max_budget_usd)]
    if turn.resume_session:
        argv += ["--resume", turn.resume_session]
    return argv + [turn.prompt]


def _num(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else repr(float(x))


def run_settings(cfg: RunConfig) -> dict:
    """The run's user settings, written to CLAUDE_CONFIG_DIR/settings.json.

    ``CLAUDE_CONFIG_DIR`` moves the user-level files, settings included (code.claude.com/docs/en/
    settings, "Find or create your settings files"). ``permissions.defaultMode`` values ``auto`` and
    ``bypassPermissions`` take effect only from user or managed settings (same page), so the
    mode is set here and not in the task repository's ``.claude/``.
    """
    return {"permissions": {"defaultMode": cfg.permission_mode, "deny": list(READ_DENY)}}


def session_env(cfg: RunConfig) -> dict[str, str]:
    """The session's environment, without the key.

    ``CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1`` strips credentials from the environments of the
    subprocesses Claude Code starts (Bash, hooks, stdio MCP servers) and, on Linux, runs Bash in
    its own PID namespace so it cannot read other processes' environments through /proc
    (code.claude.com/docs/en/env-vars, "What the subprocess environment scrub removes").
    """
    return {
        "CLAUDE_CONFIG_DIR": cfg.config_dir,
        "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1",
        "DISABLE_AUTOUPDATER": "1",
    }


class Run:
    def __init__(self, config: RunConfig, runtime: ContainerRuntime, key_source: KeySource,
                 runs_dir: str | Path, clock: Clock | None = None,
                 acceptance: AcceptanceHook | None = None,
                 continuation: Continuation | None = None, poll_s: float = 1.0) -> None:
        self.cfg = config
        self.runtime = runtime
        self.key_source = key_source
        self.run_dir = Path(runs_dir) / config.run_id
        self.clock = clock or Clock()
        self.acceptance = acceptance or NeverAccepted()
        self.continuation = continuation or NoContinuation()
        self.poll_s = poll_s
        self.ledger = TokenLedger()
        self.pidfile = f"{config.config_dir}/session.pid"

    # -- the whole run ------------------------------------------------------------------------
    def execute(self) -> dict:
        cfg = self.cfg
        if self.run_dir.exists():
            raise FileExistsError(f"the run folder for {cfg.run_id} exists already")
        key = self.key_source.get_key()
        self.redactor = Redactor([key])
        if self.redactor.found_in(cfg.raw):
            raise ValueError("the configuration file holds the API key; refused")
        self._key = key
        self.run_dir.mkdir(parents=True)
        (self.run_dir / "config.json").write_bytes(cfg.raw)
        self.log = DriverLog(self.run_dir / "driver.jsonl", self.redactor, self.clock.now_iso)

        self.start = self.clock.monotonic()
        self.deadline = self.start + cfg.wall_clock_limit_s
        stop: dict = {"reason": "error"}
        container = None
        ctx = None
        try:
            container = self.runtime.start(cfg.image, cfg.container_name, cfg.container_user,
                                           {"atrio-bench.run": cfg.run_id})
            self.log.event("container_started", image=cfg.image, container=cfg.container_name)
            ctx = RunContext(cfg, container, self.runtime, self.ledger)
            self._prepare(container)
            stop = self._turns(ctx)
        except Exception as e:  # recorded, then the collection still runs
            self.log.event("error", during="run", error=f"{type(e).__name__}: {e}")
            stop = {"reason": "error", "error": f"{type(e).__name__}: {e}"}
        elapsed = self.clock.monotonic() - self.start
        self.log.event("stop", reason=stop["reason"], elapsed_s=round(elapsed, 3),
                       tokens=self.ledger.total(),
                       **{k: v for k, v in stop.items() if k != "reason"})
        collected = {}
        if container is not None:
            collected = self._collect(container, ctx)
            try:
                self.runtime.stop_and_remove(container)
                self.log.event("container_removed", container=cfg.container_name)
            except Exception as e:
                self.log.event("error", during="remove", error=f"{type(e).__name__}: {e}")
        summary = {
            "run_id": cfg.run_id, "task_id": cfg.task_id, "arm": cfg.arm, "model": cfg.model,
            "image": cfg.image, "stop": stop, "wall_clock_s": round(elapsed, 3),
            "tokens": self.ledger.summary(),
            "cli_version": getattr(self, "cli_version", None),
            "sessions": ctx.sessions if ctx else [], "collected": collected,
        }
        self._write_text(self.run_dir / "summary.json", json.dumps(summary, indent=2))
        self._final_secret_check()
        return summary

    # -- before the first session -------------------------------------------------------------
    def _prepare(self, container: str) -> None:
        cfg = self.cfg
        settings = json.dumps(run_settings(cfg), indent=2)
        r = self.runtime.exec(container, ["sh", "-c",
                                          'mkdir -p "$1" && printf %s "$2" > "$1/settings.json"',
                                          "sh", cfg.config_dir, settings], user=cfg.container_user)
        if r.code != 0:
            raise RuntimeError(f"could not write the run's settings: {r.stderr.strip()}")
        self.log.event("settings_written", path=f"{cfg.config_dir}/settings.json",
                       settings=json.loads(settings))
        v = self.runtime.exec(container, [cfg.cli_bin, "--version"], env=session_env(cfg),
                              user=cfg.container_user)
        self.cli_version = v.stdout.strip() if v.code == 0 else None
        self.log.event("cli_version", version=self.cli_version, exit_code=v.code)

    # -- the turns ------------------------------------------------------------------------------
    def _over_limits(self) -> dict | None:
        if self.clock.monotonic() >= self.deadline:
            return {"reason": "wall_clock", "limit_s": self.cfg.wall_clock_limit_s}
        tss = self.cfg.token_safety_stop
        if tss is not None and self.ledger.total() >= tss:
            return {"reason": "token_safety_stop", "limit": tss}
        return None

    def _turns(self, ctx: RunContext) -> dict:
        turn = Turn(prompt=self.cfg.prompt)
        n = 0
        while True:
            n += 1
            stop, last = self._session(ctx, n, turn)
            if stop:
                return stop
            if self.acceptance.task_accepted(ctx):
                return {"reason": "task_accepted"}
            nxt = self.continuation.next_turn(ctx, last)
            if nxt is None:
                return {"reason": "session_end", "session": n}
            if nxt.answer is not None:
                self.log.event("answer", **nxt.answer)
            over = self._over_limits()
            if over:
                return over
            turn = nxt

    def _session(self, ctx: RunContext, n: int, turn: Turn) -> tuple[dict | None, dict | None]:
        cfg = self.cfg
        sdir = self.run_dir / "sessions" / f"{n:02d}"
        sdir.mkdir(parents=True)
        argv = session_argv(cfg, turn)
        # A small shell wrapper records the session's process id, so the driver can send it
        # SIGINT at a stop: the headless page says SIGINT ends the turn, while SIGTERM leaves it
        # unfinished with no result (code.claude.com/docs/en/headless, "Stop a run with SIGTERM").
        wrapped = ["sh", "-c", 'echo $$ > "$0"; exec "$@"', self.pidfile] + argv
        self.log.event("launch", session=n, argv=argv, resume=turn.resume_session,
                       model=cfg.model, max_budget_usd=cfg.max_budget_usd,
                       env=sorted(session_env(cfg)) + [KEY_VARIABLE])
        handle = self.runtime.exec_stream(ctx.container, wrapped, env=session_env(cfg),
                                          secret_env={KEY_VARIABLE: self._key},
                                          user=cfg.container_user, workdir=cfg.repo_dir)
        live = LiveEstimate()
        results: list[dict] = []
        session_id = turn.resume_session
        stop = None
        with (sdir / "stream.jsonl").open("w", encoding="utf-8", newline="\n") as stream:
            def take(line: str) -> None:
                nonlocal session_id
                stream.write(self.redactor.redact(line) + "\n")
                try:
                    ev = json.loads(line)
                except json.JSONDecodeError:
                    return
                if not isinstance(ev, dict):
                    return
                if isinstance(ev.get("session_id"), str) and ev["session_id"]:
                    session_id = ev["session_id"]
                if ev.get("type") == "result":
                    results.append(ev)
                    self.ledger.add_result(ev)
                    live.reset()  # the result's running total covers the messages so far
                elif ev.get("type") == "assistant":
                    live.add_event(ev)

            ended = False
            while True:
                remaining = self.deadline - self.clock.monotonic()
                if remaining <= 0:
                    stop = {"reason": "wall_clock", "limit_s": cfg.wall_clock_limit_s}
                    break
                line = handle.read_line(min(self.poll_s, remaining))
                if line is EOF:
                    ended = True
                    break
                if line is None:
                    continue
                take(line)
                tss = cfg.token_safety_stop
                if tss is not None and self.ledger.total() + live.total() >= tss:
                    stop = {"reason": "token_safety_stop", "limit": tss,
                            "at_tokens": self.ledger.total() + live.total(),
                            "includes_live_estimate": live.total() > 0}
                    break

            if not ended:
                ended = self._interrupt(ctx.container, handle, take)
        code = handle.wait(timeout=10)
        if session_id and not results:
            self.ledger.add_lower_bound(session_id, live.total())
        elif session_id and live.total():
            # Messages after the last result are not in any modelUsage figure: say so.
            self.ledger.warnings.append(
                f"session {session_id}: {live.total()} tokens after its last result are not in "
                "its modelUsage figure")
        self._write_text(sdir / "results.json", json.dumps(results, indent=2))
        self._write_text(sdir / "stderr.txt", handle.stderr_text())
        record = {"n": n, "session_id": session_id, "exit_code": code,
                  "results": len(results), "resumed": turn.resume_session,
                  "tokens": self.ledger.session_total(session_id) if session_id else 0,
                  "stopped_by_driver": stop is not None}
        ctx.sessions.append(record)
        self.log.event("session_end", **record)
        return stop, (results[-1] if results else None)

    def _interrupt(self, container: str, handle, take) -> bool:
        """SIGINT, then wait the grace period while still reading, then SIGTERM, then kill."""
        for sig in ("INT", "TERM"):
            self.runtime.exec(container, ["sh", "-c", f'kill -{sig} "$(cat "$0")"', self.pidfile],
                              user=self.cfg.container_user)
            self.log.event("signal", signal=f"SIG{sig}")
            until = self.clock.monotonic() + self.cfg.interrupt_grace_s
            while self.clock.monotonic() < until:
                line = handle.read_line(min(self.poll_s, until - self.clock.monotonic()))
                if line is EOF:
                    return True
                if line is not None:
                    take(line)
        handle.kill()
        self.log.event("signal", signal="local kill")
        return False

    # -- the collection -------------------------------------------------------------------------
    def _collect(self, container: str, ctx) -> dict:
        cfg = self.cfg
        out: dict = {}
        staging = self.run_dir / ".staging"
        staging.mkdir(exist_ok=True)
        try:
            r = self.runtime.exec(container, ["git", "-C", cfg.repo_dir, "bundle", "create",
                                              BUNDLE_PATH, "--all"], user=cfg.container_user)
            if r.code != 0:
                raise RuntimeError(f"git bundle failed ({r.code}): {r.stderr.strip()}")
            self.runtime.copy_out(container, BUNDLE_PATH, str(staging / "repo.bundle"))
            out["repo.bundle"] = self._keep(staging / "repo.bundle", self.run_dir / "repo.bundle")
        except Exception as e:
            out["repo.bundle"] = "failed"
            self.log.event("error", during="collect bundle", error=f"{type(e).__name__}: {e}")
        try:
            self.runtime.copy_out(container, f"{cfg.config_dir}/projects",
                                  str(staging / "projects"))
            kept = 0
            for f in sorted(p for p in (staging / "projects").rglob("*") if p.is_file()):
                dest = self.run_dir / "transcripts" / f.relative_to(staging / "projects")
                if self._keep(f, dest) != "dropped":
                    kept += 1
            out["transcripts"] = kept
            if ctx:
                for s in ctx.sessions:
                    hits = [str(p.relative_to(self.run_dir).as_posix())
                            for p in (self.run_dir / "transcripts").rglob(f"{s['session_id']}.jsonl")]
                    s["transcript"] = hits[0] if hits else None
        except Exception as e:
            out["transcripts"] = "failed"
            self.log.event("error", during="collect transcripts", error=f"{type(e).__name__}: {e}")
        shutil.rmtree(staging, ignore_errors=True)
        self.log.event("collect", **out)
        return out

    def _keep(self, src: Path, dest: Path) -> str:
        """Move a collected file into the run folder: redacted if it is text holding the key,
        dropped (and logged by name) if it is binary holding the key."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = src.read_bytes()
        if not self.redactor.found_in(data):
            shutil.move(str(src), str(dest))
            return "kept"
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            self.log.event("secret_found", file=dest.relative_to(self.run_dir).as_posix(),
                           action="dropped: binary file")
            src.unlink()
            return "dropped"
        self._write_text(dest, text)
        self.log.event("secret_found", file=dest.relative_to(self.run_dir).as_posix(),
                       action="redacted")
        src.unlink()
        return "redacted"

    def _write_text(self, path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.redactor.redact(text), encoding="utf-8", newline="\n")

    def _final_secret_check(self) -> None:
        leaks = [p.relative_to(self.run_dir).as_posix() for p in self.run_dir.rglob("*")
                 if p.is_file() and self.redactor.found_in(p.read_bytes())]
        self.log.event("secret_check", clean=not leaks, files=leaks)
        if leaks:
            raise RuntimeError(f"the key is in the run folder: {leaks}")

