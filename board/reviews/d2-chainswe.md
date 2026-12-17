# Review: lane D2, ChainSWE's adapter and scoring

- Branch: `issue/d2-chainswe`, head read: `9ebc7c8` (`9ebc7c8376a713e67263e422531a66dcd1659826`), against `main`.
- Date: 2026-12-17.
- Reviewer: a fresh AI reviewer agent, with no part in the lane's work.
- Verdict: **FAIL** (one BLOCKING finding, small to fix; the rest is sound).
- Tests: `python -m unittest discover -s driver/tests -t .` in the lane's worktree at that head: **87 run, all pass,
  none skipped** (39 of them new, as the lane file says; the shell-step tests ran with real `sh` and git).

## What was checked, and holds

- **Row format.** One real `len_3` row was fetched from the datasets-server `/rows` API: its features and the bug
  fields (`commit_hash`, `order`, `test_cmds`, `FAIL_TO_PASS` and the rest) match `SEQUENCE_FIELDS`, `BUG_FIELDS`
  and the fixture's shape; `load_sequence` reads that saved answer, takes 3 bugs in order and finds `/app` for its
  `swebench-pro` image.
- **Predictions shape.** `_SEQ_META_KEYS`, `_BUG_KEEP_KEYS`, `mode` and `model_name_or_path` are the runner's
  (`main.py` L383-L405 at `cdf4907`); the scorer's `sequential` mode replaces each `patch` by `model_patch`
  (`evaluate.py` L660-L663) and fails an empty one at `missing_gold_patch_or_test_command`, as the lane file says.
- **Scorer command and rows.** The flags (`--predictions --output --audit-dir --mode --test-timeout --workers
  --continuous-id`) are the scorer's argparse; the row fields read by `read_scores` (`bug_index`, `resolved`,
  `reason`, `failure_stage`, `regression_of`, `blocked_by`, `validation_step.regression_runs[].bug`, `evaluation`
  with `mode`, `test_timeout`, `prediction_sha256`) are those of `_result_from_report` and `evaluation_identity`;
  the fingerprint is the scorer's `sequence_fingerprint` on the same line. The README's account of regressions
  (checked after each step, stop at the first failure, `bug_not_reproduced`) is what `process_sequence` does.
- **History rewrite and the tree check.** Reset and clean as the scorer does, `.git` removed, a new one-commit repo
  from `git ls-files`; the new tree id is compared with `base^{tree}` from the image's own object store, so equal
  ids do prove the tracked files are the base's. Submodules, attributes or filters that change blobs make the check
  fail, so they stop the run rather than pass a wrong tree. Every bug's `commit_hash` goes with the old `.git`.
- **Patch base.** Step k's diff is `start_head..end_head`, a tree-to-tree diff; with `working_tree`, `git add -A`
  takes added, deleted and untracked (not ignored) files; `--binary` and forced prefixes; hooks off. History the
  agent rewrites inside a step does not change the tree diff.
- **Error paths.** A failed rebuild, scan or leak check is an error, not clean; the leak-check folder is removed in a
  `finally`; an interruption removes the container, writes predictions and summary and re-raises; per-step token and
  dollar figures count from zero and are summed, and the chain's stop and backstop are carried as what is left.
- **Honesty and hygiene.** The lane file's "NOT proven" list is candid (no real row through a container, no scorer
  run, weak leak check after bug 1, images' git versions, other files in the image). No personal data, machine
  path or secret in the diff; the commit message is written for an outside reader.

## Findings, most important first

1. **BLOCKING: a step's processes outlive the step and run into the next.** `driver/benchmarks/chainswe.py` L364-L365
   (`SharedContainer.stop_and_remove` does nothing) with L734-L737 and L753 (snapshot, then the next step).
   `Run` ends a session by signalling only the pid in its pid file (`driver/run.py` L483-L505) and relies on the
   container's removal to end everything else: "the container goes, and with it every process in it"
   (`run.py` L269-L271). In the chain the container stays, so whatever the session started (a background shell, a
   `nohup` server, a watcher, children orphaned by the SIGKILL after the grace period) keeps running while the
   driver takes step k's snapshot and through step k+1. It can write into the repository after the snapshot, so its
   work is scored as step k+1's; it can hold `.git/index.lock` and fail the capture; it shares the CPU with the next
   step. This breaks the per-step boundary that `model_patch` rests on, and it differs by arm (an arm that starts
   more background work is affected more). Fix: after each step's `Run` returns and before the snapshot, kill every
   process of the agent's uid as root (for example `pkill -KILL -u <uid>`, or `kill -9 -1` run as that user) and
   check none is left; add a test that the kill runs before the snapshot, and a line in the lane file.
2. **MINOR, to settle before the ATRIO arm runs: neither patch source is the consult's rule.** L443 (`S_SNAPSHOT_HEAD`
   reads `HEAD`) and L440-L442. Consult part 4, "Outcome": tests run "on the final `main`"; "for the ATRIO arm only
   merged work counts". `committed` takes whatever branch the agent left checked out, so unmerged work on a feature
   branch would count; `working_tree` adds everything not ignored, which for the ATRIO arm includes its worktrees
   (`.worktrees/<slug>`, added by `git add -A` as embedded repositories, so `Subproject commit` hunks in
   `model_patch`, whose effect on the scorer's `git apply` is not known) and its board files. The lane file rightly
   leaves the choice to the CTO, but the option that matches the consult, `refs/heads/main`, does not exist yet.
3. **MINOR: the claim that repository config cannot change the patch's form is too broad.** L445-L453. The agent
   owns `.git/config`; `diff.context=0` there makes zero-context hunks, which the scorer's plain `git apply`
   (`evaluate.py` L137) refuses. Pass `-U3` (and consider `--no-relative`) in `S_DIFF`, or soften the comment.
4. **MINOR: earlier steps' transcripts stay readable to later steps.** Each step's `CLAUDE_CONFIG_DIR` is
   `/tmp/atrio-bench-cc-config/step-NN`, owned by the agent's user and left in the shared container
   (`driver/config.py` L114), so step k+1 can read step k's whole conversation. ChainSWE's `sequential` mode carries
   no memory between bugs (that is `sequential-memory`). Claude Code does not load it by itself, but an arm that
   looks around gains context. Lock (root-own, `go-rwx`) or remove each step's config folder after its collection.
5. **MINOR: the last step's end commit is in no bundle, so integration step 4 cannot be done as written.** Each `Run`
   bundles the repository in its own `_collect`, before the chain's snapshot commit (L724 then L735). The final
   bundle lacks the last step's end commit (with `working_tree`), so "each step's `model_patch` equals `git diff` of
   the step's commits in the final bundle" (`board/lanes/d2-chainswe.md`, integration step 4) fails for the last
   step. Bundle once more after the last snapshot, or reword the step.
6. **MINOR: the repository-folder rule is the runner's, not quite the scorer's.** L200-L214 say "the rule both the
   runner and the scorer use". The scorer matches `cd` only at the start or after `&&`
   (`evaluate.py` L124, `(?:^|&&)\s*cd`), the runner (`main.py` L54) anywhere; the scorer compares `source` exactly,
   the runner and this code case-blind; and a WORKDIR of `/` differs (noted already). Where they differ the patch's
   root would not be the scorer's. Unlikely on the dataset's `test_cmds`; say so, or refuse a row where the two
   rules disagree.

## What I could not check

- Nothing ran in a container or against the task images: the images' git versions, `chown`, `find` and `mktemp`;
  whether `pwd` in `docker exec` gives WORKDIR; how many images pass the leak checks.
- The scorer was not run: whether `unidiff`'s `PatchSet` in its `commit()` (`evaluate.py` L403-L420) parses a
  `--binary` patch, and how `git apply` treats a gitlink hunk.
- Leaks outside git: ignored files kept by `git clean -fd` (`.pytest_cache`, `__pycache__`, `*.egg-info`, built
  copies) are not inspected; a copy of the project's history that does not hold the base (a shallow clone at a later
  commit, a bare repository not named `*.git`) would not be found; the agent's network access, which could reach the
  upstream fix, is the driver's isolation check, not this lane's.
- Conflicts between the scorer's applied `test_patch` of earlier bugs and a later `model_patch` touching the same
  test lines: inherent to ChainSWE's sequential scoring, the same for every arm; not measured.
