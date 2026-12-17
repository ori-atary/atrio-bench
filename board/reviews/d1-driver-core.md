# Review: D1, the driver's core (launch shape 1)

- **Branch:** `issue/d1-driver-core`, against `main`
- **Head read:** `66d9fb5` (two commits, `c4ae12b` and `66d9fb5`; 19 files, 1916 lines added: `driver/`, its tests
  and fixtures, `driver/README.md`, `board/lanes/d1-driver-core.md`)
- **Date:** 2026-12-17
- **Reviewer:** a fresh AI reviewer agent, spawned for this head; it changed nothing on the branch
- **Verdict:** PASS-WITH-MINORS
- **Tests:** `python -m unittest discover -s driver/tests -t .` and `python -m unittest discover -s driver/tests`, from
  the worktree, Python 3.14 on Windows, no network, no Docker: **32 tests, all pass**, in both forms. Every source file
  also parses under the Python 3.12 grammar (`ast.parse(..., feature_version=(3, 12))`), and every import is from the
  standard library and present in 3.12.

## Summary

The core does what the brief asked. The run config is read from JSON and written to the record byte for byte. There is
a `ContainerRuntime` interface, a Docker CLI implementation and a fake. Each run gets a fresh container and its own
`CLAUDE_CONFIG_DIR`. Each session is `claude -p` with stream-json, `--model` and `--max-budget-usd`. There are four
stops and a collection. The token sum is right as the docs describe it. It reads `modelUsage`, never `usage`. It counts
input, output, cache reads and cache writes. It keeps the latest figure per session id and sums across ids, so a resumed
session is not counted twice. The redaction covers every path that writes into the run folder, and a last check reads
every file. The tests are not tautological: they drive the run through a scripted fake session and a fake clock, and
check figures worked out by hand from the fixtures. The lane file and the README are honest about what has not run.
None of the findings below is BLOCKING. Most of them are about the gap between the documents and the real harness,
which the integration plan should close.

## Findings

Line numbers are those of the files at `66d9fb5`.

1. **MINOR, `driver/README.md` line 32; `driver/run.py` lines 121 to 125.** `--max-budget-usd` is a cap per launch, not
   per run. The CLI reference says: "When you return to a conversation with `--continue` or `--resume`, totals restored
   from earlier runs don't count toward it". So a run whose `Continuation` resumes the session N times can spend up to
   N times `max_budget_usd`. The README calls it "the harness's own spend cap". Say that it is a cap per session
   launch, and that the token safety stop is the run's only run-level stop. Or pass the remaining budget on each
   resume (`max_budget_usd` minus the cost spent so far).
2. **MINOR, `driver/run.py` lines 259 to 263 and 341 to 347.** An error result is treated as a clean end. A session
   that ends with `subtype` `error_max_budget_usd`, `error_max_turns` or `error_during_execution`, or with `is_error`
   true (headless: an API error such as a failed sign-in still has `subtype` `"success"` and `is_error` true), is
   recorded as stop `session_end`. It is also handed to the `Continuation` as if it were a question. The data is kept
   in `results.json`, but the summary's stop reason misleads, and the scripted CEO lane would "answer" a budget stop.
   Record the last result's `subtype` and `is_error` in the session record. Stop the run, with its own reason, on an
   error result, at least on `error_max_budget_usd`.
3. **MINOR, `driver/tokens.py` lines 13 to 18; lane file lines 68 to 70.** The rule "the latest figure per session"
   depends on the version, and the lane file does not say so. Cost-tracking ("Accumulate costs across multiple
   calls") says that Claude Code saves the session's totals "when the process exits normally", and: "Before v2.1.277, a
   session that you resumed through the SDK or `claude -p` started its totals at zero". On an older pinned version, or
   after a launch that did not exit normally, the resumed result holds only that launch's spend, and the max rule
   silently undercounts. The driver records `claude --version`. Add the v2.1.277 floor to the lane file's "not
   proven" list and to integration step 4. Consider adding a check that warns when a resumed result's total is not
   above the previous one.
4. **MINOR, `driver/run.py` lines 140 and 49 to 52; `driver/README.md` line 96.** The `Read(//proc/**)` deny rule
   sits in a settings file that the agent can rewrite. The file is in `CLAUDE_CONFIG_DIR`, written as the same
   `container_user` the agent runs as. The settings page says Claude Code "watches your settings files and reloads
   them when they change ... including edits to `permissions`". So in `bypassPermissions` the agent can remove the
   rule mid-run. Write the run's settings where the agent cannot write. One way is a root-owned file passed with
   `--settings`: the permission-modes page lists `--settings` among the sources that may set `bypassPermissions`.
   Another is a managed settings file. Separately, the code comment "NOT VERIFIED that they hold in bypassPermissions
   mode" is now answered by the documents. Permission-modes says: "Deny rules block in every mode, including
   `bypassPermissions`." Keep "not verified on a run", but cite it as documented. The README's "so Claude Code's own
   Read tool cannot read `/proc/<pid>/environ`" is a claim about effect that nothing has checked. Word it as intent
   ("is meant to").
5. **MINOR, `driver/README.md` lines 93 to 95; lane file line 79.** The scrub's PID namespace is likely not to hold in
   a default Docker container. Docker's seccomp page says the default profile denies `unshare` ("Deny cloning new
   namespaces ... gated by `CAP_SYS_ADMIN`, with the exception of `unshare --user`"). It also denies `clone` with
   namespace flags. The env-vars page does not say what Claude Code does when it cannot create the namespace: whether
   it fails open or fails closed. The README does list this as not proven. Say that this is the expected weak point.
   Make integration step 6 check outright whether Bash can read `/proc/<claude pid>/environ`. If it can, the gateway
   shape (README line 112) moves from an option to the plan.
6. **MINOR, `driver/config.py` lines 101 to 103; lane file lines 81 to 82.** `bypassPermissions` is refused as root.
   Permission-modes: "On Linux and macOS ... `--dangerously-skip-permissions cannot be used with root/sudo privileges`
   ... Start Claude Code again as a non-root user." `container_user` is optional, and many task images run as root, so
   a run in that mode would fail at its first launch and be recorded as `session_end`. Require `container_user` (and
   not `root` or `0`) when `permission_mode` is `bypassPermissions`. Or list it in the lane file's Docker
   prerequisites.
7. **MINOR, `driver/credential.py` line 34.** `EnvKeySource` checks `v.strip()` but returns `v` unstripped. A key with
   trailing whitespace makes the redactor look for "key + space". The bare key, for example from an unquoted
   `echo $VAR`, would then pass both the redaction and the final check. Return `v.strip()`, or have the redactor also
   cover the stripped form.
8. **MINOR, `driver/run.py` lines 121 to 125.** A prompt or scripted answer that begins with `-` is read by the CLI
   as an option. Put `--` before the prompt, or refuse such a prompt in `Turn`. Whether the CLI honours `--` is not
   checked; add it to integration step 2.
9. **MINOR, `driver/run.py` lines 193 to 214.** Only `Exception` is caught. A `KeyboardInterrupt` (an operator's
   Ctrl-C) or a `SystemExit` skips the collection and `stop_and_remove`. Killing the local `docker exec` client does
   not end the process inside the container, so `claude -p` holds the key and goes on spending, up to its
   `--max-budget-usd`. Put the removal in a `finally` (or catch `BaseException` around the turns, then re-raise).
   Also, the "local kill" at line 362 ends only the client side, and the run then collects (lines 207 to 209) while
   the session may still be running in the container. A `kill -KILL` through the pid file before the local kill would
   end it.
10. **MINOR, `driver/run.py` lines 341 to 345.** The session record's `tokens` is the session's cumulative figure.
    For a resumed session, launches 1 and 2 show 16870 and 18975 in the test. A reader who sums `summary.json`'s
    `sessions[].tokens` double-counts. `tokens.total_tokens` is right. Name the field for what it holds, for example
    `session_tokens_cumulative`, or record the launch's own increase beside it.
11. **MINOR, repository root (no `.gitignore`).** Running the tests leaves `driver/__pycache__/` and
    `driver/tests/__pycache__/` untracked and not ignored. The `.pyc` files hold the absolute path of the machine that
    compiled them, so a `git add -A` would put machine paths into this public repository. Add a `.gitignore` with
    `__pycache__/` (and `runs/`, since the README writes run folders there by default). This reviewer's test run
    created those folders and removed them afterwards.
12. **MINOR, `driver/tokens.py` lines 107 to 115.** Cost-tracking says that per-step `output_tokens` on assistant
    messages "is a placeholder". The live estimate, and the no-result lower bound built from it, therefore undercount
    output by more than the sub-agents they already leave out. They are still lower bounds, so nothing is wrong. But
    the docstring's reason ("It misses sub-agents' calls") should also name the placeholder. Sub-agent assistant
    messages do appear in stream-json, with `parent_tool_use_id` set (headless, "Follow subagent messages"), so the
    estimate may include some sub-agent input. The docstring should not say it misses them entirely.

## What was checked

- **The stops.** Session end: EOF with no continuation. Wall clock: checked before every read, and between turns.
  Token safety stop: on each line, the ledger plus the live estimate. Acceptance hook: after each session that ended
  by itself. Then SIGINT, a grace period, SIGTERM, a grace period, and the local kill. The headless page bears out the
  SIGINT/SIGTERM claim ("Stop a run with SIGTERM": SIGTERM "records no result ... To end the turn instead, send
  SIGINT"). A driver stop can overrun the wall clock by up to two grace periods plus 10 s, and `elapsed_s` records
  this honestly.
- **The token sum.** `modelUsage` only. The four counted fields include `cacheReadInputTokens`. The latest (largest)
  figure per session id is summed across ids. Assistant message ids are counted once. Cost-tracking confirms that
  `usage` leaves out sub-agents, that `modelUsage` includes them, and that a resumed call's figures carry the
  session's earlier spend (from v2.1.277, finding 3). Several results in one launch (headless: a task notification can
  follow a result) are handled by the max rule. I worked out the fixture figures by hand: 16870, 12530, 6210 and
  18975 all match.
- **The collection.** `config.json` holds the raw bytes. Each session folder holds `stream.jsonl`, `results.json` and
  `stderr.txt`. The whole `projects` folder is copied out. The bundle is made with `git bundle create --all`. Then
  come the summary and the final secret check. Every writer goes through `_write_text` or `DriverLog` (redacted) or
  `_keep` (redacted, or dropped if binary), and `config.json` is checked before it is written.
- **The flags,** against code.claude.com/docs/en/cli-reference, /headless, /settings, /permission-modes, /env-vars and
  /agent-sdk/cost-tracking (read 2026-12-17). `-p`, `--output-format stream-json`, `--verbose` (every documented
  stream-json example pairs them), `--model`, `--max-budget-usd` (print mode only) and `--resume <id>` (keeps the id
  unless `--fork-session`) all exist. `CLAUDE_CONFIG_DIR` moves the user settings. `defaultMode`
  `bypassPermissions`/`auto` take effect from user settings and not from project settings.
  `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB`, `DISABLE_AUTOUPDATER` and `ANTHROPIC_API_KEY` ("In non-interactive mode (`-p`),
  the key is always used when present") are all documented.
- **Docker,** against docs.docker.com: `docker run -d --name --user --label IMAGE sleep infinity`,
  `docker exec -u -w -e`, `docker cp` and `docker rm -f` are all real. The `docker container exec` page does not
  document `-e NAME` with no value taking the value from the client's environment; the `docker run` page does. The
  code marks this NOT VERIFIED, rightly.
- **The credential.** No key and no key path in the code, tests, fixtures or config. The fake key is marked as not a
  credential. The key is on no command line; a test checks this. The redaction tests cover the stream, a transcript
  and a bundle. The scrub, the PID namespace and the `/proc` deny are listed as not proven. The README does not claim
  them as proven, apart from the wording in finding 4.
- **The public bar.** No personal data, machine path or secret in the tracked files or in the commit messages. The
  author email is a GitHub noreply address. The commit messages say what changed and why, for an outside reader. The
  lane file's claims match the code: 32 tests, and the per-file counts (6, 9, 2, 2, 13) are right.

## What could not be checked

- Anything against a real container, a real `claude -p` session or captured JSON. The fixtures are hand-written, as
  the lane file says.
- Whether Docker's CLI expands `-e NAME` from the client environment for `exec`; the page is silent.
- Whether the PID namespace can be created under Docker's default seccomp profile, and what Claude Code does if it
  cannot.
- Whether SIGINT in print mode prints a `result` event in stream-json. The headless page says it "end[s] the turn" but
  does not say that a result is printed.
- Behaviour under Python 3.12 itself. Only 3.14 is on this machine. The check was a 3.12-grammar parse plus a review of
  the imports.

## Minors folded (the bench TL, 2026-12-17)

All twelve minors were folded at `85a292b` by a fresh agent. The TL read the diff `66d9fb5..85a292b`, ran the tests
(48, all pass) and scanned the branch for private values. Fixed in code with tests: the budget backstop now caps the
run across resumes (1); error results are stops of their own (2); the token figures are named per launch and
cumulative, and checked on a multi-session fixture (3, 10); the agent's user is never root (6); the key is stripped
(7); a leading `-` in a prompt is not a flag (8); an interruption ends the session and removes the container (9); a
`.gitignore` (11); the docstring (12). Recorded as not yet proven, each with its check in the lane file's integration
test plan: the version and resumed-figure warnings (3), the root-owned settings file (4), the PID namespace under
Docker's default profile (5), the `--` handling against a real `claude` (8). Merged on this verdict.
