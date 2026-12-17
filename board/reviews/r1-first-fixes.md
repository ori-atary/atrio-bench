# Review R1: first fixes

- **Branch:** `issue/first-fixes`
- **Head commit read:** `e3c65b86ed031b88539f6e085620d4d8eb9ef719` (`e3c65b8`), against `main` at `7a6edce`
- **Date:** 2026-12-17
- **Reviewer:** a fresh AI reviewer agent, with no part in writing the change
- **Verdict:** PASS-WITH-MINORS

## The change

One commit, `e3c65b8`: adds `LICENSE` (202 lines) and replaces the one-line `README.md` with a 27-line one. Nothing
else is touched.

## Findings

1. **MINOR, `README.md` lines 21 to 23.** "Every other change ... reaches `main` only after a fresh reviewer has passed
   it" reads as a guarantee. It is a working rule kept by the bench Team lead (`board/state/tl.md`, lines 7 to 10), not
   something the host enforces: GitHub's public API reports `main` as not protected. An outsider who checks will find
   that, and the sentence should not let them think otherwise. Suggest saying it is the repository's rule, and that
   each verdict is recorded under `board/reviews/`, so the claim can be checked commit by commit.
2. **MINOR, `README.md` line 23.** "Errors are corrected in commits that say what was wrong" is stated as present
   practice, but no such correction exists in the history yet. Line 15 already says it in the future ("will be
   corrected"); line 23 should match, e.g. "Errors will be corrected in commits that say what was wrong."

No blocking finding.

## What was checked

- **Head.** `issue/first-fixes`, `origin/issue/first-fixes` and `e3c65b8` all resolve to the same commit; `main` is
  `7a6edce`. The diff `main...e3c65b8` touches only `LICENSE` and `README.md`.
- **LICENSE.** Fetched https://www.apache.org/licenses/LICENSE-2.0.txt and compared it with the blob at `e3c65b8` and
  with the worktree file: both 11358 bytes, identical SHA-256
  (`cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`), `cmp` reports no difference, and the git blob
  id equals the fetched file's (`d645695673349e3947e8e5ae42332d0ac3164cd7`). No carriage returns.
- **README, line by line, against the repository on this branch and on `main`.**
  - Lines 3 to 6 (what the repository is, built in the open, will hold harness, method and later results): a statement
    of purpose, with no design, plan or result described. True.
  - Line 10 (work in progress, nothing is a result yet): true. `research/benchmarks.md` says the same at its top, and
    `board/state/tl.md` says nothing has run yet.
  - Lines 14 and 15 (the survey was written by an AI assistant, is unreviewed, a review is under way): commit
    `d6ce6f1`, which added the survey, is authored by an AI assistant identity; no review record exists in the
    repository; `board/state/tl.md` lists lane B0, the survey's review, as starting. True.
  - Line 16 (`board/` holds the TL's state file now, lane and review files later): `main` holds only
    `board/state/tl.md` under `board/`. True.
  - Lines 21 to 23 (how changes reach `main`; the survey predates the rule): the board's records are committed to
    `main` directly (`7a6edce`), and the rule first appears in `board/state/tl.md` in `7a6edce`, after the survey's
    commit `d6ce6f1`. True as history. See findings 1 and 2 for the wording.
  - Line 27 (Apache License 2.0): matches `LICENSE`.
- **Links.** `https://github.com/ori-atary/atrio` answers 200 without sign-in (public). `LICENSE` is a relative link
  to a file present at the repository root.
- **Commit.** Author and committer use a GitHub noreply address. The message says what changed and why, names the
  licence's source, and is written for an outside reader.
- **Public-file hygiene.** No personal data, machine path or secret in the README, the LICENSE or the commit message.
  (The repository's first commit, `3d2d609`, which this branch does not touch, carries a personal address in its
  metadata; `board/state/tl.md` already records that for the CEO.)
- **Brief.** Both items are met: an Apache-2.0 `LICENSE`, and a short README saying what the repository is, that it is
  work in progress, and that nothing in it is a result yet.

## Minors folded (the bench TL, 2026-12-17)

Both minors were folded in one commit, `e0de377`, on the same branch, which changes only `README.md`: the review
rule is now stated as the repository's own working rule, not a GitHub setting, with a pointer to `board/reviews/`;
and the sentence on errors is in the future tense. The TL read the diff `e3c65b8..e0de377`. Merged on this verdict.
