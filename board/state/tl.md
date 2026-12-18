# Bench TL state

Brief `atrio-20261218-5` (the benchmark's preparation, ready at the v2.7 tag), in the ATRIO repository
(`board/briefs/atrio-20261218-5.md`). The previous brief, `atrio-20261217-9`, is closed (below). This file is the bench
TL's board. After a compaction, the TL re-reads the brief and this file before it acts.

## Now (2026-12-18, late): brief atrio-20261218-5 accepted and closed; no brief

- Part 1, the priced plan, is `board/plans/next-brief.md` (accepted by the CTO, `cto/2`). Part 1 measured 3.07M
  against 2M / 3M.
- Part 2's granted lanes are merged on fresh reviews: P2, the configurations (`configs/`, `1785fea`), and
  ChainSWE's runbook (`runbooks/chainswe.md`, `ba5e943`). Review records in `board/reviews/p2-configs.md` and
  `board/reviews/p3-chainswe-runbook.md`.
- Part 2 so far measured 10.4M against 5.5M central (about 1.9x, past the 1.5x stop line; reported to the CTO):
  workers 2.7M (P2) and 1.8M (runbook), reviews 1.1M and 1.4M, fixes 0.4M and 0.6M, the TL's window 2.45M.
- P1, the environment script, is merged (`3179faf`) on two fresh reviews: `board/lanes/p1-env-script.md` (evidence,
  spend), `board/reviews/p1-env-script.md`. 13.1M against 10.9M central (1.2x). Part 2 measured 23.5M against 21.7M
  central and 32.6M ceiling. No lane, branch or worktree is open.
- `cto/5`: the brief is accepted (the plan, the configurations, ChainSWE's runbook, the environment script; 26.6M in
  all, the CTO's figure). Carried to the next benchmark brief: the other runbooks, D3's user agent, the third arm's
  `CLAUDE.md`, the interface, ICAE-Bench's data and licence. **Next:** nothing; the TL stays idle until the next
  benchmark brief, which follows the v2.7 tag and the CEO's grant.

## The CTO's decisions in brief `atrio-20261218-5`

- `cto/1`: the brief; part 1 at 2M / 3M; part 2 up to 12M / 18M on the CTO's word; no paid run; no change to ATRIO.
- `cto/2`: part 1 accepted (3.07M; the ceiling passed by 0.07M, noted). Part 2 opens at its grant on what options A
  and B share: P2, the configurations, and ChainSWE's runbook, 5.5M central with the TL's share. P1, the environment
  script, waits for the CEO's word on raising part 2 to 21.7M / 32.6M. On the plan's open questions: (2) close L7 in
  the next brief, build L8 after the smoke run; (3) the bench TL starts every paid launch itself; (4) one Claude Code
  version pinned at the v2.7 tag, kept to the main run's end, the isolation check run once on it with the positive
  control; (5) ICAE-Bench's licence goes to the CEO before L8 is built, not now.
- `cto/3`: P2 and ChainSWE's runbook accepted; 10.4M noted as inside part 2's 12M. `max_budget_usd` stays open: the
  loaders refusing it unset is the guard, and each run's cap is set in the brief that grants that run. If the CEO
  opens P1, it starts in a fresh window (this window runs no gauge, so no in-place hand-over).
- `cto/4`: the CEO raised part 2 to 21.7M central, 32.6M ceiling. P1 opens at 10.9M / 16.4M. Done when the script
  runs clean with its evidence in a lane file, merged on review, and README's stale line is fixed.

## Brief `atrio-20261217-9` (closed)

**How this board works.** Files under `board/` are the TL's bookkeeping and are committed to `main` directly.
Everything else is built on an `issue/<slug>` branch by a worker and merged only on a fresh reviewer's PASS, or a
PASS-WITH-MINORS with the minors folded in. Each verdict is recorded under `board/reviews/`.

### Closed on 2026-12-17

The CTO stopped the brief at phase D-a's second lane (`atrio-20261217-9/cto/12`). The final report is
`board/reports/final-report.md`: what is merged, the Definition of Done item by item, what waits and for what, the
spend by part (182.7M measured, ceiling 187.5M), and the lessons on cost. No lane, branch or worktree is open. No
process started by the TL or its agents is running. Nothing in this repository is a result.

**Next:** D3, the dry run and D-b go into the next benchmark brief, after ATRIO's v2.7 tag and its Linux half, sized
from the measured costs in the final report. The TL acts only on a new CTO message.

### The CTO's decisions in that brief

- `cto/3`: the phase A plan; nothing runs inside the distribution before the OS-level check passes.
- `cto/4`: ChainSWE main; SWE-Chain not added; SWE-EVO secondary through a scorer adapter; both launch shapes.
- `cto/5`: the limits fix applied inside, then a fresh re-review.
- `cto/6`: phase C capped at 8M, with fresh narrow agents.
- `cto/7`: phases A to C accepted; D-a granted; D-b held; D3 only what can be proven without ATRIO on Linux.
- `cto/8`, `cto/9`, `cto/10`: D2 and its review and fix round on the CTO's word; a lane past 1.5x its guess stops.
- `cto/11`: the CEO did step 1 (the benchmark's own key); the full isolation check, then its review.
- `cto/12`: merge the isolation check and D2, then stop; D3 and the dry run not granted now.

## What stays on the record

- Phase A's stop rule was broken once by its worker (`board/lanes/a-machine.md`; both A1 reviews).
- Root inside the distribution can mount a Windows drive by hand; the boundary is that `bench` never becomes root.
- The key lives only inside the distribution, read by Claude Code through `apiKeyHelper`; it is in no file of this
  repository, message or log (counted absent from every result).
- A guard on this machine lets only the TL start Claude Code, and only as `claude -p ... --max-budget-usd`; the
  isolation check's Claude Code half was therefore run by the TL.
