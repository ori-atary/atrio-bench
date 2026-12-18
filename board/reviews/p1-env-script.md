# Review: lane P1, the environment script

## Round 1, at `f43a630` (branch `issue/p1-env-script`)

A fresh reviewer, by reading the diff and the scripts and grepping every tracked file of the branch; nothing run in the
distribution. **Verdict: PASS-WITH-MINORS.** The seven requirements of the plan review's disposition
(`p1-env-script-plan.md`) are met: pinned Ubuntu packages held and a mismatch reported FAIL; no JSONL conversion; leak
counts by count only, names passed at run time; the distribution's Claude Code labelled not the runs' pin; shellcheck
not installed by root; a fully locked `--require-hashes` file (7 packages, 125 hashes); ICAE-Bench not fetched. No
host name, account name, Windows path or key-like string in any tracked file of the branch. The expected FAIL (root's
P2, the recorded residual risk) is narrow and shown as FAIL.

Minors, to fold:
1. A part that dies early leaves its rows missing and the run can still exit 0: add a completion row per part and a
   FAIL when it is missing.
2. The drive-path leak pattern matches `https://`: anchor it on a non-alphanumeric before the drive letter.
3. "`--check` changes nothing" is not quite true (a transient `whoami.exe` in `/tmp`); say so, and remove it in the
   exit trap as well.
4. The first result file names commit `4ad5bb1`, where the scripts did not exist yet (they were untracked); the dirty
   test ignores untracked files. Use `git status --porcelain`; annotate or drop the stale result.
5. The hash check's FAIL path is correct by reading, but no negative run was recorded, and a replaced wrong-hash file is
   logged only as "fetched".
6. The python3.12 move (0ubuntu0.16 to 0ubuntu0.19, and three unheld dependencies) is disclosed; one sentence on the
   older results that recorded 0.16.
7. (Nit) README.md line 25 longer than the file's wrap.
