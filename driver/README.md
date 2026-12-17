# driver: one run, outside ATRIO

The driver runs one task on one arm on one model tier, and keeps what the run leaves. It follows the design in ATRIO
consult `atrio-20261217-2`, part 3 ("The design: a driver outside ATRIO") and part 4 (Cost; Kept for reproduction).
This is the core for **launch shape 1**: Claude Code runs inside the task's own container. Scoring is lane D2's; the
scripted CEO and the ATRIO arm's acceptance check come in later lanes and plug into the interfaces named below.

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
| `max_budget_usd` | the `--max-budget-usd` backstop, the harness's own spend cap |
| `container_user`, `config_dir`, `cli_bin`, `interrupt_grace_s` | optional |

The file is copied into the run folder byte for byte. A run whose configuration holds the key is refused.

What the run does:

1. Starts a fresh container from `image` (`ContainerRuntime.start`).
2. Writes the run's own user settings into `config_dir` (`CLAUDE_CONFIG_DIR`, a folder per run): the permission mode
   and a `Read(//proc/**)` deny rule. Records `claude --version`.
3. Runs `claude -p --output-format stream-json --verbose --model M --max-budget-usd B <prompt>` in `repo_dir`, through a
   small shell wrapper that records the process id. Every stream line is kept; every `result` message is kept.
4. Stops at the first of: the session's own end (with no next turn: the plain arm); the wall-clock limit; the token
   safety stop; the acceptance hook (`AcceptanceHook`, the ATRIO arm, lane D3). At a stop by the driver it sends
   SIGINT, which the headless page says ends the turn (SIGTERM leaves it unfinished with no result), waits the grace,
   then SIGTERM, then kills its local side.
5. Between sessions, a `Continuation` may return the next turn: `--resume <session id>` with a new prompt, and the
   scripted CEO's per-question fields, which are logged as an `answer` event.
6. Collects, then removes the container.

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

The token safety stop must fire inside a long turn, before any result arrives. For that only, the driver adds a live
lower bound from the assistant messages seen since the last result (each message id once). It misses sub-agents, so
it is never the reported figure.

## The credential

The goal: the key reaches Claude Code inside the container, is not readable by the agent's own tools, and is in no
record.

**What the driver does:**
- The key comes from a `KeySource` at run time. The one built here, `EnvKeySource`, reads a variable of the driver's
  own environment named by the operator. No key and no path to a key file is in the configuration, the code, the
  tests or the command line.
- The key enters the container only on the `exec` that starts each session, as `ANTHROPIC_API_KEY`, which print mode
  always uses when present (docs, env-vars). The Docker command line carries `-e ANTHROPIC_API_KEY` with no value;
  the value is only in the environment of the local `docker` process, from which `docker exec` takes it. It is never
  written to a file in the container.
- `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB=1` is set for each session. The docs say it strips credentials, by name or by
  value, from the environments of the subprocesses Claude Code starts (Bash, hooks, stdio MCP servers), and on Linux
  runs Bash in its own PID namespace so it cannot read other processes' environments through `/proc` (env-vars,
  "What the subprocess environment scrub removes").
- The run's settings deny `Read(//proc/**)`, so Claude Code's own Read tool cannot read `/proc/<pid>/environ`. The
  docs call Read deny rules a "best-effort attempt" for Grep and Glob (permissions).
- Everything the driver writes passes through a redactor that replaces the key with `[REDACTED]`. Text files copied
  out of the container that hold the key are redacted; a binary file that holds it (a bundle) is dropped and logged
  by name. A last check reads every file of the run folder and fails the run if the key is in any of them. The
  tests run with a fake key and check that no record holds it.

**What is NOT proven:**
- None of it has run: not the `-e NAME` hand-over, not the scrub, not the deny rule, on the pinned Claude Code
  version inside a real container.
- Whether a `Read(//proc/**)` deny rule holds in `bypassPermissions` mode, and for every tool that reads files.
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
| `tests/` | unit tests; `fakes.py` holds the fake runtime and clock; `fixtures/` are hand-written, not captured |

Documentation pages cited are under `code.claude.com/docs/en/`, read on 2026-12-17.
