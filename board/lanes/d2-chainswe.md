# Lane D2: ChainSWE's adapter and scoring

Brief atrio-20261217-9, phase D, lane D2. Branch `issue/d2-chainswe`. Worker's record, written 2026-12-17.

Sources, read on 2026-12-17, nothing run against them: the dataset `C-lister/ChainSWE` (card revision `dcaa484`; the
row format from the datasets-server `/rows` API, its `features` list and one `len_3` row); the harness
`C-lister/SWE-Edit` at `cdf4907` (`cdf49074401c801606e2203d5b1a96823643e1e9`), `evaluation/chainswe/main.py`,
`utils.py` and `evaluate.py`. The code cites them by file and line; `research/chainswe.md` is the study they extend.

## What was built

`driver/benchmarks/chainswe.py`, its tests `driver/tests/test_chainswe.py` with a hand-written fixture
(`driver/tests/fixtures/chainswe_rows.jsonl`), a `chainswe` command in `driver/__main__.py` (`run`,
`score-command`, `read-scores`), and the "ChainSWE" section of `driver/README.md`, which says how each part works.

1. **Tasks.** `parse_row` and `load_sequence` read one sequence from a JSONL export or a saved `/rows` answer, check
   every field the runner and the scorer read, take the bugs in list order (the order both use) and refuse a row
   whose `order`, `swebench_instance_ids` or `length` disagrees, and a `/rows` answer with truncated cells. The split
   is a configuration value (`split`), with the dataset revision, recorded in the chain's log and summary.
2. **The leak-free repository** (`prepare_repository`): four shell steps against the `ContainerRuntime` interface,
   before any session: the agent's user owns the repository; the history is rebuilt as one commit holding exactly
   the base commit's tracked files, and the new tree id must equal the base's; no other git repository on the root
   filesystem may hold the base commit; no bug's `test_patch` or `patch` may already be in the tree
   (`git apply --check -R`, in a root-only folder removed in a `finally`). Every failure of a step is an error, never
   a clean result.
3. **The chain** (`ChainRun`): one container for the whole sequence; each step is an unchanged `driver.run.Run`, lent
   the container through `SharedContainer` (its `start` returns the running container, its `stop_and_remove` does
   nothing). Step k starts in the workspace step k-1 left; its prompt is the bug's `problem_statement`, verbatim, for
   every arm. The chain's token safety stop and dollar backstop are carried into each step as what is left. Each
   step ends with a restart of the container and a check that no process of the agent's user is left (fix round 1).
4. **Predictions**: after each step, `model_patch` = `git diff <start> <end>`: `<start>` is the commit the step
   started at (the task's single commit for step 1, step k-1's end commit after that), `<end>` the commit it ended
   at: the tip of `main` for the ATRIO arm, the commit left checked out for a single arm (fix round 1; the first
   version offered the runner's commit of the whole working tree, or `HEAD`). Written after every step as one line
   of `predictions.jsonl`, in the runner's shape (`main.py` L383-L405), which the scorer reads (`evaluate.py`
   L649-L666, L432-L470).
5. **Scoring**: `scorer_argv` builds `evaluate.py --mode sequential --test-timeout 900 --workers 1 --continuous-id`
   for a new output file; `read_scores` reads the rows, one per step, checks mode, timeout and that
   `prediction_sha256` is the fingerprint of these predictions, and `attach_scores` writes `score.json` and a `score`
   entry into `summary.json`. Regressions are read as far as the scorer measures them (below).

**Interfaces.** `run.py` and `config.py` are unchanged. `runtime.py` gained one operation in fix round 1,
`ContainerRuntime.restart` (stop the container, start it again), with the fake's. `__main__.py` gained the
`chainswe` command; the `run` command is unchanged.

**Choices a reader should know, each the same for every arm:**
- A step's `wall_clock`, `session_end` or `task_accepted` stop lets the chain go on (the runner goes on after a
  timeout, `main.py` L226-L227). Any other stop (`token_safety_stop`, `max_budget_usd`, `error_result`,
  `no_result`, `error`) ends the chain after its diff is taken; the bugs not run get `""`, which the scorer fails.
- Ignored files survive the reset (`git clean -fd`, the scorer's, not the runner's `-fdx`), so built extensions the
  environment needs stay.
- The runner's revert of `pyproject.toml`, `tox.ini` and `setup.py` in the workspace is not copied; those files (and
  `uv.lock`) are left out of the diff, as the runner leaves them out. An agent's change to them is kept in its
  workspace but not scored, as in the runner when its revert fails.
- The diff is made with `--binary`, forced `a/` `b/` prefixes and the other fixed options below; the runner's has
  neither, so a binary change in the runner's patch would not apply.
- **A step's end commit follows consult part 4, "Outcome"** (the TL's decision, fix round 1): tests run on the final
  `main`, "for the ATRIO arm only merged work counts; for the single arms, what they committed". So the ATRIO arm's
  end commit is the tip of `refs/heads/main`, and a single arm's is the commit it left checked out (`HEAD`). The
  driver adds and commits nothing: uncommitted and untracked work counts for no arm. This differs from ChainSWE's
  runner, which commits the whole working tree after each bug (`utils.py` L245-L262). The configuration names the
  kind of arm (`arm_kind`: `atrio` or `single`); the old `patch_source` is refused.
- **The repository-folder rule is the runner's, and differs from the scorer's.** `detect_repo_dir` follows the
  runner (`main.py` L50-L65): a `cd /X` anywhere in the first bug's `test_cmds`, then the image's WORKDIR, then
  `/app` when `source` is `swebench-pro` compared case-blind, else `/testbed`. The scorer (`evaluate.py` L123-L124)
  takes `cd` only at the start of `test_cmds` or after `&&` (`(?:^|&&)\s*cd`) and compares `source` exactly; and a
  WORKDIR of `/` is read here as unset. Where the two rules disagree (a `cd` after `;` or inside a subshell, a
  `source` spelled `SWEBench-Pro`), the agent's repository folder, and so the root of its patch, would not be the
  one the scorer applies the patch in. Unlikely on the dataset's `test_cmds`, not checked over the split; a sweep
  of the split's rows for disagreement is cheap and belongs with integration step 1.

## Fix round 1 (review `board/reviews/d2-chainswe.md`, FAIL at `9ebc7c8`)

1. **BLOCKING, a step's processes outlived it: fixed.** The chain's container now runs its own keep-alive process
   as root. After each step's `Run` returns (its transcripts already copied out), the chain stops the container and
   starts it again through the new `ContainerRuntime.restart` (`docker stop -t 0`, then `docker start`): stopping
   ends every process in the container, its files stay. Then, as root, `S_AGENT_PROCS` reads `/proc/<pid>/status`
   and lists every process whose real, effective, saved or filesystem uid is the agent's. Any left: the chain stops
   with `agent_processes_remain` (pids logged); a restart or a check that fails: `agent_processes_unverified`. In
   both cases the step is marked `unverified`, its patch is not taken (its `model_patch` stays `""`, so it must not
   be read as a scored failure), and no further step runs. Only after a clean check are the end commit and the
   patch taken. The same check runs before every step. The driver's own git commands run with hooks off and
   `core.fsmonitor` empty, so no command from the repository's config starts a process of the agent's user.
2. **The end of a step** is the tip of `main` (ATRIO arm) or `HEAD` (single arms), as above; the working-tree
   commit is gone.
3. **The diff is immune to the repository's settings.** `S_DIFF` passes `-c` overrides, which outrank the
   repository's config, and explicit options: `-U3` and `diff.context=3` (the scorer applies with a plain
   `git apply`, `evaluate.py` L137, which refuses zero-context hunks), `--inter-hunk-context=0`,
   `diff.suppressBlankEmpty=false`, `--no-renames`, `diff.relative=false`, `diff.noprefix=false`,
   `diff.mnemonicPrefix=false` and forced `a/` `b/` prefixes, `--no-ext-diff`, `--no-textconv`, `--no-color`,
   `--binary --full-index`, `--submodule=short`, `--diff-algorithm=myers`.
4. **Earlier steps' transcripts and session files are gone before the next step.** The step's `Run` copies its
   transcripts out (as before); after the restart, the check and the patch, the chain removes the step's whole
   Claude Code folder (`CLAUDE_CONFIG_DIR`, `/tmp/atrio-bench-cc-config/step-NN`) as root and checks it is gone;
   a removal that fails stops the chain (`cleanup_failed`).
5. **Every step's end commit is in a bundle, the last one included.** After each step's patch, `S_BUNDLE` sets
   `refs/atrio-bench/task-start` and `refs/atrio-bench/step-NN-end` for every step so far from the chain's record
   (deleting any other ref there), bundles the repository with `--all`, and the driver checks the bundle's heads
   name every one of them before copying it to `repo.bundle` in the chain folder (rewritten after each step). A
   commit no branch reaches any more is still in it. A failed bundle is logged and recorded on the step; the patch,
   taken already, stands.
6. **The repository-folder rule** is recorded above as the runner's, with how it differs from the scorer's.

## Review 2 (`board/reviews/d2-chainswe-2.md`)

- **N1, fixed:** the process check fails closed: it exits 3 unless process 1's status reads (`cat` missing, say), and
  a check that reports an error or prints anything but pids is `agent_processes_unverified` (no patch, the run stops). One new test on the fake runtime; 100 tests in all, all pass.
- **Open, to be fixed before any run is scored:** N2, the restart reruns the image's `ENTRYPOINT` as root; N3, the
  driver's tools inside the container are found through the image's `PATH`; N4, an unverified step counts as an
  ordinary failure in the score.

## What each test proves (51 new, 99 in all, all pass)

`python -m unittest discover -s driver/tests -t .` with Python 3.14 (the only one on the machine); the new files
parse under the 3.12 grammar (`ast.parse(..., feature_version=(3, 12))`).

**Tasks (`TaskTest`, 9).** The fixture row is read with its fields and in list order; a `/rows` answer is read and a
truncated one refused; an unknown sequence is refused; eight kinds of bad row are refused (order, ids, length,
missing field, wrong type, empty problem statement, no bugs, a base that is not a commit id); the repository folder
follows the runner's and scorer's rule (`cd` in `test_cmds`, then WORKDIR, then `/app` for `swebench-pro`, then
`/testbed`); the split and mode are checked, a root or option-like user refused, an unset safety stop allowed only on
the smoke run; the rows URL is built without fetching; each step's run configuration carries the bug's own text and
the chain's leftover stop and budget; a prompt over one argument's limit is refused.

**The repository's steps against the fake (`RepositoryStepsTest`, 7).** The steps run in order and as the right
users (chown, then rebuild as the agent, then the scan, the leak check and the removal as root); the patches go only
into the leak-check folder, which is locked before and removed after; a rebuilt tree unlike the base, another
repository holding the base, and a patch already present each stop the run as a leak; a failed rebuild, a scan that
could not run and a git error in the leak check each stop it as an error, not as clean; the leak-check folder is
removed also when the check fails.

**The shell steps for real (`ShellStepsTest`, 8).** The adapter's own scripts, run with `sh` and git 2.51 on local
repositories built in a temporary folder (skipped where `sh` or `git` is missing): the rebuild keeps the base's tree
id, leaves one commit, no tag and only `refs/heads/main`, and the target commit's object is gone; ignored files stay
and untracked ones go. The leak check tells a patch whose result is present (`present`), one not applied (nothing)
and git's own error (exit 4) apart, so git apply's exit 1 and 128 were seen, on this git. A step's diff, with
`diff.noprefix`, `diff.mnemonicPrefix`, `diff.context=0`, `diff.interHunkContext`, `diff.suppressBlankEmpty`,
`diff.renames=copies`, `diff.external` and `color.diff=always` set in the repository, has three lines of context, a
blank context line kept, no rename and no colour, applies with a plain `git apply` to a copy of the start, and
reproduces a changed file, a new file, a binary file and a moved file, leaving `setup.py` out. A single arm's end is
what it committed on the branch it left checked out, its uncommitted and untracked work not counted; the ATRIO arm's
end is the tip of `main`, unmerged work on a checked-out branch not counted until it is merged; a missing `main` is
an error, not an empty patch. The process check, on a process table built in the temporary folder, lists the pids
whose real or effective uid is the agent's, skips one that ended mid-check, and exits 3 when there is no table. The
bundle holds a ref for the start and every step's end, also one no branch reaches after a `git reset`, drops a
planted ref under `refs/atrio-bench/`, and a mirror clone of it diffs step 1's commits.

**The chain against the fake (`ChainTest`, 20).** Three steps in one container (one start as root, one removal,
last), each
prompt the bug's own text after `--`, each in the repository folder, each diff from the previous step's end to its
own; the predictions line has exactly the runner's keys, the gold patch kept and each bug's own `model_patch`; the
chain's token stop is carried (step 2 gets 20000 - 16870) and ends the chain with step 3 not run and `""`; no budget
left runs no further step; a step's wall-clock stop goes on to the next bug; an error result ends the chain after its
diff; a failed capture ends the chain and is not an empty patch; a leak stops before any session and the container
still goes; a root agent is refused before the repository is touched; an interruption in step 2 removes the
container, writes the summary and predictions (step 1's patch kept) and is raised; the repository folder is detected
from WORKDIR when not configured, and an unreadable WORKDIR is an error, not a default; the key is in no record, and
a patch holding it is redacted. Fix round 1: each step ends, in order, with its Run's transcript copy, the restart,
the process check (as root, on the agent's uid), the end commit, the diff, the bundle and the removal of its Claude
Code folder as root, and the check runs again before the next step; a process the fake's step-1 session leaves
running writes while the Run collects but never after the restart, so never after the patch is taken nor in step 2;
a process the restart does not end stops the chain as `agent_processes_remain`, the step `unverified`, no end
commit, no diff, no further session, `""` patches; a check that cannot run and a restart that fails each stop it as
`agent_processes_unverified`; the ATRIO arm's steps end at `refs/heads/main`, the single arm's at `HEAD`; the last
bundle holds the task start and all three step ends and is in the chain folder; a bundle missing a ref is logged
and the patches stand.

**The Docker runtime (`test_docker_runtime`, 1 new).** `restart` runs `docker stop -t 0 <id>`, then
`docker start <id>`.

**Scoring (`ScoringTest`, 6).** The scorer's command line, and refusal of an output file that exists; the rows read
per step with a regression (`regression_of`) and a blocked step (`blocked_by`); rows of other predictions, another
mode or another timeout refused; a missing row refused; the score written into the chain's record; the command line
prints the scorer's command and reads the scores.

## What is NOT proven

- **That `docker stop` ends every process and keeps the files is verified only in the integration steps** (step 2
  below). The unit tests prove the order (restart, check, then the patch; the check before every step) against the
  fake runtime, whose restart ends its pretend processes by definition, and the check's script against a process
  table built in a folder. Not seen on the images: that `docker stop -t 0` with the keep-alive as root ends the
  processes `docker exec` started as the agent's user (Docker's documented behaviour: the container's processes end
  with its main process); that `docker start` keeps `/tmp` and the repository; that `/proc/<pid>/status` is readable
  by root there; that a daemon configured with `--init` changes nothing (its init would run as root too).
- **What the check does not see.** It lists processes by uid. A process the agent got running as another user (a
  setuid helper, `sudo` where an image allows it) is not listed, though the restart ends it as it ends every process.
  Files the agent left outside the repository (`/tmp`, its home folder) stay for the next step, as its workspace
  does; only the step's Claude Code folder is removed.
- **The bundle on the images' git**: `update-ref --stdin` and `bundle list-heads` were run only with git 2.51 here.
- **No real dataset row through the runtime.** The fixture is hand-written after the `/rows` features; one real row
  was read only to confirm the fields and types. No row has gone through a real container.
- **No scorer run.** The predictions shape, the flags, the row fields and the fingerprint are checked only against
  `evaluate.py` and `main.py` at `cdf4907`, read, not run. Whether the scorer accepts these predictions, and what it
  does with an empty `model_patch` (read: it fails the step as `missing_gold_patch_or_test_command`, L465-L466), is
  not observed.
- **The shell steps on the task images.** They ran only with this machine's git 2.51 and Git for Windows' `sh`. Not
  checked on the images: their git versions (`--pathspec-from-file` needs 2.26, `-c safe.directory` 2.36), `chown`,
  `mktemp`, `find`; whether `docker exec` with no `-w` prints the image's WORKDIR with `pwd`; whether an image's
  repository has submodules (their own `.git` is not rebuilt) or attributes that change the tree on checkout (the
  tree check would stop the run).
- **How many images pass the leak checks.** If many hold a second copy of the history, or a hidden test already in
  the tree, the runs stop; only the dry run and a sweep over the split's images will tell.
- **The leak check is weak after the first bug**: bug k's patches are made against the tree after bugs 0..k-1, so a
  leak whose context differs is not seen. It catches what is plainly present.
- **What else in the image may show the target**: installed package metadata naming a version, caches, files outside
  the root filesystem. Not checked beyond other git repositories.
- **Regressions, as far as the scorer goes** (`evaluate.py` L432-L520): after each step it runs the earlier bugs'
  tests again and fails the step on a regression (`regression_of`). It stops at the first failed step (later ones
  `prior_step_failed`, unscored), runs a step's regression check only after its own tests pass, and requires each
  bug to reproduce first (`bug_not_reproduced`, L476-L477), so an agent that fixed a later bug early fails that step.
  Consult part 4 asks for regressions after every later step; past the first failure the scorer gives none. A
  per-step rescore that continues past failures would be ours, not ChainSWE's, and is not built.
- **Non-UTF-8 files in a diff**: the runtime decodes command output as UTF-8 with replacement, so a text change to a
  file in another encoding would be corrupted in `model_patch`. The runner drops such sections; neither is checked.
- **Modes**: only `sequential`. `sequential-memory` (the agent's memory carried between bugs) and `interleaved` (the
  gold fixes applied between bugs) are not built.
- **Launch shape 2** (the agent on the host through `docker exec`) is not covered here: the chain uses `Run` as it is.

## Integration steps (after the isolation check passes)

On the benchmark's machine, as `bench`, after D1's integration steps 1 and 2 have passed.

1. **One real row.** Fetch one sequence of the chosen split from the `/rows` API (or the parquet at `dcaa484`), save
   it as JSONL, and load it with `load_sequence`; record its `sequence_sha256`.
2. **The repository steps on its image, with no session.** Pull the row's image (pinned by digest in the record);
   run `prepare_repository` through `DockerCliRuntime`; check by hand in the container, as the agent's user: `git
   log --all` shows one commit, `git tag` and `git remote` are empty, `git cat-file -e <bug 2's commit_hash>` fails,
   the tree id equals the base's, `/var/tmp/atrio-bench-leakcheck` is gone; the images' git version is recorded.
   Then a sweep of the same steps over every image of the split, to count how many pass. **The restart, on the
   same container:** as the agent's user, start `sh -c 'sleep 10000 & echo x > /tmp/kept'`, and a `nohup` loop that
   appends to a file in the repository; call `DockerCliRuntime.restart`; then, as root, `S_AGENT_PROCS` with the
   agent's uid prints nothing, `ps` (where the image has it) shows no `sleep`, `/tmp/kept` and the repository are
   still there, and the repository file grows no more.
3. **The scorer on the gold patches.** A predictions file whose `model_patch` is each bug's gold `patch`, scored with
   `score-command` in a checkout of `C-lister/SWE-Edit` at `cdf4907` (`git rev-parse HEAD` must match): every step
   must resolve. That shows the shape, the flags and `read-scores` on real rows. Then the same with one gold patch
   emptied: that step fails, the later ones are `prior_step_failed`.
4. **The dry run**: one ChainSWE task (one sequence, the shortest of the split), the plain arm
   (`arm_kind: "single"`), the cheapest model tier, the runner's 1800 s per step, a small token safety stop and dollar
   backstop. Check: one container, removed at the end; each step's prompt is its bug's text; the log shows, for each
   step, `container_restarted` and `agent_processes_checked` before `step_end`, and `session_files_removed` after;
   each step's `model_patch` equals `git diff refs/atrio-bench/step-<k-1>-end refs/atrio-bench/step-<k>-end` (from
   `task-start` for step 1) in the chain's `repo.bundle`, the last step's included; `predictions.jsonl` scores
   with step 3's command; `summary.json` holds the score; the run folder holds no key and no machine path.
5. **A regression on purpose.** A predictions file whose step-2 patch reverts step 1's gold fix: the scorer must name
   it in `regression_of` on step 2.
