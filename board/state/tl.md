# Bench TL state

Brief `atrio-20261218-5` (the benchmark's preparation, ready at the v2.7 tag), in the ATRIO repository
(`board/briefs/atrio-20261218-5.md`). The previous brief, `atrio-20261217-9`, is closed (below). This file is the bench
TL's board. After a compaction, the TL re-reads the brief and this file before it acts.

## Now (2026-12-18): part 1 done, part 2 waits for the CTO's word

- Part 1, the priced plan, is `board/plans/next-brief.md`: drafted by a worker, reviewed by a fresh reviewer (FAIL on
  two blocking findings and eight minors, all folded by the TL), committed on `main`.
- Totals (tokens, central / buffered): the next brief 153.9M / 230.9M (122.8M / 184.2M without D-b's build); part 2
  as asked 40.8M / 61.2M against a 12M / 18M grant; option A 21.7M / 32.6M (recommended), option B 12.2M / 18.3M.
- Part 1's measured spend: 3.07M (the TL's window, with its boot, 1.42M; the worker 0.94M; the reviewer 0.71M),
  against 2M central and a 3M ceiling.
- No lane, branch or worktree is open. Part 2 opens only on the CTO's word (`atrio-20261218-5/cto/1`).

## The CTO's decisions in brief `atrio-20261218-5`

- `cto/1`: the brief; part 1 at 2M / 3M; part 2 up to 12M / 18M on the CTO's word; no paid run; no change to ATRIO.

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
