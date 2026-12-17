"""One run: launch, stops, collection.

A run starts a fresh container from the task's image, gives Claude Code a configuration folder
of its own (``CLAUDE_CONFIG_DIR``) and a root-owned settings file, runs ``claude -p`` in it with
streamed JSON output, and stops at the first of:

- ``session_end``: the session ended by itself with a clean result and nothing asks for another
  turn (the plain arm);
- ``wall_clock``: the run's wall-clock limit;
- ``token_safety_stop``: the run's tokens reached the safety stop;
- ``task_accepted``: the CTO recorded the task accepted (ATRIO arm; ``AcceptanceHook``, lane D3);
- ``max_budget_usd``: the run's dollar backstop is spent, either as the session's own result
  (subtype ``error_max_budget_usd``) or because nothing of it is left for another launch;
- ``error_result``: the session's last result is an error (an ``error_*`` subtype, or
  ``is_error`` true); it is never handed on as a question;
- ``no_result``: the session ended by itself without printing a result;
- ``interrupted``: the driver itself was interrupted (Ctrl-C, ``SystemExit``); the session in the
  container is killed, the run is collected and the container removed, then the interruption is
  raised again;
- ``error``: the driver failed; the collection still runs.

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
import math
import re
import shutil
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

from .config import RunConfig
from .credential import KeySource, Redactor
from .log import DriverLog, utc_now_iso
from .runtime import EOF, ContainerRuntime
from .tokens import CUMULATIVE_SINCE, LiveEstimate, TokenLedger, result_total

# The variable Claude Code reads the API key from in print mode
# (code.claude.com/docs/en/env-vars, ANTHROPIC_API_KEY; headless runs: ATRIO harness facts).
KEY_VARIABLE = "ANTHROPIC_API_KEY"

# Inside the container. Generic paths, so the records carry no machine path.
BUNDLE_PATH = "/tmp/atrio-bench-final.bundle"

# The run's settings, written as root (mode 644, in a root-owned folder) and passed with
# ``--settings``, so the agent, which never runs as root (config.py), cannot rewrite them. Claude
# Code reloads settings files when they change, "including edits to ``permissions``"
# (code.claude.com/docs/en/settings), so a file in the agent-writable CLAUDE_CONFIG_DIR could be
# edited mid-run. Command-line settings rank above user and project settings, and a deny rule at
# any level holds (settings, "Settings precedence"); permission-modes lists ``--settings`` among the
# sources that may set ``bypassPermissions``. NOT VERIFIED on a run; see the lane file.
SETTINGS_PATH = "/etc/atrio-bench/settings.json"
ROOT_USER = "0"

# Read deny rules written into the run's settings. `//` anchors at the filesystem root
# (code.claude.com/docs/en/permissions, path patterns); the docs call Read deny rules a
# "best-effort attempt" for Grep and Glob. Documented to hold in every mode: "Deny rules block in
# every mode, including ``bypassPermissions``" (permission-modes). Not verified on a run.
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
    """What follows a session that ended by itself with a clean result: another turn, or nothing.

    For the scripted CEO (a later lane) it reads the session's final text as a question and
    returns the answer as a resumed turn, with the per-question log fields in ``Turn.answer``.
    It is called only with a result whose ``subtype`` is ``success`` and whose ``is_error`` is
    not true; an error result or a missing one stops the run first.
    """

    @abstractmethod
    def next_turn(self, ctx: RunContext, last_result: dict) -> Turn | None: ...


class NoContinuation(Continuation):
    """The plain arm: the session's own end is the run's end."""

    def next_turn(self, ctx, last_result):
        return None


def session_argv(cfg: RunConfig, turn: Turn, budget_usd: float | None = None) -> list[str]:
    """The Claude Code command line of one session.

    Flags: ``-p`` print mode; ``--output-format stream-json`` with ``--verbose``, as the headless
    page's streaming example pairs them; ``--model``; ``--max-budget-usd``, print mode only, here
    what is left of the run's backstop (see ``Run._launch_budget``); ``--settings``, the run's
    root-owned settings file; ``--resume <id>`` to continue a session under the same id
    (code.claude.com/docs/en/headless, cli-reference). No ``--permission-mode``: the mode comes
    from the settings file. ``--`` ends the options, so a prompt that begins with ``-`` is not
    read as a flag (NOT VERIFIED that the CLI honours ``--``; integration step 2).
    """
    budget = cfg.max_budget_usd if budget_usd is None else budget_usd
    argv = [cfg.cli_bin, "-p", "--output-format", "stream-json", "--verbose",
            "--model", cfg.model, "--max-budget-usd", _num(budget),
            "--settings", SETTINGS_PATH]
    if turn.resume_session:
        argv += ["--resume", turn.resume_session]
    return argv + ["--", turn.prompt]


def _num(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else repr(float(x))


def _version(text: str | None) -> tuple[int, int, int] | None:
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", text or "")
    return (int(m[1]), int(m[2]), int(m[3])) if m else None


def run_settings(cfg: RunConfig) -> dict:
    """The run's settings, written root-owned to ``SETTINGS_PATH`` and passed with ``--settings``.

    ``permissions.defaultMode`` values ``auto`` and ``bypassPermissions`` take no effect from
    project settings (code.claude.com/docs/en/settings), so the mode is set here and not in the
    task repository's ``.claude/``.
    """
    return {"permissions": {"defaultMode": cfg.permission_mode, "deny": list(READ_DENY)}}


def session_env(cfg: RunConfig) -> dict[str, str]:
    """The session's environment, without the key.

    ``CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1`` strips credentials from the environments of the
    subprocesses Claude Code starts (Bash, hooks, stdio MCP servers) and, on Linux, runs Bash in
    its own PID namespace so it cannot read other processes' environments through /proc
    (code.claude.com/docs/en/env-vars, "What the subprocess environment scrub removes"). The
    namespace is the expected weak point: Docker's default seccomp profile denies creating one;
    see driver/README.md, "The credential".
    """
    return {
        "CLAUDE_CONFIG_DIR": cfg.config_dir,
        "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1",
        "DISABLE_AUTOUPDATER": "1",
    }


def _result_stop(last: dict | None, n: int) -> dict | None:
    """A stop for a session whose own end is not a clean result; None if it is clean."""
    if last is None:
        return {"reason": "no_result", "session": n}
    subtype, is_error = last.get("subtype"), last.get("is_error") is True
    if subtype == "error_max_budget_usd":
        return {"reason": "max_budget_usd", "session": n, "subtype": subtype,
                "is_error": is_error}
    if is_error or subtype != "success":
        return {"reason": "error_result", "session": n, "subtype": subtype, "is_error": is_error}
    return None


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
        self._handle = None  # the running session's handle, while one runs

    # -- the whole run ------------------------------------------------------------------------
    def execute(self) -> dict:
        cfg = self.cfg
        if self.run_dir.exists():
            raise FileExistsError(f"the run folder for {cfg.run_id} exists already")
        # Stripped before use and before redaction, whatever the key source.
        key = self.key_source.get_key().strip()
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
        interrupted: BaseException | None = None
        try:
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
            except BaseException as e:  # Ctrl-C or SystemExit: end the session, keep the record
                interrupted = e
                stop = {"reason": "interrupted", "error": type(e).__name__}
                self.log.event("error", during="run", error=f"interrupted: {type(e).__name__}")
                if container is not None:
                    self._end_session(container)
            elapsed = self.clock.monotonic() - self.start
            self.log.event("stop", reason=stop["reason"], elapsed_s=round(elapsed, 3),
                           tokens=self.ledger.total(),
                           **{k: v for k, v in stop.items() if k != "reason"})
            collected = {}
            if container is not None:
                collected = self._collect(container, ctx)
        finally:
            # Whatever happened, even a second interruption, the container goes, and with it
            # every process in it: a killed local ``docker exec`` client does not end them.
            if container is not None:
                try:
                    self.runtime.stop_and_remove(container)
                    self.log.event("container_removed", container=cfg.container_name)
                except Exception as e:
                    self.log.event("error", during="remove", error=f"{type(e).__name__}: {e}")
        summary = {
            "run_id": cfg.run_id, "task_id": cfg.task_id, "arm": cfg.arm, "model": cfg.model,
            "image": cfg.image, "stop": stop, "wall_clock_s": round(elapsed, 3),
            "max_budget_usd": cfg.max_budget_usd,
            "tokens": self.ledger.summary(),
            "cli_version": getattr(self, "cli_version", None),
            "sessions": ctx.sessions if ctx else [], "collected": collected,
        }
        self._write_text(self.run_dir / "summary.json", json.dumps(summary, indent=2))
        self._final_secret_check()
        if interrupted is not None:
            raise interrupted
        return summary

    # -- before the first session -------------------------------------------------------------
    def _prepare(self, container: str) -> None:
        cfg = self.cfg
        # The agent must not be root, also when a named user maps to uid 0 (config.py, why).
        u = self.runtime.exec(container, ["id", "-u"], user=cfg.container_user)
        uid = u.stdout.strip()
        if u.code != 0 or not uid or uid == "0":
            raise RuntimeError(f"the container user {cfg.container_user!r} is root or unknown "
                               f"(id -u: {uid or u.stderr.strip()!r}); refused")
        self.log.event("agent_user", user=cfg.container_user, uid=uid)
        r = self.runtime.exec(container, ["mkdir", "-p", cfg.config_dir], user=cfg.container_user)
        if r.code != 0:
            raise RuntimeError(f"could not make the run's config folder: {r.stderr.strip()}")
        settings = json.dumps(run_settings(cfg), indent=2)
        r = self.runtime.exec(container, [
            "sh", "-c",
            'd=$(dirname "$1") && mkdir -p "$d" && printf %s "$2" > "$1" '
            '&& chmod 755 "$d" && chmod 644 "$1"',
            "sh", SETTINGS_PATH, settings], user=ROOT_USER)
        if r.code != 0:
            raise RuntimeError(f"could not write the run's settings: {r.stderr.strip()}")
        self.log.event("settings_written", path=SETTINGS_PATH, owner="root",
                       settings=json.loads(settings))
        v = self.runtime.exec(container, [cfg.cli_bin, "--version"], env=session_env(cfg),
                              user=cfg.container_user)
        self.cli_version = v.stdout.strip() if v.code == 0 else None
        self.log.event("cli_version", version=self.cli_version, exit_code=v.code)
        ver = _version(self.cli_version)
        if ver is None or ver < CUMULATIVE_SINCE:
            self.ledger.warnings.append(
                f"Claude Code version {self.cli_version!r} is not known to be "
                f"{'.'.join(map(str, CUMULATIVE_SINCE))} or later: a resumed session's totals may "
                "start at zero, and the token sum and the budget carried across resumes may "
                "undercount")

    # -- the turns ------------------------------------------------------------------------------
    def _over_limits(self) -> dict | None:
        if self.clock.monotonic() >= self.deadline:
            return {"reason": "wall_clock", "limit_s": self.cfg.wall_clock_limit_s}
        tss = self.cfg.token_safety_stop
        if tss is not None and self.ledger.total() >= tss:
            return {"reason": "token_safety_stop", "limit": tss}
        return None

    def _launch_budget(self) -> float | None:
        """What is left of the run's ``max_budget_usd`` for the next launch; None if nothing is.

        ``--max-budget-usd`` caps one launch, and on ``--resume`` "totals restored from earlier
        runs don't count toward it" (cli-reference). So each launch gets the run's cap less the
        spend so far: per session id the largest ``total_cost_usd`` seen, summed (tokens.py). That
        figure is cumulative only from v2.1.277, and a launch that ends with no result adds
        nothing to it, so the carried budget can be too large in those cases; the token safety
        stop, which the driver applies itself, stays the run's firm stop.
        """
        left = self.cfg.max_budget_usd - self.ledger.spent_usd()
        left = math.floor(round(left * 10000, 6)) / 10000  # rounded down to 1/100 cent
        return left if left > 0 else None

    def _turns(self, ctx: RunContext) -> dict:
        turn = Turn(prompt=self.cfg.prompt)
        n = 0
        while True:
            budget = self._launch_budget()
            if budget is None:
                return {"reason": "max_budget_usd", "limit_usd": self.cfg.max_budget_usd,
                        "spent_usd": round(self.ledger.spent_usd(), 6)}
            n += 1
            stop, last = self._session(ctx, n, turn, budget)
            if stop:
                return stop
            if self.acceptance.task_accepted(ctx):
                return {"reason": "task_accepted"}
            end = _result_stop(last, n)
            if end:
                return end
            nxt = self.continuation.next_turn(ctx, last)
            if nxt is None:
                return {"reason": "session_end", "session": n}
            if nxt.answer is not None:
                self.log.event("answer", **nxt.answer)
            over = self._over_limits()
            if over:
                return over
            turn = nxt

    def _session(self, ctx: RunContext, n: int, turn: Turn,
                 budget: float) -> tuple[dict | None, dict | None]:
        cfg = self.cfg
        sdir = self.run_dir / "sessions" / f"{n:02d}"
        sdir.mkdir(parents=True)
        argv = session_argv(cfg, turn, budget)
        before = self.ledger.session_total(turn.resume_session) if turn.resume_session else 0
        # A small shell wrapper records the session's process id, so the driver can send it
        # SIGINT at a stop: the headless page says SIGINT ends the turn, while SIGTERM leaves it
        # unfinished with no result (code.claude.com/docs/en/headless, "Stop a run with SIGTERM").
        wrapped = ["sh", "-c", 'echo $$ > "$0"; exec "$@"', self.pidfile] + argv
        self.log.event("launch", session=n, argv=argv, resume=turn.resume_session,
                       model=cfg.model, max_budget_usd=budget,
                       run_max_budget_usd=cfg.max_budget_usd,
                       env=sorted(session_env(cfg)) + [KEY_VARIABLE])
        handle = self.runtime.exec_stream(ctx.container, wrapped, env=session_env(cfg),
                                          secret_env={KEY_VARIABLE: self._key},
                                          user=cfg.container_user, workdir=cfg.repo_dir)
        self._handle = handle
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
        self._handle = None
        if session_id and not results:
            if self.ledger.has_result(session_id):
                # A resumed launch that printed no result: whether its spend was saved into the
                # session's totals (and so reaches a later result) is not known. Say so.
                self.ledger.warnings.append(
                    f"session {session_id}: launch {n} printed no result; its {live.total()} "
                    "tokens from assistant messages are not in the sum")
            else:
                self.ledger.add_lower_bound(session_id, live.total())
        elif session_id and live.total():
            # Messages after the last result are not in any modelUsage figure: say so.
            self.ledger.warnings.append(
                f"session {session_id}: {live.total()} tokens after its last result are not in "
                "its modelUsage figure")
        last = results[-1] if results else None
        if (turn.resume_session and last is not None and session_id == turn.resume_session
                and result_total(last) <= before):
            self.ledger.warnings.append(
                f"session {session_id}: the resumed launch {n} reports {result_total(last)} "
                f"tokens, not above the {before} before it; Claude Code before "
                f"{'.'.join(map(str, CUMULATIVE_SINCE))}, or after a launch that did not exit "
                "normally, starts a resumed session's totals at zero, so the sum may undercount")
        self._write_text(sdir / "results.json", json.dumps(results, indent=2))
        self._write_text(sdir / "stderr.txt", handle.stderr_text())
        cumulative = self.ledger.session_total(session_id) if session_id else 0
        same = session_id is not None and session_id == turn.resume_session
        record = {"n": n, "session_id": session_id, "exit_code": code,
                  "results": len(results), "resumed": turn.resume_session,
                  "result_subtype": last.get("subtype") if last else None,
                  "result_is_error": last.get("is_error") if last else None,
                  "max_budget_usd": budget,
                  # The session's running total after this launch, over all its launches: do not
                  # sum it over launches. launch_tokens is this launch's own increase; summed over
                  # every launch it gives tokens.total_tokens.
                  "session_tokens_cumulative": cumulative,
                  "launch_tokens": max(cumulative - (before if same else 0), 0),
                  "stopped_by_driver": stop is not None}
        ctx.sessions.append(record)
        self.log.event("session_end", **record)
        return stop, last

    def _signal(self, container: str, sig: str) -> None:
        """Send ``sig`` to the session's process inside the container, through its pid file."""
        self.runtime.exec(container, ["sh", "-c", f'kill -{sig} "$(cat "$0")"', self.pidfile],
                          user=self.cfg.container_user)
        self.log.event("signal", signal=f"SIG{sig}")

    def _interrupt(self, container: str, handle, take) -> bool:
        """SIGINT, then wait the grace period while still reading, then SIGTERM, then SIGKILL
        inside the container and the local kill. Killing only the local ``docker exec`` client
        would leave the session running in the container."""
        for sig in ("INT", "TERM"):
            self._signal(container, sig)
            until = self.clock.monotonic() + self.cfg.interrupt_grace_s
            while self.clock.monotonic() < until:
                line = handle.read_line(min(self.poll_s, until - self.clock.monotonic()))
                if line is EOF:
                    return True
                if line is not None:
                    take(line)
        self._signal(container, "KILL")
        handle.kill()
        self.log.event("signal", signal="local kill")
        return False

    def _end_session(self, container: str) -> None:
        """On the driver's own interruption: kill the running session in the container, then
        the local client. The container's removal, which follows, ends anything left."""
        handle, self._handle = self._handle, None
        if handle is None:
            return
        try:
            self._signal(container, "KILL")
        except Exception as e:
            self.log.event("error", during="end session", error=f"{type(e).__name__}: {e}")
        handle.kill()
        self.log.event("signal", signal="local kill")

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
