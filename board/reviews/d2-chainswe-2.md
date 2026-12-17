# Review 2: lane D2, ChainSWE's adapter and scoring (fix round 1)

- Branch: `issue/d2-chainswe`. Heads read: `607950d` (`607950d02acd0868334a9055345b4abbdb0c89da`), as a delta from
  `9ebc7c8`, the head the first review read (`board/reviews/d2-chainswe.md`, FAIL). Two commits: `a867b31` (the
  code) and `607950d` (the lane record).
- Date: 2026-12-17.
- Reviewer: a fresh AI reviewer agent, with no part in the lane's work or the first review.
- Scope: a delta review. Only the first review's findings and what the fix adds were checked. What the first
  review found sound was not checked again.
- Verdict: **PASS-WITH-MINORS**. The blocking finding is fixed as far as unit tests can show. The lane file says
  plainly that real Docker behaviour is not yet proven. Four new MINOR findings are listed below. None of them
  reopens the blocking finding on the fake.
- Tests: `python -m unittest discover -s driver/tests -t .` in the lane's worktree at `607950d`: **99 run, all
  pass**, none skipped. That is 12 more than the 87 at `9ebc7c8`.

## The earlier findings

1. **BLOCKING, a step's processes outlived it: FIXED (proven on the fake only, and the lane file says so).**
   - **The mechanism.** The chain's container now starts as root (`chainswe.py` L697-L698). Its main process is
     `sleep infinity` (`runtime.py` L185). After each step's `Run` returns, `restart` runs `docker stop -t 0` and
     then `docker start` (`runtime.py` L212-L219). The container is not started with `--rm` or `--pid=host`, so a
     stop ends its whole PID namespace and the files stay. Every `exec` in `run.py` and `chainswe.py` names its
     user, so starting the container as root makes no session or step run as root by default (checked:
     `run.py` L295-L391, L485, L527).
   - **The check.** Next, as root, `S_AGENT_PROCS` lists every `/proc/<pid>/status` whose real, effective, saved or
     filesystem uid is the agent's. Only after a clean check are the end commit and the diff taken (L807-L832).
     The same check runs before every step, step 1 included (L784-L787).
   - **A failed check stops the chain with no patch.** A failed restart, a check that exits non-zero, and any pid
     left over each set the step to `unverified` and return before `take_patch`. In each case the patch stays
     `""`, no later session runs, and the container is still removed in the `finally`.
   - **The window after the check is closed.** Between the check and the next check, only the driver's own
     commands run:
     - `rev-parse`, `diff`, `for-each-ref`, `update-ref` and `bundle` run as the agent's user.
     - Two `rm -rf` run as root.
     - None of them runs a command from the repository's config. Hooks go to `/dev/null`, which also covers
       `reference-transaction` on `update-ref`. `core.fsmonitor` is empty. External diff and textconv are off.
       There is no pager. None of these commands triggers `gc --auto`.
   - **Zombies** have no effect after a restart. Before the restart they would show as pids, which is a safe
     false stop, not a false clean.
   - **Processes of another user.** A process of another uid that the agent got running (a setuid helper, or
     `sudo` where an image allows it) is ended by the restart. The check does not list it, and the lane file says
     so (L176-L178).
   - **The tests prove it on the fake.** Three things are shown: the order (restart, check, end, diff, bundle,
     session-files removal, then the check before the next step), that a lingering writer writes nothing after the
     restart, and that a restart that does not end a process, a failed check or a failed restart stops the chain
     with no end commit, no diff and no next session. The check script runs against a process table built in a
     folder, and `restart`'s Docker command line is checked.
   - **The lane file is plain about what is unproven.** Its "What is NOT proven" section, first item (L170-L175),
     says the fake's restart "ends its pretend processes by definition". It also says Docker's behaviour on the
     images is verified only in integration step 2, which now includes a restart test with a `nohup` writer
     (L221-L225).
   - New findings N1 to N3 below are gaps at the edges of this fix. None of them undoes it.
2. **MINOR, the end commit does not follow the consult: FIXED.**
   - `END_REFS` (L115) ends the ATRIO arm at `refs/heads/main` and a single arm at `HEAD`. The driver no longer
     adds or commits anything, so uncommitted and untracked work counts for no arm.
   - This matches consult part 4, "Outcome": "run by the driver on the final `main`"; "for the ATRIO arm only
     merged work counts"; "for the single arms, it is what they committed". Reading the single arms' end as
     `HEAD` is the TL's recorded decision.
   - The rebuilt repository's branch is `main` (`S_REBUILD`, `git symbolic-ref HEAD refs/heads/main`), so the
     ref exists from the start. A missing ref is an error, not an empty patch (tested with real git).
   - `patch_source` is now refused.
3. **MINOR, repository config could change the patch's form: FIXED.**
   - `S_DIFF` (L496-L499) fixes the form two ways. Command-line `-c` settings fix context, inter-hunk context,
     blank context lines, prefixes, relative paths, renames and path quoting. Explicit options add `-U3`,
     `--no-renames`, `--full-index`, `--submodule=short`, `--diff-algorithm=myers`, the forced prefixes, and no
     external diff, textconv or colour.
   - The test sets eight hostile settings, `diff.context=0` among them, then applies the diff with plain
     `git apply`.
4. **MINOR, earlier steps' transcripts stayed readable: FIXED as asked.**
   - Each step's whole `CLAUDE_CONFIG_DIR` is removed as root after its `Run` has copied it out, and the driver
     checks it is gone (L843-L851). A removal that fails stops the chain (`cleanup_failed`).
   - Claude Code's own temporary files outside that folder, in `/tmp`, are not removed. The lane file already
     says `/tmp` stays (L178-L179).
5. **MINOR, the last step's end commit was in no bundle: FIXED.**
   - After each step, `S_BUNDLE` sets `refs/atrio-bench/task-start` and `refs/atrio-bench/step-NN-end`, deleting
     any ref planted there, and bundles `--all`. The driver checks the bundle's heads before keeping it.
   - Integration step 4 is reworded to diff those refs.
   - A real-git test covers it, including a step's commit that no branch reaches any more.
6. **MINOR, the repository-folder rule: FIXED.**
   - The `detect_repo_dir` docstring and the lane file (L63-L69) now say the rule is the runner's, and how the
     scorer's differs (`cd` only at the start or after `&&`, and `source` compared exactly).
   - A sweep of the split's rows is proposed for integration step 1.

## New findings

- **N1, MINOR (correctness of the check): a check that could not read the table can still answer "none left".**
  - Where: `driver/benchmarks/chainswe.py` L460-L466 (`S_AGENT_PROCS`).
  - The script fails closed only when `$p/1` is missing. Each process's `cat "$d/status" 2>/dev/null` fails
    silently, and the script ends `exit 0`.
  - Seen here: with `cat` not found on `PATH`, against a table holding a process of uid 1000, it printed nothing
    and exited 0. A status it cannot read gives the same result.
  - This contradicts the comment ("a check that could not run is never read as an empty one"). The restart, not
    the check, ends the processes, so this weakens the proof rather than the fix.
  - Fix: read with the shell (`while read ... < "$d/status"`), and exit 3 unless pid 1's `Uid:` line, or at least
    one line, was read. Add a test with an unreadable status file.
- **N2, MINOR (new exposure from the fix): the restart runs the image's ENTRYPOINT again after every step, now as
  root.**
  - Where: `driver/runtime.py` L178-L186 (`docker run ... <image> sleep infinity` keeps the image's ENTRYPOINT)
    with `driver/benchmarks/chainswe.py` L697-L698 (`ROOT`) and L805.
  - Before the fix, an ENTRYPOINT ran once, as the agent's user, before any session. Now it runs as root on each
    `docker start`, after the agent has had the filesystem.
  - Risk 1: an ENTRYPOINT that reads files the agent can write (the repository, `/tmp`, its home) would run
    agent-controlled code as root. The uid-only check does not see it, and it runs on through the patch and into
    the next step.
  - Risk 2: an ENTRYPOINT that starts a service as the agent's user would stop every chain at step 1 with
    `agent_processes_remain`.
  - The lane's NOT-proven list does not mention ENTRYPOINTs.
  - Fix: start the chain's container with the entrypoint overridden (`--entrypoint sleep ... infinity`), or
    record that the split's images set none. Better, have the check accept no process but pid 1 and its own.
    Either way, add it to integration step 2.
- **N3, MINOR (hardening, partly pre-existing): the driver's commands resolve `sh`, `cat`, `git` and `rm` through
  the image's `PATH`.**
  - Where: `driver/benchmarks/chainswe.py` `_sh` (`["sh", "-c", ...]`), used for the check (as root, L862) and
    for end, diff and bundle after it.
  - This is partly pre-existing: `run.py` L305 already runs `sh` as root at each step's start.
  - If an image's `PATH` holds a folder the agent's user can write (one inside the repository, or its home), a
    planted `sh` or `cat` could fake the check as root. A planted `git` could start a process after the check
    and change the patch.
  - NOT VERIFIED that any image has such a `PATH`.
  - Fix: call `/bin/sh` and pass a fixed `PATH=/usr/sbin:/usr/bin:/sbin:/bin` to the driver's own commands.
- **N4, MINOR (record honesty): an unverified step is still scored as an ordinary failure.**
  - Where: `driver/benchmarks/chainswe.py` L948-L1033 (`read_scores`, `attach_scores`). The lane file at L80
    says the `""` patch "must not be read as a scored failure".
  - Nothing enforces that. `read-scores` does not look at the chain's `stop` or the steps' `status`. The scorer
    fails the `""` step (`missing_gold_patch_or_test_command`), and `summary.json`'s `score` counts it in
    `resolved`/`of` and `first_failure`. The same holds for `capture_failed`.
  - Fix: `attach_scores` should copy the chain's stop into the score, and mark the steps whose patch was not
    taken as unscored. Or it should refuse a chain that stopped on `agent_processes_*` or `capture_failed`.
- **Nit:** `driver/runtime.py` L213 says `docker stop -t 0` sends SIGKILL "at once". In fact it sends the stop
  signal, then SIGKILL after the 0 s grace period. The effect is the same.

## Hygiene

- No personal data, machine path or secret in the diff.
- No whitespace errors (`git diff --check`).
- Both commit messages are written for an outside reader: what changed, why, and the test count.

## Minor folded (the bench TL, 2026-12-17)

N1 was folded at `656739d` by a fresh agent: the process check now fails closed. If it cannot read process status
(process 1's status is the test), or reports an error, or prints anything but process ids, the step cannot be
verified and the chain stops with no patch. The TL read the diff `607950d..656739d` and ran the tests (100, all
pass). N2, N3 and N4 are recorded as open in `board/lanes/d2-chainswe.md`, to be fixed before any run is scored, on
the CTO's word (`atrio-20261217-9/cto/12`). Merged on this verdict, with the first review's record
(`d2-chainswe.md`, FAIL, fixed).
