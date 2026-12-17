"""A run's configuration: one task, one arm, one model tier, one run id.

The configuration is read from a JSON file. The driver copies that file's bytes into the run's
record unchanged (``config.json``), so what was run is exactly what was asked for.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

# The permission modes the CLI reference lists for --permission-mode
# (code.claude.com/docs/en/cli-reference, "--permission-mode"). The driver does not pass the
# flag: it writes the mode into the run's user settings as permissions.defaultMode, because a
# run's permissions come from settings, never from a prompt (consult atrio-20261217-2, part 3).
PERMISSION_MODES = ("default", "acceptEdits", "plan", "auto", "dontAsk", "bypassPermissions")

ROOT_NAMES = ("root", "0")

_RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")


class ConfigError(ValueError):
    """The configuration file is missing a value or holds a wrong one."""


@dataclass(frozen=True)
class RunConfig:
    run_id: str
    task_id: str
    image: str
    arm: str
    model: str
    prompt: str
    repo_dir: str
    permission_mode: str
    wall_clock_limit_s: float
    max_budget_usd: float
    # Unset (None) is allowed only for the smoke run, which is what measures normal use; every
    # later run must give it (method/preregistration-draft.md, "The safety stop").
    token_safety_stop: int | None
    smoke_run: bool
    container_user: str  # never root
    cli_bin: str
    config_dir: str
    interrupt_grace_s: float
    raw: bytes  # the file's bytes, written to the record unchanged

    @property
    def container_name(self) -> str:
        return f"atrio-bench-{self.run_id}"


def _req_str(d: dict, key: str) -> str:
    v = d.get(key)
    if not isinstance(v, str) or not v.strip():
        raise ConfigError(f"'{key}' must be a non-empty string")
    return v


def _pos_num(d: dict, key: str, default: float | None = None) -> float:
    v = d.get(key, default)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0:
        raise ConfigError(f"'{key}' must be a positive number")
    return float(v)


def parse_config(raw: bytes) -> RunConfig:
    try:
        d = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ConfigError(f"not a JSON file: {e}") from e
    if not isinstance(d, dict):
        raise ConfigError("the configuration must be a JSON object")

    run_id = _req_str(d, "run_id")
    if not _RUN_ID.match(run_id):
        raise ConfigError("'run_id' may hold only letters, digits, '.', '_' and '-'")

    mode = _req_str(d, "permission_mode")
    if mode not in PERMISSION_MODES:
        raise ConfigError(f"'permission_mode' must be one of {', '.join(PERMISSION_MODES)}")

    repo_dir = _req_str(d, "repo_dir")
    if not repo_dir.startswith("/"):
        raise ConfigError("'repo_dir' must be an absolute path inside the container")

    smoke = d.get("smoke_run", False)
    if not isinstance(smoke, bool):
        raise ConfigError("'smoke_run' must be true or false")

    if "token_safety_stop" not in d:
        raise ConfigError("'token_safety_stop' must be given (null only for the smoke run)")
    tss = d["token_safety_stop"]
    if tss is None:
        if not smoke:
            raise ConfigError("'token_safety_stop' is unset: allowed only when 'smoke_run' is true")
    elif isinstance(tss, bool) or not isinstance(tss, int) or tss <= 0:
        raise ConfigError("'token_safety_stop' must be a positive whole number of tokens, or null")

    # Required, and not root. Claude Code refuses bypassPermissions as root ("cannot be used with
    # root/sudo privileges", code.claude.com/docs/en/permission-modes), and the run's settings
    # file is kept from the agent only by being root-owned (run.py, SETTINGS_PATH), which holds
    # only while the agent is not root. A named user that maps to uid 0 is refused at run time
    # (run.py, ``id -u``).
    user = d.get("container_user")
    if not isinstance(user, str) or not user.strip():
        raise ConfigError("'container_user' must be given: the agent must not run as root")
    if user.split(":", 1)[0] in ROOT_NAMES:
        raise ConfigError("'container_user' must not be root: the agent must not run as root")

    config_dir = d.get("config_dir", f"/tmp/atrio-bench-cc-config/{run_id}")
    if not isinstance(config_dir, str) or not config_dir.startswith("/"):
        raise ConfigError("'config_dir' must be an absolute path inside the container")

    cli_bin = d.get("cli_bin", "claude")
    if not isinstance(cli_bin, str) or not cli_bin:
        raise ConfigError("'cli_bin' must be a non-empty string")

    return RunConfig(
        run_id=run_id,
        task_id=_req_str(d, "task_id"),
        image=_req_str(d, "image"),
        arm=_req_str(d, "arm"),
        model=_req_str(d, "model"),
        prompt=_req_str(d, "prompt"),
        repo_dir=repo_dir,
        permission_mode=mode,
        wall_clock_limit_s=_pos_num(d, "wall_clock_limit_s"),
        max_budget_usd=_pos_num(d, "max_budget_usd"),
        token_safety_stop=tss,
        smoke_run=smoke,
        container_user=user,
        cli_bin=cli_bin,
        config_dir=config_dir.rstrip("/"),
        interrupt_grace_s=_pos_num(d, "interrupt_grace_s", 30),
        raw=raw,
    )


def load_config(path: str | Path) -> RunConfig:
    return parse_config(Path(path).read_bytes())
