# Review: issue/fix-row-124

- Branch: `issue/fix-row-124`
- Head read: `d3406e7` (one commit on `358930e`, changing lines 37 and 471 of `research/benchmarks.md`)
- Date: 2026-12-17
- Reviewer: a fresh AI reviewer agent
- Verdict: **PASS-WITH-MINORS**

## What was checked

- The paper, arXiv 2606.22678 v2, HTML full text (<https://arxiv.org/html/2606.22678v2>), sections IV-A and IV-C.
- The cited section "Rows 118 and 124 of review B0" in `board/reviews/b2-reports.md` (untracked in the working copy).
- The commit message.

## Sources against the claims

- **§IV-C, word for word: confirmed.** Under "IV-C Trajectory-Based Evaluation", after the "Scoring pipeline." part
  and before "V Experimental Setup", the paragraph that opens "To prevent gameable metrics, our scoring pipeline
  implements strict validation criteria:" has as item (3): "Build Health (BH) and Test Suite Stability (TS) are
  evaluated by automatically running build and test commands (e.g., pytest, npm run build) in the isolated Docker
  environment after each file modification, ...". The quote "after each file modification" is exact.
- **§IV-A definition: confirmed.** "Pillar 5: Atomic Transition Integrity (ATI)" opens "This pillar measures whether
  the codebase remains in a healthy state between agent steps." BH is "The proportion of intermediate states in which
  the project builds successfully"; TS is "The proportion of intermediate states in which no previously-passing tests
  now fail". ATI also has a third sub-metric, Commit Hygiene (CH); the score weights BH 0.40, TS 0.40, CH 0.20.
- **The cited review section** says what line 37 says it says: B0 read only §IV-A, and the §IV-C passage supports
  the survey's paraphrase.

## Findings

1. **Line 37: cites a file that is not in the repository. Class: minor (merge-order condition).**
   `board/reviews/b2-reports.md` is untracked; it is on no branch (`issue/fix-row-124`, `main`, `origin/main`,
   `origin/issue/b2-reports` all lack it). If this branch lands first, a public line points an outside reader at a
   file that does not exist. Commit `b2-reports.md` to `main` before or with this merge, or the citation dangles.
2. **Line 37 (and 471): "ATI scores the share of intermediate states ..." is a little broad. Class: minor (nit;
   the wording predates this commit).** The share of intermediate states is what ATI's BH and TS sub-metrics score;
   ATI also counts Commit Hygiene (weight 0.20). The §IV-C sentence is likewise about BH and TS, not ATI as a whole.
   Since line 37 is rewritten here anyway, "ATI's build and test sub-metrics score the share ..." would be exact.
   Not blocking: the row is about where the build and tests run, and that part is now right.

## Other checks

- The two lines say what happened without overstating: the survey's wording stood, a correction wrongly changed it
  following B0's row 124, and a later review found that row wrong. Section citations (§IV-A, §IV-C, v2) are right.
- Line 471 drops the bare "(review row 124)" for a pointer to the corrections list: fine.
- Commit message: clear to an outside reader (what the survey said, what the correction did, what the paper says,
  where). No personal data in the diff or the message; the author address is a GitHub no-reply address.

## Minors folded (the bench TL, 2026-12-17)

Minor 1 is resolved: `board/reviews/b2-reports.md` was committed to `main` with the B2 merge (`39da9cb`). Minor 2 was
folded by the TL in `60b150c`: both lines now say ATI also counts commit hygiene. Merged on this verdict.
