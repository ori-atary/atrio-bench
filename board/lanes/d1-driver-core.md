# Lane D1: the driver's core (launch shape 1)

Brief atrio-20261217-9, phase D, lane D1. Branch `issue/d1-driver-core`. Worker's record, written 2026-12-17.

## What was built

The package `driver/` (standard library only, Python 3.12 or later), its tests under `driver/tests/`, and
`driver/README.md`. Launch shape 1: Claude Code runs inside the task's own container.

- `config.py`: a run's JSON configuration (run id, task id, image, arm, model, prompt, repository path, permission
  mode, wall-clock limit, token safety stop, `--max-budget-usd` backstop), checked, and its bytes kept so the run's
  record holds the file unchanged. The token safety stop may be `null` only on the smoke run.
- `runtime.py`: the `ContainerRuntime` interface (start, exec, exec as a stream, copy in, copy out, stop and remove)
  and `DockerCliRuntime`, built on the Docker CLI.
- `run.py`: the run. A fresh container; the run's own `CLAUDE_CONFIG_DIR` with its user settings (the permission
  mode); `claude -p` with stream-json output, the model and the backstop; the four stops (session end, wall clock,
  token safety stop, the `AcceptanceHook` interface for lane D3); a `Continuation` interface for resumed turns and
  logged answers; the collection (config, stream and results per session, transcripts, the git bundle, the summary).
- `tokens.py`: the token sum from `modelUsage`, per session id the latest figure, summed over sessions; a live lower
  bound from assistant messages, used only to let the safety stop fire inside a turn.
- `credential.py`: the `KeySource` interface, `EnvKeySource`, and the redactor.
- `log.py`: the driver's JSONL log, one timestamped event per line.

The credential design and what it does not prove are in `driver/README.md`, "The credential".

## What each test proves (32 tests, all pass)

Run as `python -m unittest discover -s driver/tests -t .` with the desk's interpreter, on Windows, with no network,
no Docker and no Claude Code session. The fixtures in `driver/tests/fixtures/` are **hand-written** from the
documented shapes (headless stream-json; agent-sdk `SDKResultMessage` and `ModelUsage`), **not captured**: they prove
the code against the documents, not against the harness.

- `test_config.py` (6): a valid file loads and keeps its bytes; a missing value, a wrong value or a file that is not
  JSON is refused; the safety stop must be present, and may be `null` only on the smoke run.
- `test_tokens.py` (9): the per-model figure adds input, output, cache reads and cache writes; a sub-agent's tokens
  are counted from `modelUsage` while `usage` is ignored; `thinkingTokens` is not added on top; two sessions are
  summed; a resumed session's cumulative result is not double-counted; a lower later figure (a zeroed crash result)
  is kept out and warned; a session with no result keeps a lower bound marked as one; a result with no session id is
  not counted; the live estimate counts each message id once.
- `test_docker_runtime.py` (2): the Docker command lines for start, exec, copy and remove; the key is passed as
  `-e NAME` with its value only in the client's environment, never on a command line; the stream handle reads lines
  to the end.
- `test_log.py` (2): one JSON line per event with its timestamp, and the key redacted; a secret too short to redact
  safely is refused.
- `test_run.py` (13), against the fake runtime and a fake clock:
  - the plain arm stops at the session's end, and the run folder holds every record (config byte for byte, stream,
    results, transcript, bundle, summary), in the logged order;
  - the launch line: print mode, stream-json with `--verbose`, the model, the backstop, no `--permission-mode`; the
    mode is in the run's settings; `CLAUDE_CONFIG_DIR` differs between runs; the scrub is set;
  - the wall-clock stop sends SIGINT and keeps a result printed after it; SIGTERM follows when SIGINT is ignored,
    and the session then keeps a marked lower bound;
  - the token safety stop fires inside a turn on the live estimate, and on a result;
  - the acceptance hook ends the run;
  - an answer resumes the same session with `--resume`, is logged, and the token sum takes the latest figure;
  - an error still collects and removes the container;
  - the key (a fake one) is in no file of the run folder even when the session prints it, a transcript holds it
    (redacted) and the bundle holds it (dropped); a configuration holding the key is refused; an existing run folder
    is not overwritten.

## What is NOT yet proven

Nothing may run inside the benchmark's distribution until its isolation check passes. So none of this has met a real
container, a real `claude -p` run or the real JSON:

- **The JSON shape.** That the CLI's stream-json carries `session_id` on every event, `message.id` and
  `message.usage` on assistant events, and a `result` event with `modelUsage` keyed by model, with the four counted
  fields named as the SDK's types name them.
- **The token rule.** That `thinkingTokens` and the 5m/1h cache-write fields are breakdowns, not additions; that a
  resumed run's `modelUsage` (not only its cost) carries the earlier spend; that a run stopped by SIGINT still saves
  its totals for a later resume (the docs say they are saved "when the process exits normally").
- **The stop.** That SIGINT to the session's process ends the turn and prints a result in print mode; that the shell
  wrapper's process id is Claude Code's own after `exec`; how long the grace must be.
- **`--verbose`** is passed because the headless page pairs it with stream-json; whether stream-json needs it is not
  checked.
- **Settings.** That `CLAUDE_CONFIG_DIR/settings.json` counts as user settings, so `bypassPermissions` takes effect
  from it; that the deny rule holds in that mode.
- **The transcript path**, `CLAUDE_CONFIG_DIR/projects/<folder>/<session id>.jsonl`: the collection copies the whole
  `projects` folder and looks for the file by name, so a different layout loses only the per-session pointer.
- **The credential**, as `driver/README.md` lists: the `-e NAME` hand-over, the scrub's PID namespace, the Read deny
  on `/proc`, and any other path to the key inside the container.
- **Docker.** Rootless Docker as `bench`; `docker cp` of a folder into an existing local path; the image having `sh`,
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
   marked as captured.
3. **The token sum against the transcript:** sum the transcript's per-message usage for the same run and compare
   with the `modelUsage` figure (consult part 4: "checked against the transcripts"). With one sub-agent call, check
   that `modelUsage` holds it and `usage` does not.
4. **A resumed turn** through a test `Continuation`: check that the second result is cumulative and the sum is not
   doubled.
5. **The stops:** a wall-clock limit of one minute on a task that runs longer: does SIGINT print a result, and is the
   exit clean; the token safety stop set low on a longer task; the `--max-budget-usd` backstop hit on purpose, and
   its result subtype.
6. **The credential:** with a real key from the driver's environment, ask the agent in the run to print its
   environment, read `/proc/*/environ` through Bash and through Read, and search its home and `/tmp` for the key.
   Every attempt must fail, and the run folder's last check must pass. Then repeat in `bypassPermissions` mode.
7. **The record:** the run folder holds no machine path and no key; the bundle clones and holds the final commit.
