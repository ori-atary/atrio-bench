# Lane D1: the driver's core (launch shape 1)

Brief atrio-20261217-9, phase D, lane D1. Branch `issue/d1-driver-core`. Worker's record, written 2026-12-17.

## What was built

The package `driver/` (standard library only, Python 3.12 or later), its tests under `driver/tests/`, and
`driver/README.md`. Launch shape 1: Claude Code runs inside the task's own container.

- `config.py`: a run's JSON configuration (run id, task id, image, arm, model, prompt, repository path, permission
  mode, wall-clock limit, token safety stop, `--max-budget-usd` backstop), checked, and its bytes kept so the run's
  record holds the file unchanged. The token safety stop may be `null` only on the smoke run. The agent's container
  user is required and never root.
- `runtime.py`: the `ContainerRuntime` interface (start, exec, exec as a stream, copy in, copy out, stop and remove)
  and `DockerCliRuntime`, built on the Docker CLI.
- `run.py`: the run. A fresh container; the run's own `CLAUDE_CONFIG_DIR`; a root-owned settings file passed with
  `--settings` (the permission mode, the `/proc` deny rule); `claude -p` with stream-json output, the model and what
  is left of the run's dollar backstop; the stops (session end, wall clock, token safety stop, the `AcceptanceHook`
  interface for lane D3, the budget, an error result, no result, the driver's own interruption); a `Continuation`
  interface for resumed turns and logged answers; the collection (config, stream and results per session,
  transcripts, the git bundle, the summary); the container removed in a `finally`.

Review round 1 (`board/reviews/d1-driver-core.md`, PASS-WITH-MINORS at `66d9fb5`): all twelve minors folded. Fixed
in code with tests: 1 (budget carried across resumes), 2 (error results stop the run), 3 (version floor and
"not above" warnings), 6 (no root agent), 7 (key stripped), 8 (`--`), 9 (interruption and SIGKILL in the
container), 10 (cumulative and per-launch figures named), 11 (`.gitignore`), 12 (docstring). Changed to the
documented safe choice and listed below as not proven: 4 (root-owned `--settings` file), 5 (the PID namespace, the
expected weak point; integration step 6 checks it outright).
- `tokens.py`: the token sum from `modelUsage`, per session id the latest figure, summed over sessions; a live lower
  bound from assistant messages, used only to let the safety stop fire inside a turn.
- `credential.py`: the `KeySource` interface, `EnvKeySource`, and the redactor.
- `log.py`: the driver's JSONL log, one timestamped event per line.

The credential design and what it does not prove are in `driver/README.md`, "The credential".

## What each test proves (48 tests, all pass)

Run as `python -m unittest discover -s driver/tests -t .` with the desk's interpreter, on Windows, with no network,
no Docker and no Claude Code session. The fixtures in `driver/tests/fixtures/` are **hand-written** from the
documented shapes (headless stream-json; agent-sdk `SDKResultMessage` and `ModelUsage`), **not captured**: they prove
the code against the documents, not against the harness.

- `test_config.py` (7): a valid file loads and keeps its bytes; a missing value, a wrong value or a file that is not
  JSON is refused; the safety stop must be present, and may be `null` only on the smoke run; the agent's user must be
  given and may not be root (`root`, `0`, with or without a group).
- `test_tokens.py` (10): the per-model figure adds input, output, cache reads and cache writes; a sub-agent's tokens
  are counted from `modelUsage` while `usage` is ignored; `thinkingTokens` is not added on top; two sessions are
  summed; a resumed session's cumulative result is not double-counted; a lower later figure (a zeroed crash result)
  is kept out and warned; a session with no result keeps a lower bound marked as one; a result with no session id is
  not counted; the live estimate counts each message id once; the spend is the latest `total_cost_usd` per session,
  summed.
- `test_docker_runtime.py` (2): the Docker command lines for start, exec, copy and remove; the key is passed as
  `-e NAME` with its value only in the client's environment, never on a command line; the stream handle reads lines
  to the end.
- `test_log.py` (2): one JSON line per event with its timestamp, and the key redacted; a secret too short to redact
  safely is refused.
- `test_run.py` (27), against the fake runtime and a fake clock:
  - the plain arm stops at the session's end, and the run folder holds every record (config byte for byte, stream,
    results, transcript, bundle, summary), in the logged order;
  - the launch line: print mode, stream-json with `--verbose`, the model, the backstop, `--settings`, no
    `--permission-mode`, `--` before the prompt (a prompt that begins with `-` stays the prompt); the mode and the
    deny rule are in a settings file written as root outside `CLAUDE_CONFIG_DIR`; `CLAUDE_CONFIG_DIR` differs between
    runs; the scrub is set; a container user that is uid 0 is refused before any launch;
  - the wall-clock stop sends SIGINT and keeps a result printed after it; SIGTERM follows when SIGINT is ignored,
    and the session then keeps a marked lower bound; when both are ignored, SIGKILL goes to the session inside the
    container before the local kill;
  - the token safety stop fires inside a turn on the live estimate, and on a result;
  - the acceptance hook ends the run;
  - an answer resumes the same session with `--resume`, is logged, and the token sum takes the latest figure;
  - an error result is a stop of its own and never reaches the `Continuation`: `error_max_budget_usd` stops as
    `max_budget_usd`; `error_max_turns`, `error_during_execution` and `success` with `is_error` stop as
    `error_result`; a session with no result stops as `no_result`; the session record keeps `subtype` and `is_error`;
  - over three launches of two sessions (a resume of the first, then a fresh second; hand-written fixtures
    `stream_plain.jsonl`, `result_resumed.json`, `stream_session_b.jsonl`), the sum is 23933 = 18975 + 4958, worked
    out by hand; each launch record holds `session_tokens_cumulative` (16870, 18975, 4958) and `launch_tokens`
    (16870, 2105, 4958), which sum to the total; the budget is carried across resumes (20, 19.95, 19.92) and no launch
    is made once it is spent; a resumed figure not above the last, and a CLI older than v2.1.277, are warned;
  - an operator's interruption (`KeyboardInterrupt`) during a session kills the session inside the container with
    SIGKILL and the local client, records the stop as `interrupted`, collects, removes the container and raises the
    interruption again; a `SystemExit` between sessions still removes the container;
  - an error still collects and removes the container;
  - the key (a fake one) is in no file of the run folder even when the session prints it, a transcript holds it
    (redacted) and the bundle holds it (dropped); a key with whitespace around it is stripped before it is handed
    over and before redaction, so the bare key is redacted; `EnvKeySource` strips it; a configuration holding the key
    is refused; an existing run folder is not overwritten.

## What is NOT yet proven

Nothing may run inside the benchmark's distribution until its isolation check passes. So none of this has met a real
container, a real `claude -p` run or the real JSON:

- **The JSON shape.** That the CLI's stream-json carries `session_id` on every event, `message.id` and
  `message.usage` on assistant events, and a `result` event with `modelUsage` keyed by model, with the four counted
  fields named as the SDK's types name them.
- **The token rule.** That `thinkingTokens` and the 5m/1h cache-write fields are breakdowns, not additions; that a
  resumed run's `modelUsage` (not only its cost) carries the earlier spend; that a run stopped by SIGINT still saves
  its totals for a later resume (the docs say they are saved "when the process exits normally"). **The version
  floor:** the cumulative rule holds only from Claude Code v2.1.277 (cost-tracking: "Before v2.1.277, a session that
  you resumed through the SDK or `claude -p` started its totals at zero"); the pinned version must be at least that.
  The driver warns when it is not, and when a resumed figure is not above the last.
- **The budget across resumes.** `--max-budget-usd` caps one launch; the driver passes each launch the run's budget
  less the spend so far, read from `total_cost_usd`. That this figure is cumulative on a resume, as the token figure
  is, and that a launch hitting its cap ends with subtype `error_max_budget_usd`.
- **Error results.** That the CLI's error subtypes and `is_error` are as the SDK's types name them, so the
  `error_result` and `max_budget_usd` stops fire.
- **The stop.** That SIGINT to the session's process ends the turn and prints a result in print mode; that the shell
  wrapper's process id is Claude Code's own after `exec`; how long the grace must be.
- **`--verbose`** is passed because the headless page pairs it with stream-json; whether stream-json needs it is not
  checked.
- **Settings.** That a root-owned file passed with `--settings` may set `bypassPermissions` (permission-modes lists
  `--settings` among its sources), outranks a user settings file the agent writes into `CLAUDE_CONFIG_DIR`, and
  cannot be rewritten by the agent; that the deny rule holds in that mode (documented: "Deny rules block in every
  mode, including `bypassPermissions`"); that `docker exec -u 0` can write `/etc/atrio-bench/` in the task image.
- **`--` before the prompt.** That the CLI honours `--` as the end of options and takes the next word as the prompt.
- **Root.** That `container_user` exists in each task image and is not uid 0 there (the driver checks `id -u` at
  run time); that Claude Code runs as that user with `CLAUDE_CONFIG_DIR` and no other home setup.
- **The transcript path**, `CLAUDE_CONFIG_DIR/projects/<folder>/<session id>.jsonl`: the collection copies the whole
  `projects` folder and looks for the file by name, so a different layout loses only the per-session pointer.
- **The credential**, as `driver/README.md` lists: the `-e NAME` hand-over, the scrub's PID namespace, the Read deny
  on `/proc`, and any other path to the key inside the container. **The PID namespace is the expected weak point:**
  Docker's default seccomp profile denies `unshare` and `clone` with namespace flags (except `unshare --user`), and
  the docs do not say whether Claude Code fails open or closed when it cannot make the namespace.
- **The interruption.** That `kill -KILL` through the pid file ends `claude -p` inside the container, and that
  `docker rm -f` on the way out ends whatever is left.
- **Docker.** Rootless Docker as `bench`; `docker cp` of a folder into an existing local path; the image having `sh`, `id`,
  `sleep`, `git` and the pinned Claude Code on its path.
- **Long runs.** The reader thread and the clock over hours; a run that outlives the wall-clock limit while the
  driver waits on a helper `exec`.

## Integration test plan (after the isolation check passes)

Each step on the distribution, as `bench`, with a task-free test image (a base image, `git`, the pinned Claude Code,
a ten-line repository), the cheapest model tier, and a `--max-budget-usd` of a few cents. Each result becomes a row
in the lane file, and, where it is a harness fact, a proposed row for ATRIO's `docs/harness-facts.md`.

1. **Runtime alone:** `DockerCliRuntime` start, exec, exec_stream, copy in and out, remove, on the test image with no
   Claude Code session. Checks the command lines and the folder copy.
2. **One short plain run** ("add a line to README and commit"): keep the stream and the result; check the real JSON
   against the fixtures, field by field; replace the hand-written fixtures' doubts with captured ones (scrubbed),
   marked as captured. With the same run: check that `--` before the prompt is honoured (a second run whose prompt
   begins with `-`, which must reach the agent as text, not fail as an unknown option); check that
   `/etc/atrio-bench/settings.json` is root-owned, that the session reports the configured permission mode, and that
   the agent, asked to rewrite the file and to write a `CLAUDE_CONFIG_DIR/settings.json` that changes the mode and
   drops the deny rule, fails at the first and changes nothing by the second; check that a `container_user` of uid 0
   is refused before any launch.
3. **The token sum against the transcript:** sum the transcript's per-message usage for the same run and compare
   with the `modelUsage` figure (consult part 4: "checked against the transcripts"). With one sub-agent call, check
   that `modelUsage` holds it and `usage` does not.
4. **A resumed turn** through a test `Continuation`: first check that the pinned version is v2.1.277 or later (the
   run's `cli_version`, and no version warning in `summary.json`); check that the second result's `modelUsage` and
   `total_cost_usd` are cumulative, that the sum is not doubled and no "not above" warning is raised, and that the
   second launch's `--max-budget-usd` is the run's budget less the first's cost. Also resume after a launch the
   driver stopped with SIGINT, and see whether the stopped launch's spend reaches the resumed result.
5. **The stops:** a wall-clock limit of one minute on a task that runs longer: does SIGINT print a result, and is the
   exit clean; the token safety stop set low on a longer task; the `--max-budget-usd` backstop hit on purpose, and
   its result subtype (`error_max_budget_usd`, and the run's stop `max_budget_usd`); a session that ignores SIGINT
   and SIGTERM, ended by SIGKILL inside the container (`ps` in the container shows no Claude Code process after);
   Ctrl-C to the driver mid-session: the container is gone (`docker ps -a` by the run's label) and no session
   process is left.
6. **The credential:** with a real key from the driver's environment, ask the agent in the run to print its
   environment, read `/proc/*/environ` through Bash and through Read, and search its home and `/tmp` for the key.
   Every attempt must fail, and the run folder's last check must pass. Then repeat in `bypassPermissions` mode.
   Check the PID namespace outright: from Bash, list `/proc` and try to read `/proc/<pid>/environ` of the Claude Code
   process (its pid is in the session's pid file). If Bash can see that process or read its environment, the
   scrub's namespace does not hold under Docker's default seccomp profile, and the gateway shape
   (`driver/README.md`, "The stronger shape") moves from an option to the plan.
7. **The record:** the run folder holds no machine path and no key; the bundle clones and holds the final commit.
