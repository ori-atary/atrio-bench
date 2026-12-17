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
   every arm. The chain's token safety stop and dollar backstop are carried into each step as what is left.
4. **Predictions**: after each step, `model_patch` = `git diff <start> <end>`: `<start>` is the commit the step
   started at (the task's single commit for step 1, step k-1's end commit after that), `<end>` the commit it ended
   at, either the driver's commit of the whole working tree (`patch_source: "working_tree"`, the runner's way) or the
   agent's own `HEAD` (`"committed"`). Written after every step as one line of `predictions.jsonl`, in the runner's
   shape (`main.py` L383-L405), which the scorer reads (`evaluate.py` L649-L666, L432-L470).
5. **Scoring**: `scorer_argv` builds `evaluate.py --mode sequential --test-timeout 900 --workers 1 --continuous-id`
   for a new output file; `read_scores` reads the rows, one per step, checks mode, timeout and that
   `prediction_sha256` is the fingerprint of these predictions, and `attach_scores` writes `score.json` and a `score`
   entry into `summary.json`. Regressions are read as far as the scorer measures them (below).

**Interfaces.** None of `run.py`, `runtime.py`, `config.py` changed. `__main__.py` gained the `chainswe` command; the
`run` command is unchanged.

**Choices a reader should know, each the same for every arm:**
- A step's `wall_clock`, `session_end` or `task_accepted` stop lets the chain go on (the runner goes on after a
  timeout, `main.py` L226-L227). Any other stop (`token_safety_stop`, `max_budget_usd`, `error_result`,
  `no_result`, `error`) ends the chain after its diff is taken; the bugs not run get `""`, which the scorer fails.
- Ignored files survive the reset (`git clean -fd`, the scorer's, not the runner's `-fdx`), so built extensions the
  environment needs stay.
- The runner's revert of `pyproject.toml`, `tox.ini` and `setup.py` in the workspace is not copied; those files (and
  `uv.lock`) are left out of the diff, as the runner leaves them out. An agent's change to them is kept in its
  workspace but not scored, as in the runner when its revert fails.
- The diff is made with `--binary` and forced `a/` `b/` prefixes; the runner's has neither, so a binary change in
  the runner's patch would not apply.
- Which `patch_source` each arm uses is open: the runner counts the working tree; consult part 4 says "For the
  single arms, it is what they committed", and for the ATRIO arm only merged work. The CTO's call.

## What each test proves (39 new, 87 in all, all pass)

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

**The shell steps for real (`ShellStepsTest`, 4).** The adapter's own scripts, run with `sh` and git 2.51 on local
repositories built in a temporary folder (skipped where `sh` or `git` is missing): the rebuild keeps the base's tree
id, leaves one commit, no tag and only `refs/heads/main`, and the target commit's object is gone; ignored files stay
and untracked ones go. The leak check tells a patch whose result is present (`present`), one not applied (nothing)
and git's own error (exit 4) apart, so git apply's exit 1 and 128 were seen, on this git. A step's diff, with
`diff.noprefix` set in the repository, applies with `git apply` to a copy of the base and reproduces a changed file, a
new file and a binary file, and leaves `setup.py` out. With `"committed"`, only the agent's commit is in the diff.

**The chain against the fake (`ChainTest`, 13).** Three steps in one container (one start, one removal, last), each
prompt the bug's own text after `--`, each in the repository folder, each diff from the previous step's end to its
own; the predictions line has exactly the runner's keys, the gold patch kept and each bug's own `model_patch`; the
chain's token stop is carried (step 2 gets 20000 - 16870) and ends the chain with step 3 not run and `""`; no budget
left runs no further step; a step's wall-clock stop goes on to the next bug; an error result ends the chain after its
diff; a failed capture ends the chain and is not an empty patch; a leak stops before any session and the container
still goes; a root agent is refused before the repository is touched; an interruption in step 2 removes the
container, writes the summary and predictions (step 1's patch kept) and is raised; the repository folder is detected
from WORKDIR when not configured, and an unreadable WORKDIR is an error, not a default; the key is in no record, and
a patch holding it is redacted.

**Scoring (`ScoringTest`, 6).** The scorer's command line, and refusal of an output file that exists; the rows read
per step with a regression (`regression_of`) and a blocked step (`blocked_by`); rows of other predictions, another
mode or another timeout refused; a missing row refused; the score written into the chain's record; the command line
prints the scorer's command and reads the scores.

## What is NOT proven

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
   Then a sweep of the same steps over every image of the split, to count how many pass.
3. **The scorer on the gold patches.** A predictions file whose `model_patch` is each bug's gold `patch`, scored with
   `score-command` in a checkout of `C-lister/SWE-Edit` at `cdf4907` (`git rev-parse HEAD` must match): every step
   must resolve. That shows the shape, the flags and `read-scores` on real rows. Then the same with one gold patch
   emptied: that step fails, the later ones are `prior_step_failed`.
4. **The dry run**: one ChainSWE task (one sequence, the shortest of the split), the plain arm, the cheapest model
   tier, `patch_source: "working_tree"`, the runner's 1800 s per step, a small token safety stop and dollar
   backstop. Check: one container, removed at the end; each step's prompt is its bug's text; each step's
   `model_patch` equals `git diff` of the step's commits in the final bundle; `predictions.jsonl` scores with step 3's
   command; `summary.json` holds the score; the run folder holds no key and no machine path.
5. **A regression on purpose.** A predictions file whose step-2 patch reverts step 1's gold fix: the scorer must name
   it in `regression_of` on step 2.
