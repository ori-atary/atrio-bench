# Lane P1: the environment script

Brief `atrio-20261218-5`, part 2, opened by the CTO's scope `atrio-20261218-5/cto/4` on the CEO's raise of
2026-12-18 (ATRIO `board/decisions/2026-12-18-grant-raise-atrio-20261218-5.md`).

**What:** one re-runnable script, built on `machine/`, that sets up and checks the Linux environment the runs use:
tools and versions pinned; each benchmark's data fetched and checked against its published checksums; the isolation
check's OS half run. It names what waits for ATRIO item 48 and for a paid session (the Claude Code half of the
isolation check). README's stale line ("What is here today": the survey reviewed) is fixed in the same lane.

**Done when:** the script runs clean with its evidence in this file, merged on a fresh review.

**Estimate:** 10.9M central, 16.4M buffered (`board/plans/next-brief.md`, section 5). Stop and report at 16.4M.

**Steps:** plan (a worker) -> short plan review (a fresh reviewer) -> build on `issue/p1-env-script` -> clean run
with evidence -> fresh review -> fix rounds, one finding per agent -> merge.

## Log

- 2026-12-18: lane opened by the bench TL in a fresh window.
