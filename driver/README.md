# driver: one run, outside ATRIO

The driver runs one task on one arm on one model tier, and keeps what the run leaves. It follows the design in ATRIO
consult `atrio-20261217-2`, part 3 ("The design: a driver outside ATRIO") and part 4 (Cost; Kept for reproduction).
This is the core for **launch shape 1**: Claude Code runs inside the task's own container. ChainSWE's adapter and
scoring (lane D2) are in "ChainSWE" below; the scripted CEO and the ATRIO arm's acceptance check come in later lanes
and plug into the interfaces named below.

**Status: unit-tested against a fake container runtime only.** Nothing here has run against a real container or a
real `claude -p` session yet: nothing may run inside the benchmark's distribution until its isolation check passes.
What waits is listed in `board/lanes/d1-driver-core.md`.

Standard library only, Python 3.12 or later. Tests: `python3 -m unittest discover -s driver/tests -t .` from the
repository root.

## A run

```
python3 -m driver run --config RUN.json --runs-dir runs --key-env NAME_OF_KEY_VARIABLE
```

`RUN.json` (all paths are inside the container):

| Key | What it is |
|---|---|
| `run_id` | letters, digits, `.`, `_`, `-`; names the run folder and the container |
| `task_id`, `image`, `arm`, `model` | the task, its container image, the arm, the model given to `--model` |
| `prompt` | the first prompt |
| `repo_dir` | the task repository in the container; the sessions run there and the bundle is made from it |
| `permission_mode` | written into the run's settings as `permissions.defaultMode` |
| `wall_clock_limit_s` | the wall-clock limit of the whole run |
| `token_safety_stop` | tokens; `null` only with `"smoke_run": true`, and required on every later run |
| `max_budget_usd` | the run's dollar backstop; each launch gets what is left of it as `--max-budget-usd` (below) |
| `container_user` | the user the agent runs as; required, and never root (`root`, `0`, or a name whose `id -u` is 0) |
| `config_dir`, `cli_bin`, `interrupt_grace_s` | optional |

The file is copied into the run folder byte for byte. A run whose configuration holds the key is refused.

`container_user` is required and may not be root for two reasons. Claude Code refuses `bypassPermissions` as root
(permission-modes: it "cannot be used with root/sudo privileges"). And the run's settings are kept from the agent
only by being root-owned (below), which holds only while the agent is not root.

**The budget.** `--max-budget-usd` caps one launch, not a run: on `--resume`, "totals restored from earlier runs
don't count toward it" (cli-reference). So the driver passes each launch the run's `max_budget_usd` less the spend so
far (per session id the latest `total_cost_usd`, summed), and launches nothing once none is left. That spend figure
is cumulative only from Claude Code v2.1.277, and a launch that ends with no result adds nothing to it, so the
carried budget can be too large in those cases. The token safety stop, which the driver applies itself, stays the
run's firm stop.

What the run does:

1. Starts a fresh container from `image` (`ContainerRuntime.start`), and refuses to go on if `container_user` is
   uid 0 inside it.
2. Makes `config_dir` (`CLAUDE_CONFIG_DIR`, a folder per run) as the agent's user. Writes the run's settings as root
   to `/etc/atrio-bench/settings.json` (mode 644, in a root-owned folder): the permission mode and a
   `Read(//proc/**)` deny rule. Claude Code reloads settings files when they change, "including edits to
   `permissions`" (settings), so a settings file in the agent-writable `config_dir` could be rewritten mid-run.
   Records `claude --version`.
3. Runs `claude -p --output-format stream-json --verbose --model M --max-budget-usd B --settings S -- <prompt>` in
   `repo_dir` (`--` so that a prompt beginning with `-` is not read as a flag), through a small shell wrapper that
   records the process id. Every stream line is kept; every `result` message is kept.
4. Stops at the first of: the session's own end with a clean result (with no next turn: the plain arm); the
   wall-clock limit; the token safety stop; the acceptance hook (`AcceptanceHook`, the ATRIO arm, lane D3); the
   budget (a result with subtype `error_max_budget_usd`, or none of it left for another launch: `max_budget_usd`);
   any other error result (an `error_*` subtype, or `is_error` true: `error_result`); a session that ends with no
   result (`no_result`). An error result is never handed to the `Continuation` as a question. At a stop by the
   driver it sends SIGINT, which the headless page says ends the turn (SIGTERM leaves it unfinished with no result),
   waits the grace, then SIGTERM, then SIGKILL inside the container, then kills its local side.
5. Between sessions, a `Continuation` may return the next turn: `--resume <session id>` with a new prompt, and the
   scripted CEO's per-question fields, which are logged as an `answer` event.
6. Collects, then removes the container. If the driver itself is interrupted (Ctrl-C, `SystemExit`), it kills the
   running session inside the container, records the stop as `interrupted`, collects, removes the container (in a
   `finally`, so a second interruption still removes it), and raises the interruption again. Killing only the local
   `docker exec` client would leave `claude -p` running in the container with the key.

The run folder:

```
runs/<run_id>/config.json              the configuration, unchanged
runs/<run_id>/driver.jsonl             the driver's log: every launch, answer, signal and stop, timestamped (UTC)
runs/<run_id>/sessions/NN/stream.jsonl the session's stream-json output
runs/<run_id>/sessions/NN/results.json every result message of the session
runs/<run_id>/sessions/NN/stderr.txt
runs/<run_id>/transcripts/...          CLAUDE_CONFIG_DIR/projects, copied out
runs/<run_id>/repo.bundle              the final repository, git bundle --all
runs/<run_id>/summary.json             the stop, the token sum, the wall clock, the sessions
```

## The token sum

Tokens per run are summed over every session from `modelUsage` in each session's result, never from `usage`: the
per-model figure counts sub-agents and internal calls such as compaction, the plain one covers the main loop only
(agent-sdk `SDKResultMessage`; agent-sdk cost-tracking). A call's tokens are input + output + cache reads + cache
writes (consult part 4: "cache reads included"). A resumed session's result already carries its earlier spend
("summing results double counts", cost-tracking), so the driver keeps, per session id, the latest (largest) figure
and sums over session ids. A session that ends with no result keeps a lower bound from its assistant messages,
marked as such in the summary.

Which figure is cumulative: `tokens.total_tokens` in `summary.json` is the run's sum. Each `sessions[]` record (one
per launch) holds `session_tokens_cumulative`, the session's running total after that launch over all its launches,
which must not be summed over launches, and `launch_tokens`, that launch's own increase, which sums to
`total_tokens`. This rests on a resumed result carrying the session's earlier totals, which holds only from Claude
Code v2.1.277 ("Before v2.1.277, a session that you resumed ... started its totals at zero", cost-tracking), and only
after launches that exited normally. The run warns when the CLI is older than that, and when a resumed launch's figure
is not above the one before it.

The token safety stop must fire inside a long turn, before any result arrives. For that only, the driver adds a live
lower bound from the assistant messages seen since the last result (each message id once). It is never the reported
figure: per-step `output_tokens` on assistant messages "is a placeholder" (cost-tracking), and internal calls print no
assistant message, so it undercounts.

## The credential

The goal: the key reaches Claude Code inside the container, is not readable by the agent's own tools, and is in no
record.

**What the driver does:**
- The key comes from a `KeySource` at run time. The one built here, `EnvKeySource`, reads a variable of the driver's
  own environment named by the operator. No key and no path to a key file is in the configuration, the code, the
  tests or the command line. Whitespace around the key is stripped before use and before redaction, so the bare key
  is what the redactor looks for.
- The key enters the container only on the `exec` that starts each session, as `ANTHROPIC_API_KEY`, which print mode
  always uses when present (docs, env-vars). The Docker command line carries `-e ANTHROPIC_API_KEY` with no value;
  the value is only in the environment of the local `docker` process, from which `docker exec` takes it. It is never
  written to a file in the container.
- `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1` is set for each session. The docs say it strips credentials, by name or by
  value, from the environments of the subprocesses Claude Code starts (Bash, hooks, stdio MCP servers), and on Linux
  runs Bash in its own PID namespace so it cannot read other processes' environments through `/proc` (env-vars,
  "What the subprocess environment scrub removes"). **The PID namespace is the expected weak point.** Docker's
  default seccomp profile denies `unshare` ("Deny cloning new namespaces ... with the exception of `unshare --user`")
  and `clone` with namespace flags, and the env-vars page does not say whether Claude Code fails open or closed when
  it cannot make the namespace. Integration step 6 checks it outright; if Bash can read the session's
  `/proc/<pid>/environ`, the gateway shape below becomes the plan.
- The run's settings deny `Read(//proc/**)`. The rule is meant to keep Claude Code's own Read tool from reading
  `/proc/<pid>/environ`; nothing has checked that it does. Deny rules are documented to hold in every mode: "Deny
  rules block in every mode, including `bypassPermissions`" (permission-modes). The docs call Read deny rules a
  "best-effort attempt" for Grep and Glob (permissions). The settings file is root-owned and outside
  `CLAUDE_CONFIG_DIR`, so the agent, never root, cannot rewrite the rule.
- Everything the driver writes passes through a redactor that replaces the key with `[REDACTED]`. Text files copied
  out of the container that hold the key are redacted; a binary file that holds it (a bundle) is dropped and logged
  by name. A last check reads every file of the run folder and fails the run if the key is in any of them. The
  tests run with a fake key and check that no record holds it.

**What is NOT proven:**
- None of it has run: not the `-e NAME` hand-over, not the scrub, not the deny rule, on the pinned Claude Code
  version inside a real container.
- Whether a `Read(//proc/**)` deny rule holds on a run in `bypassPermissions` mode (documented, not observed), and for
  every tool that reads files; whether `--settings` sets `bypassPermissions` and outranks a user settings file the
  agent writes into `CLAUDE_CONFIG_DIR`.
- Whether any other path inside the container exposes the key to the agent: Claude Code's own process memory, a
  debug or log file it writes, an error message that quotes a header. The agent runs as the same user as Claude Code
  in this launch shape, so a gap in the harness is a gap here.
- `apiKeyHelper` (settings-reference) was read and not chosen: its command runs inside the container, so anything
  it can reach, the agent's tools can reach too.
- **The stronger shape, not built:** keep the key out of the container altogether, with a gateway outside it that
  adds the key, and `ANTHROPIC_BASE_URL` pointing the container at it (env-vars). The `KeySource` interface stays the
  same; the hand-over would change. It is the option to weigh if the checks above fail.

## Modules

| Module | What it does |
|---|---|
| `config.py` | reads and checks the run's JSON configuration; keeps its bytes |
| `runtime.py` | `ContainerRuntime` and `ExecHandle` interfaces; `DockerCliRuntime` |
| `run.py` | the run: launch, stops, turns, collection; `AcceptanceHook` and `Continuation` interfaces |
| `tokens.py` | the token sum from `modelUsage`; the live lower bound for the safety stop |
| `credential.py` | `KeySource`, `EnvKeySource`, the redactor |
| `log.py` | the driver's JSONL log |
| `benchmarks/chainswe.py` | ChainSWE: rows, the leak-free repository, the chain, predictions, the scorer's command and rows |
| `tests/` | unit tests; `fakes.py` holds the fake runtime and clock; `fixtures/` are hand-written, not captured |

## ChainSWE

`benchmarks/chainswe.py` runs one ChainSWE sequence (3 to 5 bugs of one repository, in order) on one arm, in
ChainSWE's `sequential` mode, and hands the result to ChainSWE's own scorer. Sources, read on 2026-12-17 and cited
by line in the code: the dataset `C-lister/ChainSWE` (card revision `dcaa484`, row format from the datasets-server
`/rows` API), and the harness `C-lister/SWE-Edit` at `cdf4907`: the runner `evaluation/chainswe/main.py`, its
`utils.py` and the scorer `evaluate.py`. **Unit-tested only:** no real row has gone through a real container, and
the scorer has not been run. What waits is in `board/lanes/d2-chainswe.md`.

```
python3 -m driver chainswe run --config CHAIN.json --runs-dir runs --key-env NAME_OF_KEY_VARIABLE
python3 -m driver chainswe score-command --chain-dir runs/<chain_id> --harness-dir SWE-EDIT --python PY \
    --output NEW_RESULTS.jsonl --audit-dir AUDIT
python3 -m driver chainswe read-scores --chain-dir runs/<chain_id> --output NEW_RESULTS.jsonl
```

`CHAIN.json`: `chain_id`; `dataset_file` (rows of one split: a JSONL export, one row per line, or a saved `/rows`
answer, whose truncated rows are refused); `split` (`len_3`, `len_4`, `len_5` or `unique`: which is canonical is
open, so it is a value, recorded); `dataset_revision` (default `dcaa484`); `continuous_id`; `arm`, `arm_kind`
(`atrio` or `single`: which commit a step ends at, below), `model`, `permission_mode`, `container_user`;
`step_wall_clock_limit_s` (the runner's is 1800 per bug); `token_safety_stop` and `max_budget_usd`, **for the whole
chain**; optional `repo_dir`, `model_name_or_path`, `cli_bin`, `interrupt_grace_s`, `smoke_run`.

**Tasks.** The row's fields (`continuous_id`, `repo`, `base_commit`, `docker_image`, `source`, `bug_fixes` with
`swebench_instance_id`, `problem_statement`, `patch`, `test_patch`, `test_cmds`, `FAIL_TO_PASS`, `PASS_TO_PASS`,
`order`) are checked. Bugs run in list order, the order the runner and the scorer use; a row whose `order` or
`swebench_instance_ids` disagrees with it is refused.

**The task repository, leak-free** (consult `atrio-20261217-2`, part 1, "Leaks"). Before any session, in the one
container the chain uses:
1. As root, the agent's user is made the repository's owner.
2. As the agent's user: `git reset --hard <base_commit>` and `git clean -fd`, as the scorer starts; the old `.git`
   is deleted, with every commit, tag, branch, remote, reflog and stash; a new repository holds exactly the files
   the base commit tracks, in one commit on `main`. The new tree id must equal the base commit's tree id, or the run
   stops: the agent's files are the base's, and the scorer's patches apply to them.
3. As root, no other git repository on the container's root filesystem may hold the base commit (a second clone, a
   cache); one that does stops the run.
4. As root, every bug's hidden tests (`test_patch`) and fix (`patch`) are copied into a root-only folder and checked
   with `git apply --check -R`: one whose result is already in the tree stops the run. The folder is removed in a
   `finally`, before any session starts. The check is weak for bugs after the first, whose patches are made against
   a later tree.

A scan or a git command that fails stops the run as an error; it is never read as a clean result.

**The chain.** One container for the whole chain, its own keep-alive process running as root; each step is one
`Run` (unchanged), lent the container through `SharedContainer`, whose `stop_and_remove` does nothing; the chain
removes the container at its end, in a `finally`. **The end of each step:** once its `Run` has returned (its
transcripts copied out), the container is stopped and started again through the runtime's `restart`, which ends
every process in it (a background shell, a server, an orphan of the session's kill) and keeps its files; then no
process of the agent's uid may be left (`/proc/<pid>/status`, as root), or the chain stops with
`agent_processes_remain` (or `agent_processes_unverified` when the restart or the check fails), the step marked
`unverified` and its patch not taken. Only then are the step's end commit and patch taken, the bundle made, and the
step's Claude Code folder (its transcripts and session files) removed, so no later step can read them. The same check
runs before every step.
Step k starts in the workspace step k-1 left. Its prompt is the bug's `problem_statement`, verbatim, the same for
every arm. Each step's run counts its tokens and spend from zero; the chain gives each step what is left of the
chain's token safety stop and dollar backstop, and its own wall-clock limit. After a step stopped by `session_end`,
`task_accepted` or `wall_clock` the chain goes on (the runner goes on after a timeout); after any other stop it
ends, and the bugs not run get an empty patch. An interruption ends the step's session, removes the container,
writes the record and the predictions, and is raised again.

**Predictions.** After each step, the bug's `model_patch` is `git diff <start> <end>`, where `<start>` is the commit
the step started at (the task's single commit for step 1, the previous step's end commit after that) and `<end>`
the commit it ended at. Following consult part 4, "Outcome", the end commit is, for the ATRIO arm
(`arm_kind: "atrio"`), the tip of `main`: only merged work counts; for a single arm (`"single"`), the commit it
left checked out (`HEAD`): only what it committed counts. Nothing is added or committed by the driver, so uncommitted
or untracked work counts for no arm. `pyproject.toml`, `tox.ini`, `setup.py` and `uv.lock` at the top level are left
out, as the runner leaves them out. The diff's form is fixed on the command line, whatever the repository's config
says: three lines of context, no renames, blank context lines kept, `a/` and `b/` prefixes, no external diff,
textconv or colour, and binary changes kept (`--binary`), so the scorer's plain `git apply` can apply it. A patch
that holds the key is redacted. `predictions.jsonl` holds one line in the runner's shape (`main.py`,
`merge_agent_into_sequence`), rewritten after every step. `repo.bundle`, also rewritten after every step, holds the
repository with a ref for the task's first commit (`refs/atrio-bench/task-start`) and for each step's end
(`refs/atrio-bench/step-NN-end`), the last step's included.

**Scoring.** `score-command` prints the command that runs `evaluate.py --mode sequential --test-timeout 900` on the
chain, for a new output file; it needs Docker, the `docker` Python package and the image, so it runs on the
benchmark's machine after the chain's stop. `read-scores` reads the scorer's rows, one per step, checks that they
score these very predictions (the scorer's `prediction_sha256`), the mode and the timeout, and writes `score.json`
and a `score` entry in `summary.json`. **Regressions:** after each step the scorer runs again the tests of every
earlier bug (their `FAIL_TO_PASS` and `PASS_TO_PASS`), and a failure there fails the step, named in `regression_of`.
It stops at the first failed step: later steps are `prior_step_failed` and are not scored, regressions included;
and a step that fails its own bug is not checked for regressions.

Documentation pages cited are under `code.claude.com/docs/en/`, read on 2026-12-17.
