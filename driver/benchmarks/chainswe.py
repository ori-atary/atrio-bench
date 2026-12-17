"""ChainSWE: its tasks, a leak-free task repository, the chain, the predictions and the scoring.

A ChainSWE task is a *sequence*: 3 to 5 bugs of one repository, fixed in order. This module runs
one sequence on one arm in the driver's launch shape 1 (Claude Code inside the task's container),
in ChainSWE's ``sequential`` mode: one container for the whole chain, step k starting from the
workspace the agent left after step k-1. Each step is one ``driver.run.Run``; the container is
shared between the steps through ``SharedContainer`` and removed once, at the chain's end.

Sources, read on 2026-12-17 (nothing here was run against them):
- Dataset ``C-lister/ChainSWE`` on Hugging Face, card at revision ``dcaa484``; the row format from
  the datasets-server ``/rows`` API (its ``features`` list), splits ``len_3``, ``len_4``, ``len_5``
  and ``unique``.
- Harness ``C-lister/SWE-Edit`` at commit ``cdf4907`` (cdf49074401c801606e2203d5b1a96823643e1e9),
  folder ``evaluation/chainswe/``: the runner ``main.py``, its helpers ``utils.py`` and the scorer
  ``evaluate.py``. "main.py L156" below means that file at that commit, that line.

Status: unit-tested against the fake runtime only. No real dataset row has gone through a real
container, and the scorer has not been run (it needs Docker and the task images). What is not
verified is marked NOT VERIFIED here and listed in board/lanes/d2-chainswe.md.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from ..config import PERMISSION_MODES, ROOT_NAMES, ConfigError, parse_config
from ..credential import KeySource, Redactor
from ..log import DriverLog
from ..run import AcceptanceHook, Clock, Continuation, Run
from ..runtime import ContainerRuntime, ExecHandle, ExecResult

DATASET = "C-lister/ChainSWE"
DATASET_REVISION = "dcaa484"
# Which split is canonical is open (research/chainswe.md, "Open questions").
SPLITS = ("len_3", "len_4", "len_5", "unique")
HARNESS = "C-lister/SWE-Edit"
HARNESS_COMMIT = "cdf49074401c801606e2203d5b1a96823643e1e9"
SCORER = "evaluation/chainswe/evaluate.py"  # inside a checkout of HARNESS at HARNESS_COMMIT
SCORER_TEST_TIMEOUT_S = 900  # evaluate.py L737, the default of --test-timeout

# The row fields this module reads, with their types, from the dataset's ``features``
# (datasets-server /rows, revision dcaa484). The runner and the scorer read the same names:
# main.py L156-L245 (run_sequential), L383-L405 (merge_agent_into_sequence); evaluate.py
# L432-L470 (process_sequence).
SEQUENCE_FIELDS = {"continuous_id": str, "repo": str, "base_commit": str, "docker_image": str,
                   "source": str}
BUG_FIELDS = {"swebench_instance_id": str, "problem_statement": str, "patch": str,
              "test_patch": str, "test_cmds": str, "FAIL_TO_PASS": list, "PASS_TO_PASS": list}

# What the runner copies into its predictions file, and nothing else: main.py L383-L385.
_SEQ_META_KEYS = ("continuous_id", "repo", "base_commit", "docker_image", "source", "date_range")
_BUG_KEEP_KEYS = ("swebench_instance_id", "patch", "test_patch", "test_cmds",
                  "FAIL_TO_PASS", "PASS_TO_PASS")

# Left out of every step's diff, as the runner leaves them out: utils.py L268-L271
# (get_git_diff_from_commit). Pathspecs relative to the repository root, so top-level files only.
DIFF_EXCLUDED = ("pyproject.toml", "tox.ini", "setup.py", "uv.lock")

# The longest prompt passed on the command line. Linux caps one argument at 32 pages
# (MAX_ARG_STRLEN, 131072 bytes, execve(2)); the driver passes the prompt as one argument.
MAX_PROMPT_BYTES = 131072 - 1

# Inside the container. Root-only while it exists, removed before any session starts.
LEAKCHECK_DIR = "/var/tmp/atrio-bench-leakcheck"
# Inside the container: the chain's bundle, made after each step's end, copied out, then removed.
CHAIN_BUNDLE_PATH = "/tmp/atrio-bench-chain.bundle"
# The refs the driver keeps in the task repository for the bundle: the task's first commit and
# each step's end commit.
CHAIN_REFS = "refs/atrio-bench/"
ROOT = "0"

# A step's own stops after which the chain goes on to the next bug; any other stop ends the chain.
# The runner goes on after a timeout (main.py L226-L227) and ends the sequence on any other
# exception (L248-L251); here an error or a missing result ends it too, the same for every arm.
CONTINUE_STOPS = ("session_end", "task_accepted", "wall_clock")
# The commit a step ends at, by kind of arm: the TL's decision, following consult part 4, "Outcome"
# (tests run on the final ``main``; "for the ATRIO arm only merged work counts; for the single
# arms, what they committed"). The ATRIO arm's end is the tip of ``main``; a single arm's, the
# commit it left checked out. Uncommitted and untracked work counts for no arm.
END_REFS = {"atrio": "refs/heads/main", "single": "HEAD"}
ARM_KINDS = tuple(END_REFS)
MODES = ("sequential",)  # sequential-memory and interleaved are not built

_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
# A user name, or name:group, that cannot be read as an option by chown or docker.
_USER = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*(:[A-Za-z0-9_][A-Za-z0-9_.-]*)?$")
_COMMIT = re.compile(r"^[0-9a-f]{40,64}$")


class ChainSWEError(RuntimeError):
    """A row, a repository or a score that cannot be used as it is."""


class LeakError(ChainSWEError):
    """The task repository would show the agent something it must not see."""


# -- tasks ----------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Bug:
    index: int  # 0-based, the list order: the order the runner and the scorer use
    instance_id: str
    problem_statement: str
    row: dict


@dataclass(frozen=True)
class Sequence:
    continuous_id: str
    repo: str
    base_commit: str
    docker_image: str
    source: str
    bugs: tuple[Bug, ...]
    row: dict

    @property
    def sha256(self) -> str:
        return hashlib.sha256(json.dumps(self.row, sort_keys=True).encode()).hexdigest()


def _typed(d: Mapping, fields: Mapping[str, type], where: str) -> None:
    for k, t in fields.items():
        if not isinstance(d.get(k), t):
            raise ChainSWEError(f"{where}: field {k!r} must be a {t.__name__}")


def parse_row(row: dict) -> Sequence:
    """One dataset row (one sequence), checked.

    The bugs are taken in list order, the order both the runner (main.py L211,
    ``enumerate(bug_fixes)``) and the scorer (evaluate.py L461) use. The row's own ``order``
    field (1-based) and ``swebench_instance_ids`` list must agree with it, or the row is refused:
    an order the files disagree on is not one to guess.
    """
    if not isinstance(row, dict):
        raise ChainSWEError("a row must be a JSON object")
    _typed(row, SEQUENCE_FIELDS, "row")
    if not re.fullmatch(r"[0-9a-f]{7,40}", row["base_commit"]):
        raise ChainSWEError("row: 'base_commit' is not a commit id")
    fixes = row.get("bug_fixes")
    if not isinstance(fixes, list) or not fixes:
        raise ChainSWEError("row: 'bug_fixes' must be a non-empty list")
    bugs = []
    for i, b in enumerate(fixes):
        if not isinstance(b, dict):
            raise ChainSWEError(f"bug {i}: not an object")
        _typed(b, BUG_FIELDS, f"bug {i}")
        if not b["problem_statement"].strip():
            raise ChainSWEError(f"bug {i}: empty problem statement")
        if "order" in b and b["order"] != i + 1:
            raise ChainSWEError(f"bug {i}: 'order' is {b['order']!r}, not {i + 1}: list order and "
                                "'order' disagree")
        bugs.append(Bug(i, b["swebench_instance_id"], b["problem_statement"], b))
    ids = row.get("swebench_instance_ids")
    if ids is not None and ids != [b.instance_id for b in bugs]:
        raise ChainSWEError("row: 'swebench_instance_ids' disagrees with the bugs' order")
    if "length" in row and row["length"] != len(bugs):
        raise ChainSWEError("row: 'length' disagrees with the number of bugs")
    return Sequence(row["continuous_id"], row["repo"], row["base_commit"], row["docker_image"],
                    row["source"], tuple(bugs), row)


def _rows_of(text: str) -> list[dict]:
    """Rows from a JSONL export (one row per line) or a datasets-server ``/rows`` answer (one
    JSON object whose ``rows`` list holds ``{"row_idx", "row", "truncated_cells"}``)."""
    try:
        doc = json.loads(text)
    except json.JSONDecodeError:
        doc = None
    if isinstance(doc, dict) and isinstance(doc.get("rows"), list):
        out = []
        for r in doc["rows"]:
            # The API truncates large cells and names them here; a truncated row is unusable.
            if r.get("truncated_cells"):
                raise ChainSWEError(f"row {r.get('row_idx')}: the API truncated cells "
                                    f"{r['truncated_cells']}")
            out.append(r["row"])
        return out
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def load_sequence(path: str | Path, continuous_id: str) -> Sequence:
    """The sequence ``continuous_id`` from a file of rows of one split (see ``_rows_of``)."""
    rows = [r for r in _rows_of(Path(path).read_text(encoding="utf-8"))
            if isinstance(r, dict) and r.get("continuous_id") == continuous_id]
    if len(rows) != 1:
        raise ChainSWEError(f"{continuous_id!r}: {len(rows)} rows in {Path(path).name}, not 1")
    return parse_row(rows[0])


def rows_api_url(split: str, offset: int = 0, length: int = 100) -> str:
    """The datasets-server URL for rows of one split (at most 100 rows per call). Building the
    URL fetches nothing; the rows API serves the dataset's current revision, so the record keeps
    the revision the operator pinned (``dataset_revision``)."""
    if split not in SPLITS:
        raise ChainSWEError(f"unknown split {split!r}")
    return ("https://datasets-server.huggingface.co/rows?dataset=C-lister%2FChainSWE"
            f"&config=default&split={split}&offset={int(offset)}&length={int(length)}")


def detect_repo_dir(seq: Sequence, image_workdir: str | None) -> str:
    """Where the task repository is, by the runner's rule (main.py L50-L65): an explicit
    ``cd /X`` anywhere in the first bug's ``test_cmds``, then the image's WORKDIR, then ``/app``
    for ``swebench-pro`` (compared case-blind), else ``/testbed``. The scorer's rule
    (evaluate.py L123-L124) differs: it takes ``cd`` only at the start of ``test_cmds`` or after
    ``&&``, and compares ``source`` exactly; where the two disagree, the patch's root would not be
    the scorer's (board/lanes/d2-chainswe.md). ``image_workdir`` is what ``pwd`` prints in a
    ``docker exec`` with no ``-w``, which runs "in the default directory of the container", the
    image's WORKDIR if it sets one
    (Docker CLI reference, ``docker container exec``). An unset WORKDIR reads as ``/`` here and
    is treated as unset; an image whose WORKDIR is ``/`` itself would differ (NOT VERIFIED that
    any image does)."""
    m = re.search(r"cd\s+(/[^\s&|;]+)", seq.bugs[0].row.get("test_cmds") or "")
    if m:
        return m.group(1).rstrip("/") or "/"
    if image_workdir and image_workdir != "/":
        return image_workdir.rstrip("/")
    return "/app" if seq.source.lower() == "swebench-pro" else "/testbed"


# -- the chain's configuration --------------------------------------------------------------------
@dataclass(frozen=True)
class ChainConfig:
    chain_id: str
    dataset_file: str
    split: str
    dataset_revision: str
    continuous_id: str
    arm: str
    model: str
    model_name_or_path: str
    permission_mode: str
    container_user: str
    step_wall_clock_limit_s: float
    token_safety_stop: int | None  # the whole chain's, over every step
    smoke_run: bool
    max_budget_usd: float  # the whole chain's, over every step
    mode: str
    arm_kind: str  # "atrio" or "single": which commit a step ends at (END_REFS)
    repo_dir: str | None
    cli_bin: str
    interrupt_grace_s: float
    raw: bytes


def parse_chain_config(raw: bytes) -> ChainConfig:
    try:
        d = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ConfigError(f"not a JSON file: {e}") from e
    if not isinstance(d, dict):
        raise ConfigError("the configuration must be a JSON object")

    def s(key, default=None):
        v = d.get(key, default)
        if not isinstance(v, str) or not v.strip():
            raise ConfigError(f"'{key}' must be a non-empty string")
        return v

    def pos(key, default=None):
        v = d.get(key, default)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0:
            raise ConfigError(f"'{key}' must be a positive number")
        return float(v)

    chain_id = s("chain_id")
    if not _ID.match(chain_id):
        raise ConfigError("'chain_id' may hold only letters, digits, '.', '_' and '-'")
    split = s("split")
    if split not in SPLITS:
        raise ConfigError(f"'split' must be one of {', '.join(SPLITS)}")
    mode = s("mode", "sequential")
    if mode not in MODES:
        raise ConfigError(f"'mode' must be one of {', '.join(MODES)}: the others are not built")
    if "patch_source" in d:
        raise ConfigError("'patch_source' is gone: a step's end commit follows 'arm_kind'")
    arm_kind = s("arm_kind")
    if arm_kind not in ARM_KINDS:
        raise ConfigError(f"'arm_kind' must be one of {', '.join(ARM_KINDS)}")
    pm = s("permission_mode")
    if pm not in PERMISSION_MODES:
        raise ConfigError(f"'permission_mode' must be one of {', '.join(PERMISSION_MODES)}")
    user = s("container_user")
    if not _USER.match(user):
        raise ConfigError("'container_user' must be a user name or uid, optionally ':group'")
    if user.split(":", 1)[0] in ROOT_NAMES:
        raise ConfigError("'container_user' must not be root: the agent must not run as root")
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
    repo_dir = d.get("repo_dir")
    if repo_dir is not None and (not isinstance(repo_dir, str) or not repo_dir.startswith("/")):
        raise ConfigError("'repo_dir' must be an absolute path inside the container, or absent")
    model = s("model")
    return ChainConfig(
        chain_id=chain_id, dataset_file=s("dataset_file"), split=split,
        dataset_revision=s("dataset_revision", DATASET_REVISION),
        continuous_id=s("continuous_id"), arm=s("arm"), model=model,
        model_name_or_path=s("model_name_or_path", model), permission_mode=pm,
        container_user=user, step_wall_clock_limit_s=pos("step_wall_clock_limit_s"),
        token_safety_stop=tss, smoke_run=smoke, max_budget_usd=pos("max_budget_usd"),
        mode=mode, arm_kind=arm_kind,
        repo_dir=repo_dir.rstrip("/") if repo_dir else None, cli_bin=s("cli_bin", "claude"),
        interrupt_grace_s=pos("interrupt_grace_s", 30), raw=raw)


def step_run_id(k: int) -> str:
    return f"step-{k:02d}"


def step_config(cfg: ChainConfig, seq: Sequence, bug: Bug, repo_dir: str,
                tokens_left: int | None, usd_left: float) -> bytes:
    """The ``RunConfig`` file of step ``bug.index + 1``. The prompt is the bug's own problem
    statement, verbatim, for every arm. The token safety stop and the dollar backstop are what is
    left of the chain's after the steps before (each step's run counts from zero)."""
    prompt = bug.problem_statement
    if len(prompt.encode("utf-8")) > MAX_PROMPT_BYTES:
        raise ChainSWEError(f"bug {bug.instance_id}: the problem statement is over "
                            f"{MAX_PROMPT_BYTES} bytes, too long for one command-line argument")
    d = {
        "run_id": step_run_id(bug.index + 1), "task_id": bug.instance_id,
        "image": seq.docker_image, "arm": cfg.arm, "model": cfg.model, "prompt": prompt,
        "repo_dir": repo_dir, "permission_mode": cfg.permission_mode,
        "wall_clock_limit_s": cfg.step_wall_clock_limit_s, "token_safety_stop": tokens_left,
        "smoke_run": cfg.smoke_run, "max_budget_usd": usd_left,
        "container_user": cfg.container_user, "cli_bin": cfg.cli_bin,
        "interrupt_grace_s": cfg.interrupt_grace_s,
    }
    return json.dumps(d, indent=1, ensure_ascii=False).encode("utf-8")


# -- one container for the whole chain ------------------------------------------------------------
class SharedContainer(ContainerRuntime):
    """The chain's container, lent to each step's ``Run``: ``start`` hands back the running
    container instead of a fresh one, ``stop_and_remove`` does nothing (the chain restarts the
    container after each step, which ends every process in it, and removes it at its end),
    everything else goes to the real runtime. ``Run`` is used unchanged."""

    def __init__(self, inner: ContainerRuntime, container: str, image: str) -> None:
        self.inner, self.container, self.image = inner, container, image

    def start(self, image, name, user=None, labels=None):
        if image != self.image:
            raise ChainSWEError(f"a step asked for image {image!r}, the chain runs {self.image!r}")
        return self.container

    def exec(self, container, argv, env=None, secret_env=None, user=None, workdir=None,
             timeout=None) -> ExecResult:
        return self.inner.exec(container, argv, env=env, secret_env=secret_env, user=user,
                               workdir=workdir, timeout=timeout)

    def exec_stream(self, container, argv, env=None, secret_env=None, user=None,
                    workdir=None) -> ExecHandle:
        return self.inner.exec_stream(container, argv, env=env, secret_env=secret_env, user=user,
                                      workdir=workdir)

    def copy_in(self, container, local_path, container_path):
        self.inner.copy_in(container, local_path, container_path)

    def copy_out(self, container, container_path, local_path):
        self.inner.copy_out(container, container_path, local_path)

    def stop_and_remove(self, container):
        pass

    def restart(self, container):
        self.inner.restart(container)


# -- the leak-free repository ---------------------------------------------------------------------
# Each step is one ``sh -c`` script; ``$0`` names the step, so the records (and the tests) can tell
# them apart. Every git that commits passes ``--no-verify`` and an empty hooks path, so no hook
# planted in the repository runs.
# ``core.fsmonitor`` empty: no monitor command from the repository's config runs either.
_GIT_ID = ("-c user.name=atrio-bench -c user.email=atrio-bench@invalid -c commit.gpgsign=false "
           "-c core.hooksPath=/dev/null -c core.fsmonitor=")

# Step 1 (as root): the agent's user owns the repository, so it can work in it.
S_CHOWN = 'chown -R -- "$1" "$2"'

# Step 2 (as the agent's user): the tree of the base commit, with a history of one commit.
# Reset and clean as the scorer does at the start (evaluate.py L457-L459: ``git reset --hard
# <base> && git clean -fd``; ignored files, such as built extensions the environment needs, stay).
# Then the old .git goes, with every commit, tag, branch, remote, reflog and stash in it, and a new
# repository holds exactly the files the base commit tracks, in one commit on ``main``. The new
# tree id must equal the base commit's tree id: then the agent's repository is the base, file for
# file and mode for mode, and the scorer's patches, made against the base, apply to it.
# ``--pathspec-from-file`` needs git 2.26 or later (NOT VERIFIED on the images' git).
S_REBUILD = (
    'set -eu; cd "$1"; base="$2"; '
    'git cat-file -e "$base^{commit}"; '
    'git reset -q --hard "$base"; git clean -q -fd; '
    'tree=$(git rev-parse "$base^{tree}"); '
    'list=$(mktemp); git ls-files -z > "$list"; '
    'rm -rf .git; git init -q; git symbolic-ref HEAD refs/heads/main; '
    'git --literal-pathspecs add -f --pathspec-from-file="$list" --pathspec-file-nul; '
    'rm -f "$list"; '
    'GIT_AUTHOR_DATE="2000-01-01T00:00:00Z" GIT_COMMITTER_DATE="2000-01-01T00:00:00Z" '
    f'git {_GIT_ID} commit -q --no-verify -m "Task start"; '
    'echo "$tree $(git rev-parse "HEAD^{tree}") $(git rev-parse HEAD)"'
)

# Step 3 (as root): no other git repository in the container holds the base commit, so no copy
# of the project's history is left elsewhere (a second clone, a cache). Scans the root
# filesystem only (``-xdev``) and skips the new .git. Exit 3 if find or git is missing, so a scan
# that could not run is never read as a clean one. ``-c safe.directory=*`` lets root read
# repositories other users own; git honours it from the command line (git-config, "Protected
# configuration") from 2.36 (NOT VERIFIED on the images' git).
S_OTHER_REPOS = (
    'command -v find >/dev/null && command -v git >/dev/null || exit 3; '
    'base="$1"; new="$2/.git"; '
    "find / -xdev \\( -path /proc -o -path \"$new\" \\) -prune -o -name '*.git' -print "
    '2>/dev/null | while IFS= read -r g; do '
    "git -c safe.directory='*' --git-dir=\"$g\" cat-file -e \"$base^{commit}\" 2>/dev/null "
    '&& echo "$g"; done; exit 0'
)

# Step 4 (as root, the patches in a root-only folder): neither the hidden tests (each bug's
# ``test_patch``) nor the fixes (``patch``) are in the tree already. ``git apply --check -R``
# succeeding means the patch's result is there. Exit 0 is "present", exit 1 "absent"; anything
# else is an error and stops the run, never read as "absent". Git apply's exit codes, 1 for a
# patch that does not apply and 128 for input that is not a patch, were seen with git 2.51 in the
# unit tests (ShellStepsTest); NOT VERIFIED with the images' own git. Weak for bug k > 0: its
# patches are made against the tree after bugs 0..k-1, so their context may not match the base
# even if leaked.
S_LEAKCHECK = (
    'cd "$1" || exit 5; d="$2"; n="$3"; i=0; '
    'while [ "$i" -lt "$n" ]; do for kind in test gold; do f="$d/$kind-$i.patch"; '
    '[ -s "$f" ] || continue; '
    "git -c safe.directory='*' apply --check -R \"$f\" >/dev/null 2>&1; rc=$?; "
    'case $rc in 0) echo "present $kind $i";; 1) ;; *) echo "error $kind $i $rc"; exit 4;; esac; '
    'done; i=$((i+1)); done; exit 0'
)
S_LOCK = 'chown -R 0:0 "$1" && chmod -R go-rwx "$1"'
S_REMOVE = 'rm -rf "$1" && test ! -e "$1"'

# After each step, before its patch is taken and before the next step (as root): no process of the
# agent's user is left. ``$1`` is the agent's uid; ``$2``, the process table's root, is ``/proc``
# except in the tests. Prints the pid of every process whose real, effective, saved or filesystem
# uid (the ``Uid:`` line of ``/proc/<pid>/status``, proc(5)) is the agent's. Exit 3 if the table
# cannot be read, or if the status of process 1 (the container's keep-alive, always there) cannot
# be read the way every other is (``cat`` missing from the image, say), so a check that could not
# run is never read as an empty one. The chain's container runs its own keep-alive process as root,
# so no process of the agent's uid is expected.
S_AGENT_PROCS = (
    'uid="$1"; p="${2:-/proc}"; [ -d "$p/1" ] && cat "$p/1/status" >/dev/null 2>&1 || exit 3; '
    'for d in "$p"/[0-9]*; do n="${d##*/}"; '
    'cat "$d/status" 2>/dev/null | while read -r k r e s f; do '
    '[ "$k" = "Uid:" ] || continue; '
    'for x in "$r" "$e" "$s" "$f"; do if [ "$x" = "$uid" ]; then echo "$n"; break; fi; done; '
    'break; done; done; exit 0'
)

# The commit a step ended at (as the agent's user): ``$2`` is ``refs/heads/main`` for the ATRIO
# arm, ``HEAD`` for a single arm (END_REFS). Nothing is added or committed: work the agent did not
# commit (or, for the ATRIO arm, did not merge to ``main``) is not counted.
S_END = f'set -eu; cd "$1"; git {_GIT_ID} rev-parse --verify -q "$2^{{commit}}"'

# The step's diff: from the commit the step started at to the one it ended at, as the runner's
# ``git diff <prev_head> HEAD -- <exclusions>`` (utils.py L271). The scorer applies each
# ``model_patch`` with a plain ``git apply`` (evaluate.py L137), so the diff's form is fixed by the
# command line, whatever the agent wrote into the repository's config (``-c`` on the command line
# outranks the repository's file, git-config "FILES"): three lines of context (``git apply``
# refuses zero-context hunks without ``--unidiff-zero``); hunks not merged across unchanged lines;
# blank context lines kept as " " lines; no renames or copies (each file its own delete and add);
# paths from the repository root, quoted git's default way, with ``a/`` and ``b/`` prefixes;
# submodules as plain commit lines; external diff, textconv and colour off; ``--binary`` with full
# object ids, so a changed binary file is a patch ``git apply`` can apply rather than "Binary files
# differ", which it refuses. ``diff.relative`` is a config only (from git 2.28), so older gits
# ignore it.
_DIFF_CONFIG = ("-c diff.context=3 -c diff.interHunkContext=0 -c diff.suppressBlankEmpty=false "
                "-c diff.noprefix=false -c diff.mnemonicPrefix=false -c diff.relative=false "
                "-c diff.renames=false -c core.quotePath=true")
S_DIFF = ('set -eu; cd "$1"; '
          f'git {_GIT_ID} {_DIFF_CONFIG} --no-pager diff -U3 --inter-hunk-context=0 --no-renames '
          '--no-color --no-ext-diff --no-textconv --binary --full-index --submodule=short '
          '--diff-algorithm=myers --src-prefix=a/ --dst-prefix=b/ "$2" "$3" -- '
          + " ".join(f"':!{p}'" for p in DIFF_EXCLUDED))

# After each step's patch (as the agent's user): the driver's refs, ``refs/atrio-bench/<name>``,
# are set again from the record (``name=commit`` arguments: the task's first commit and every step's
# end so far), any other ref under that name is deleted, and the whole repository goes into one
# bundle at ``$2``, whose heads are printed for the driver to check. So the last bundle holds
# every step's end commit, the last step's included.
S_BUNDLE = (
    'set -eu; cd "$1"; out="$2"; shift 2; '
    f'git {_GIT_ID} for-each-ref --format="delete %(refname)" {CHAIN_REFS} '
    f'| git {_GIT_ID} update-ref --stdin; '
    f'for x in "$@"; do git {_GIT_ID} update-ref "{CHAIN_REFS}${{x%%=*}}" "${{x#*=}}"; done; '
    f'rm -f "$out"; git {_GIT_ID} bundle create "$out" --all; '
    f'git {_GIT_ID} bundle list-heads "$out"'
)


def _sh(script: str, name: str, *args: str) -> list[str]:
    return ["sh", "-c", script, f"atrio-bench-{name}", *args]


def _ok(r: ExecResult, what: str) -> str:
    if r.code != 0:
        raise ChainSWEError(f"{what} failed ({r.code}): {(r.stderr or r.stdout).strip()[-2000:]}")
    return r.stdout


def prepare_repository(runtime: ContainerRuntime, container: str, seq: Sequence, repo_dir: str,
                       user: str, log: DriverLog | None = None) -> dict:
    """Make the repository the agent will see: the base commit's files, one commit of history,
    no hidden tests, no fixes; owned by the agent's user. Runs before any session starts, so no
    agent process exists while the patches are in the container. Returns the record; raises
    ``LeakError`` on a leak and ``ChainSWEError`` on any step that fails."""
    rec: dict = {"repo_dir": repo_dir, "base_commit": seq.base_commit}
    _ok(runtime.exec(container, _sh(S_CHOWN, "chown", user, repo_dir), user=ROOT,
                     timeout=1800), "chown")
    out = _ok(runtime.exec(container, _sh(S_REBUILD, "rebuild", repo_dir, seq.base_commit),
                           user=user, timeout=1800), "rebuilding the history").split()
    if len(out) != 3:
        raise ChainSWEError(f"rebuilding the history: unexpected output {out!r}")
    base_tree, new_tree, head = out
    if not all(_COMMIT.match(x) for x in out):
        raise ChainSWEError(f"rebuilding the history: unexpected output {out!r}")
    rec.update(base_tree=base_tree, task_tree=new_tree, task_head=head)
    if base_tree != new_tree:
        raise LeakError(f"the rebuilt tree {new_tree} is not the base commit's tree {base_tree}")
    found = _ok(runtime.exec(container, _sh(S_OTHER_REPOS, "other-repos", seq.base_commit,
                                            repo_dir), user=ROOT, timeout=1800),
                "the scan for other repositories").split("\n")
    found = [f for f in found if f.strip()]
    rec["other_repositories_with_base"] = found
    if found:
        raise LeakError(f"other git repositories in the container hold the base commit: {found}")
    rec["patches_present"] = _check_patches(runtime, container, seq, repo_dir)
    if rec["patches_present"]:
        raise LeakError(f"hidden tests or fixes are already in the tree: "
                        f"{rec['patches_present']}")
    if log:
        log.event("repository_prepared", **rec)
    return rec


def _check_patches(runtime: ContainerRuntime, container: str, seq: Sequence,
                   repo_dir: str) -> list[str]:
    local = Path(tempfile.mkdtemp(prefix="atrio-bench-leakcheck-"))
    try:
        for b in seq.bugs:
            (local / f"test-{b.index}.patch").write_text(b.row["test_patch"], encoding="utf-8",
                                                         newline="")
            (local / f"gold-{b.index}.patch").write_text(b.row["patch"], encoding="utf-8",
                                                         newline="")
        _ok(runtime.exec(container, _sh(S_REMOVE, "leakcheck-clear", LEAKCHECK_DIR), user=ROOT),
            "clearing the leak-check folder")
        try:
            # docker cp: a source folder copied to a path that does not exist becomes that folder
            # (Docker CLI reference, ``docker container cp``).
            runtime.copy_in(container, str(local), LEAKCHECK_DIR)
            _ok(runtime.exec(container, _sh(S_LOCK, "leakcheck-lock", LEAKCHECK_DIR), user=ROOT),
                "locking the leak-check folder")
            r = runtime.exec(container, _sh(S_LEAKCHECK, "leakcheck", repo_dir, LEAKCHECK_DIR,
                                            str(len(seq.bugs))), user=ROOT, timeout=1800)
            if r.code != 0:
                raise ChainSWEError(f"the leak check could not run ({r.code}): "
                                    f"{(r.stdout + r.stderr).strip()[-2000:]}")
            return [l.strip() for l in r.stdout.splitlines() if l.startswith("present ")]
        finally:
            # Always, also when a check failed: the fixes must not stay in the container.
            _ok(runtime.exec(container, _sh(S_REMOVE, "leakcheck-remove", LEAKCHECK_DIR),
                             user=ROOT), "removing the leak-check folder")
    finally:
        shutil.rmtree(local, ignore_errors=True)


def take_patch(runtime: ContainerRuntime, container: str, repo_dir: str, user: str,
               end_ref: str, start_head: str) -> tuple[str, str]:
    """After a step, once no process of the agent is left: the commit it ended at (``end_ref``,
    END_REFS), and the diff from ``start_head``, the commit it started at (the task's first commit
    for step 1, the previous step's end otherwise), to it."""
    head = _ok(runtime.exec(container, _sh(S_END, "end", repo_dir, end_ref), user=user,
                            timeout=600), f"the step's end commit ({end_ref})").strip()
    if not _COMMIT.match(head):
        raise ChainSWEError(f"the step's end commit: not a commit id: {head!r}")
    diff = _ok(runtime.exec(container, _sh(S_DIFF, "diff", repo_dir, start_head, head),
                            user=user, timeout=600), "the step's diff")
    return head, diff


# -- predictions ----------------------------------------------------------------------------------
def predictions_record(seq: Sequence, patches: list[str], mode: str, model_name: str) -> dict:
    """One line of the predictions JSONL, in the shape the runner writes (main.py L383-L405,
    ``merge_agent_into_sequence``) and the scorer reads (evaluate.py L649-L666: in ``sequential``
    mode each bug's ``patch`` is replaced by its ``model_patch``; L432-L470 read
    ``continuous_id``, ``base_commit``, ``docker_image``, ``source`` and each bug's
    ``swebench_instance_id``, ``test_patch``, ``test_cmds``, ``FAIL_TO_PASS``, ``PASS_TO_PASS``).
    A bug with no patch gets ``""``, as the runner's merge gives it."""
    if len(patches) != len(seq.bugs):
        raise ChainSWEError("one patch per bug")
    out = {k: seq.row[k] for k in _SEQ_META_KEYS if k in seq.row}
    bugs = []
    for b, p in zip(seq.bugs, patches):
        m = {k: b.row[k] for k in _BUG_KEEP_KEYS if k in b.row}
        m["model_patch"] = p
        bugs.append(m)
    out["bug_fixes"] = bugs
    out["mode"] = mode
    out["model_name_or_path"] = model_name
    return out


def prediction_sha256(record: dict) -> str:
    """The scorer's fingerprint of a predictions line (evaluate.py L424-L425,
    ``sequence_fingerprint``), which it writes into every result row (L559-L569)."""
    return hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()


# -- the chain ------------------------------------------------------------------------------------
class _FixedKey(KeySource):
    def __init__(self, key: str) -> None:
        self._key = key

    def get_key(self) -> str:
        return self._key


class ChainRun:
    """One ChainSWE sequence on one arm. The chain folder:

        <runs_dir>/<chain_id>/
          config.json         the chain's configuration, byte for byte
          chain.jsonl         the chain's log
          steps/step-NN/      each step's run folder, as driver.run.Run writes it
          predictions.jsonl   one line, in the scorer's shape; rewritten after every step
          repo.bundle         the task repository after the last step taken, with a ref per
                              step end (refs/atrio-bench/step-NN-end); rewritten after every step
          summary.json        the stop, the repository's record, the steps, the token sum

    The end of a step, in order: the step's ``Run`` returns (its transcripts copied out); the
    container is stopped and started again, which ends every process in it and keeps its files;
    no process of the agent's user may be left, or the chain stops unscored; then the step's end
    commit and patch are taken, the bundle is made, and the step's Claude Code folder (its
    transcripts and session files) is removed. Before every step, no process of the agent's user
    may be left either.
    """

    def __init__(self, cfg: ChainConfig, seq: Sequence, runtime: ContainerRuntime,
                 key_source: KeySource, runs_dir: str | Path, clock: Clock | None = None,
                 acceptance: AcceptanceHook | None = None,
                 continuation: Continuation | None = None, poll_s: float = 1.0) -> None:
        if seq.continuous_id != cfg.continuous_id:
            raise ChainSWEError("the sequence is not the configured one")
        self.cfg, self.seq, self.runtime = cfg, seq, runtime
        self.key_source = key_source
        self.dir = Path(runs_dir) / cfg.chain_id
        self.clock = clock or Clock()
        self.acceptance, self.continuation, self.poll_s = acceptance, continuation, poll_s
        self.bundle: dict | None = None  # the last bundle's refs, once one is made

    def execute(self) -> dict:
        cfg, seq = self.cfg, self.seq
        if self.dir.exists():
            raise FileExistsError(f"the chain folder for {cfg.chain_id} exists already")
        key = self.key_source.get_key().strip()
        self._key = key
        self.redactor = Redactor([key])
        if self.redactor.found_in(cfg.raw):
            raise ValueError("the configuration file holds the API key; refused")
        self.dir.mkdir(parents=True)
        (self.dir / "config.json").write_bytes(cfg.raw)
        self.log = DriverLog(self.dir / "chain.jsonl", self.redactor, self.clock.now_iso)
        t0 = self.clock.monotonic()
        steps: list[dict] = []
        patches = [""] * len(seq.bugs)
        repo: dict = {}
        stop: dict = {"reason": "error"}
        container = None
        interrupted: BaseException | None = None
        self.log.event("chain_start", continuous_id=seq.continuous_id, split=cfg.split,
                       dataset_revision=cfg.dataset_revision, sequence_sha256=seq.sha256,
                       image=seq.docker_image, bugs=[b.instance_id for b in seq.bugs])
        try:
            try:
                # The container's own keep-alive process runs as root, so after a restart no
                # process of the agent's user is expected at all; every session and every step
                # of the driver's runs through exec with its user named.
                container = self.runtime.start(seq.docker_image, f"atrio-bench-{cfg.chain_id}",
                                               ROOT, {"atrio-bench.chain": cfg.chain_id})
                self.log.event("container_started", image=seq.docker_image)
                u = self.runtime.exec(container, ["id", "-u"], user=cfg.container_user)
                if u.code != 0 or not u.stdout.strip() or u.stdout.strip() == "0":
                    raise ChainSWEError(f"the container user {cfg.container_user!r} is root or "
                                        "unknown; refused")
                self.agent_uid = u.stdout.strip()
                repo_dir = cfg.repo_dir
                if repo_dir is None:
                    w = self.runtime.exec(container, ["pwd"], user=ROOT)
                    repo_dir = detect_repo_dir(seq, _ok(w, "reading the image's WORKDIR").strip())
                repo = prepare_repository(self.runtime, container, seq, repo_dir,
                                          cfg.container_user, self.log)
                self._container = container
                stop = self._steps(container, repo_dir, repo["task_head"], steps, patches)
            except Exception as e:
                stop = {"reason": "leak" if isinstance(e, LeakError) else "error",
                        "error": f"{type(e).__name__}: {e}"}
                for s in steps:
                    if "stop" not in s:
                        s["status"] = "error"
                self.log.event("error", during="chain", error=stop["error"])
            except BaseException as e:  # Ctrl-C or SystemExit: the step's Run has ended its session
                interrupted = e
                stop = {"reason": "interrupted", "error": type(e).__name__}
                for s in steps:
                    if "stop" not in s:
                        s["status"] = "interrupted"
                self.log.event("error", during="chain", error=f"interrupted: {type(e).__name__}")
        finally:
            if container is not None:
                try:
                    self.runtime.stop_and_remove(container)
                    self.log.event("container_removed")
                except Exception as e:
                    self.log.event("error", during="remove", error=f"{type(e).__name__}: {e}")
            self._write_predictions(patches)
        done = {s["step"] for s in steps}
        for b in seq.bugs:
            if b.index + 1 not in done:
                steps.append({"step": b.index + 1, "instance_id": b.instance_id,
                              "status": "not_run", "model_patch_bytes": 0})
        summary = {
            "chain_id": cfg.chain_id, "benchmark": "ChainSWE", "dataset": DATASET,
            "split": cfg.split, "dataset_revision": cfg.dataset_revision,
            "continuous_id": seq.continuous_id, "sequence_sha256": seq.sha256,
            "image": seq.docker_image, "arm": cfg.arm, "model": cfg.model, "mode": cfg.mode,
            "arm_kind": cfg.arm_kind, "end_ref": END_REFS[cfg.arm_kind],
            "stop": stop, "repository": repo, "steps": steps, "bundle": self.bundle,
            # Each step is its own run whose figures count from zero, so these sum over steps.
            "total_tokens": sum(s.get("total_tokens", 0) for s in steps),
            "spent_usd": round(sum(s.get("spent_usd", 0.0) for s in steps), 6),
            "wall_clock_s": round(self.clock.monotonic() - t0, 3),
            "predictions": "predictions.jsonl",
        }
        self.log.event("chain_stop", reason=stop["reason"], total_tokens=summary["total_tokens"])
        self._write(self.dir / "summary.json", json.dumps(summary, indent=2))
        leaks = [p.relative_to(self.dir).as_posix() for p in self.dir.rglob("*")
                 if p.is_file() and self.redactor.found_in(p.read_bytes())]
        if leaks:
            raise RuntimeError(f"the key is in the chain folder: {leaks}")
        if interrupted is not None:
            raise interrupted
        return summary

    def _steps(self, container: str, repo_dir: str, head: str, steps: list[dict],
               patches: list[str]) -> dict:
        cfg, seq = self.cfg, self.seq
        shared = SharedContainer(self.runtime, container, seq.docker_image)
        ends = [("task-start", head)]
        tokens = 0
        usd = 0.0
        for bug in seq.bugs:
            k = bug.index + 1
            tokens_left = None
            if cfg.token_safety_stop is not None:
                tokens_left = cfg.token_safety_stop - tokens
                if tokens_left <= 0:
                    return {"reason": "token_safety_stop", "limit": cfg.token_safety_stop,
                            "before_step": k}
            usd_left = math.floor(round((cfg.max_budget_usd - usd) * 10000, 6)) / 10000
            if usd_left <= 0:
                return {"reason": "max_budget_usd", "limit_usd": cfg.max_budget_usd,
                        "before_step": k}
            run_cfg = parse_config(step_config(cfg, seq, bug, repo_dir, tokens_left, usd_left))
            # Nothing of the agent's may run into this step.
            left = self._agent_processes({"before_step": k})
            if left:
                return left
            self.log.event("step_start", step=k, instance_id=bug.instance_id, start_head=head,
                           token_safety_stop=tokens_left, max_budget_usd=usd_left)
            record = {"step": k, "instance_id": bug.instance_id, "status": "run",
                      "run_dir": f"steps/{run_cfg.run_id}", "start_head": head}
            steps.append(record)
            run = Run(run_cfg, shared, _FixedKey(self._key), self.dir / "steps",
                      clock=self.clock, acceptance=self.acceptance,
                      continuation=self.continuation, poll_s=self.poll_s)
            summary = run.execute()  # an interruption propagates once the step is collected
            st = summary["stop"]
            record.update(stop=st, total_tokens=summary["tokens"]["total_tokens"],
                          spent_usd=summary["tokens"]["spent_usd"],
                          wall_clock_s=summary["wall_clock_s"],
                          transcripts=summary["collected"].get("transcripts"))
            tokens += record["total_tokens"]
            usd += record["spent_usd"]
            # Everything the step started ends here: a background shell, a server, a watcher or
            # an orphan of the session's kill would otherwise write into the repository after
            # the patch is taken, and into the next step. A step whose processes cannot be shown
            # gone is not scored: its patch is not taken and the chain stops.
            try:
                self.runtime.restart(container)
                self.log.event("container_restarted", step=k)
            except Exception as e:
                record["status"] = "unverified"
                stop = {"reason": "agent_processes_unverified", "step": k,
                        "error": f"restart: {type(e).__name__}: {e}"}
                self.log.event("error", during=f"step {k} restart", error=stop["error"])
                return stop
            left = self._agent_processes({"step": k})
            if left:
                record["status"] = "unverified"
                return left
            # The step's diff is taken whatever its stop, as the runner takes it after a timeout
            # (main.py L226-L235). If it cannot be taken, the chain ends: a step with an unknown
            # patch is not scored as an empty one by mistake.
            try:
                end, diff = take_patch(self.runtime, container, repo_dir, cfg.container_user,
                                       END_REFS[cfg.arm_kind], head)
            except ChainSWEError as e:
                record["status"] = "capture_failed"
                self.log.event("error", during=f"step {k} capture", error=str(e))
                return {"reason": "capture_failed", "step": k, "error": str(e)}
            if self.redactor.found_in(diff.encode("utf-8")):
                diff = self.redactor.redact(diff)
                record["patch_redacted"] = True
                self.log.event("secret_found", step=k, action="redacted in the model patch")
            patches[bug.index] = diff
            record.update(end_head=end, model_patch_bytes=len(diff.encode("utf-8")),
                          model_patch_sha256=hashlib.sha256(diff.encode("utf-8")).hexdigest())
            self.log.event("step_end", step=k, stop=st["reason"], end_head=end,
                           model_patch_bytes=record["model_patch_bytes"],
                           chain_tokens=tokens)
            self._write_predictions(patches)
            ends.append((f"{step_run_id(k)}-end", end))
            record["bundle"] = self._bundle(container, repo_dir, ends)
            # The step's transcripts and session files were copied out by its Run; no later
            # step may read them.
            try:
                _ok(self.runtime.exec(container, _sh(S_REMOVE, "session-files-remove",
                                                     run_cfg.config_dir), user=ROOT),
                    "removing the step's Claude Code folder")
                self.log.event("session_files_removed", step=k, path=run_cfg.config_dir)
            except ChainSWEError as e:
                self.log.event("error", during=f"step {k} session files", error=str(e))
                return {"reason": "cleanup_failed", "step": k, "error": str(e)}
            head = end
            if st["reason"] not in CONTINUE_STOPS:
                return {"reason": st["reason"], "step": k}
        return {"reason": "chain_end", "steps": len(seq.bugs)}

    def _agent_processes(self, when: dict) -> dict | None:
        """None if no process of the agent's user is running in the container; otherwise the
        chain's stop, logged. A check that failed, reported an error or printed anything but pids
        could not verify, and stops the chain as a remaining process does."""
        try:
            r = self.runtime.exec(self._container, _sh(S_AGENT_PROCS, "agent-processes",
                                                       self.agent_uid), user=ROOT, timeout=120)
            if r.code != 0 or (r.stderr or "").strip():
                raise ChainSWEError(f"the process check could not run ({r.code}): "
                                    f"{(r.stderr or r.stdout).strip()[-500:]}")
            pids = (r.stdout or "").split()
            if not all(x.isascii() and x.isdigit() for x in pids):
                raise ChainSWEError("the process check's output could not be read: "
                                    f"{(r.stdout or '').strip()[-500:]!r}")
        except Exception as e:
            stop = {"reason": "agent_processes_unverified", **when,
                    "error": f"{type(e).__name__}: {e}"}
            self.log.event("error", during="process check", **when, error=stop["error"])
            return stop
        if pids:
            stop = {"reason": "agent_processes_remain", **when, "pids": pids}
            self.log.event("error", during="process check", **when,
                           error=f"processes of the agent's user remain: {pids}")
            return stop
        self.log.event("agent_processes_checked", **when, remaining=0)
        return None

    def _bundle(self, container: str, repo_dir: str, ends: list[tuple[str, str]]) -> str:
        """The repository, with a ref for the task's first commit and for every step's end so
        far, into ``repo.bundle`` in the chain folder. A failure is logged and recorded; the
        step's patch, taken already, stands."""
        staging = self.dir / ".repo.bundle.part"
        try:
            out = _ok(self.runtime.exec(container, _sh(S_BUNDLE, "bundle", repo_dir,
                                                       CHAIN_BUNDLE_PATH,
                                                       *(f"{n}={c}" for n, c in ends)),
                                        user=self.cfg.container_user, timeout=1800),
                      "the chain's bundle")
            heads = set(out.split("\n"))
            missing = [n for n, c in ends if f"{c} {CHAIN_REFS}{n}" not in heads]
            if missing:
                raise ChainSWEError(f"the bundle lacks {missing}")
            self.runtime.copy_out(container, CHAIN_BUNDLE_PATH, str(staging))
            if self.redactor.found_in(staging.read_bytes()):
                self.log.event("secret_found", file="repo.bundle", action="dropped: binary file")
                raise ChainSWEError("the bundle holds the key; dropped")
            staging.replace(self.dir / "repo.bundle")
            self.bundle = {"file": "repo.bundle", "refs": {f"{CHAIN_REFS}{n}": c for n, c in ends}}
            self.log.event("bundle", refs=self.bundle["refs"])
            result = "repo.bundle"
        except Exception as e:
            self.log.event("error", during="bundle", error=f"{type(e).__name__}: {e}")
            result = "failed"
        finally:
            staging.unlink(missing_ok=True)
        r = self.runtime.exec(container, _sh(S_REMOVE, "bundle-remove", CHAIN_BUNDLE_PATH),
                              user=ROOT)
        if r.code != 0:
            self.log.event("error", during="bundle", error="the bundle stays in the container")
        return result

    def _write_predictions(self, patches: list[str]) -> None:
        rec = predictions_record(self.seq, patches, self.cfg.mode, self.cfg.model_name_or_path)
        # ensure_ascii: the scorer opens the file with the platform's default encoding
        # (evaluate.py L553-L555, ``open(path)``); escaped JSON reads the same under any of them.
        self._write(self.dir / "predictions.jsonl", json.dumps(rec) + "\n")

    def _write(self, path: Path, text: str) -> None:
        path.write_text(self.redactor.redact(text), encoding="utf-8", newline="\n")


# -- scoring --------------------------------------------------------------------------------------
def scorer_argv(python: str, harness_dir: str, predictions: str, output: str, audit_dir: str,
                continuous_id: str, test_timeout_s: int = SCORER_TEST_TIMEOUT_S,
                workers: int = 1) -> list[str]:
    """The command that runs ChainSWE's own scorer on one chain's predictions, after the chain's
    stop. Its flags are evaluate.py's (L730-L739): ``--predictions``, ``--output``,
    ``--audit-dir``, ``--mode`` (``sequential`` here: each bug's model patch applied on top of the
    earlier ones, L661-L665), ``--test-timeout`` (default 900), ``--workers``,
    ``--continuous-id``. It needs Docker, the ``docker`` Python package and the task image; it
    pulls the image if absent (L95-L99). Not run here.

    ``output`` must be a new file: the scorer reuses earlier rows of the same identity found in it
    and refuses rows of another (L683-L699, L701-L715)."""
    if Path(output).exists():
        raise ChainSWEError(f"{output} exists: give the scorer a new output file")
    if isinstance(test_timeout_s, bool) or int(test_timeout_s) < 1 or int(workers) < 1:
        raise ChainSWEError("test timeout and workers must be positive")
    return [python, str(Path(harness_dir) / SCORER), "--predictions", predictions,
            "--output", output, "--audit-dir", audit_dir, "--mode", "sequential",
            "--test-timeout", str(int(test_timeout_s)), "--workers", str(int(workers)),
            "--continuous-id", continuous_id]


def read_scores(output: str | Path, predictions: str | Path,
                test_timeout_s: int = SCORER_TEST_TIMEOUT_S) -> dict:
    """The scorer's rows for the chain in ``predictions``, one per step, checked and read.

    A row (evaluate.py L590-L646, ``_result_from_report``): ``instance_id``, ``bug_index``,
    ``resolved``; when not resolved, ``reason`` and ``failure_stage``; ``regression_of`` when the
    failure was an earlier bug's tests run again after this step (stage ``<i>-regression-<j>``);
    ``blocked_by`` with reason ``prior_step_failed`` for every step after the first failure;
    ``validation_step.regression_runs`` on a resolved row, the earlier bugs whose tests passed
    again after it. Every row carries ``evaluation`` (L559-L569), checked here: mode
    ``sequential``, the test timeout asked for, and ``prediction_sha256`` equal to the fingerprint
    of this very predictions line, so the scores are of these patches.

    What the scorer measures of regressions, and what it does not (evaluate.py L432-L520): after
    each step it runs again the tests of every earlier bug (F2P and P2P) unless that step's own
    run already covered them, and a failure there fails the step. But the scorer stops at the
    first failed step, so nothing after it is scored, regressions included; and a step's
    regression check runs only after its own tests pass, so a step that fails its own bug is not
    checked for regressions. Also, each step must first reproduce its bug ("bug_not_reproduced",
    L476-L477): an earlier step that happened to fix a later bug fails that later step.
    """
    pred_lines = [l for l in Path(predictions).read_text(encoding="utf-8").splitlines() if l]
    if len(pred_lines) != 1:
        raise ChainSWEError("the predictions file must hold one chain")
    pred = json.loads(pred_lines[0])
    cid, bugs = pred["continuous_id"], pred["bug_fixes"]
    fp = prediction_sha256(pred)
    rows = [json.loads(l) for l in Path(output).read_text(encoding="utf-8").splitlines()
            if l.strip()]
    rows = sorted((r for r in rows if r.get("continuous_id") == cid),
                  key=lambda r: r.get("bug_index", -1))
    if [r.get("bug_index") for r in rows] != list(range(len(bugs))):
        raise ChainSWEError(f"{cid}: the scorer's rows are not one per bug "
                            f"(bug_index {[r.get('bug_index') for r in rows]})")
    steps = []
    for r, b in zip(rows, bugs):
        if r.get("instance_id") != b["swebench_instance_id"]:
            raise ChainSWEError(f"{cid}: row {r['bug_index']} is for {r.get('instance_id')}")
        ev = r.get("evaluation") or {}
        if ev.get("mode") != "sequential":
            raise ChainSWEError(f"{cid}: scored in mode {ev.get('mode')!r}, not sequential")
        if ev.get("test_timeout") != test_timeout_s:
            raise ChainSWEError(f"{cid}: scored with test timeout {ev.get('test_timeout')!r}")
        if ev.get("prediction_sha256") != fp:
            raise ChainSWEError(f"{cid}: the rows score other predictions than these")
        if not isinstance(r.get("resolved"), bool):
            raise ChainSWEError(f"{cid}: row {r['bug_index']} has no resolved flag")
        vstep = r.get("validation_step") or {}
        steps.append({
            "step": r["bug_index"] + 1, "instance_id": r["instance_id"],
            "resolved": r["resolved"], "reason": r.get("reason"),
            "failure_stage": r.get("failure_stage"), "regression_of": r.get("regression_of"),
            "blocked_by": r.get("blocked_by"),
            "regressions_checked": [x.get("bug", -1) + 1
                                    for x in vstep.get("regression_runs", [])],
            "f2p_broken": r.get("f2p_broken", []), "p2p_broken": r.get("p2p_broken", []),
            "other_failures": r.get("other_failures", []),
        })
    first = next((s for s in steps if not s["resolved"]), None)
    ev0 = rows[0]["evaluation"]
    return {
        "scorer": f"{HARNESS}@{HARNESS_COMMIT}:{SCORER}",
        "evaluator_version": ev0.get("evaluator_version"),
        "evaluator_sha256": ev0.get("evaluator_sha256"),
        "validator_version": ev0.get("validator_version"),
        "validator_sha256": ev0.get("validator_sha256"),
        "prediction_sha256": fp, "mode": "sequential", "test_timeout_s": test_timeout_s,
        "steps": steps,
        "resolved": sum(s["resolved"] for s in steps), "of": len(steps),
        "chain_resolved": all(s["resolved"] for s in steps),
        "first_failure": first["step"] if first else None,
        "regressions": [s["step"] for s in steps if s["regression_of"]],
    }


def attach_scores(chain_dir: str | Path, scores: dict) -> dict:
    """Writes ``score.json`` into the chain folder and the score into ``summary.json``."""
    d = Path(chain_dir)
    (d / "score.json").write_text(json.dumps(scores, indent=2), encoding="utf-8", newline="\n")
    summary = json.loads((d / "summary.json").read_text(encoding="utf-8"))
    summary["score"] = {k: scores[k] for k in ("resolved", "of", "chain_resolved",
                                                "first_failure", "regressions")}
    summary["score"]["file"] = "score.json"
    (d / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8",
                                    newline="\n")
    return summary
