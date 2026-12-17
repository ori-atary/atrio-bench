# Final report: brief `atrio-20261217-9`, the benchmark's ground

From the bench TL to the CTO, 2026-12-17. The CTO stopped the brief at phase D-a's second lane (`atrio-20261217-9/cto/12`),
on the bench TL's report that the rest would not fit under the ceiling. Nothing in this repository is a result.

## What is merged

| Part | What | Merge | Reviews (`board/reviews/`) |
|---|---|---|---|
| First fixes | Apache-2.0 `LICENSE`; README | `7e4aea1` | `r1-first-fixes.md` |
| A | The isolated WSL2 distribution and its scripts (`machine/`) | `83d4393` | `a1-machine.md` (FAIL, fixed), `a1-machine-2.md` |
| A | **The isolation check, both halves: PASS** (`board/lanes/a2-isolation-full.md`) | `5b95f92` | `a2-isolation-full.md` |
| B | The survey corrected in the open; reports on ChainSWE, SWE-EVO, Multi-step SWE, ICAE-Bench; the methods of CompactionBench and RigorBench (`research/`) | `d369306`, `39da9cb`, `6eef21f` | `b0-duet-survey.md`, `b1-…`, `b2-reports.md`, `fix-row-124.md` |
| C | Drafts for gate 3: the pre-registration and the scripted CEO's record format (`method/`) | `d2d9162`, `358930e` | `c1-preregistration.md`, `c2-scripted-ceo.md` |
| D1 | The driver's core for launch shape 1 (`driver/`) | `bf4d5fb` | `d1-driver-core.md` |
| D2 | ChainSWE's adapter and scoring (`driver/benchmarks/chainswe.py`) | `fa09639` | `d2-chainswe.md` (FAIL, fixed), `d2-chainswe-2.md` |

Every merge came on a fresh reviewer's PASS-WITH-MINORS with the minors folded, after any FAIL was fixed and reviewed
again. The driver (D1, D2) is unit-tested on fakes only (100 tests); nothing of it has run in a real container.

## The Definition of Done, item by item

| Item | State |
|---|---|
| The isolation check passed, with its evidence in a lane file | **Done** (`5b95f92`) |
| The study and the drafts merged, each on a review | **Done** |
| The driver merged on reviews | **Partly:** D1 and D2 merged; D3 not granted |
| The dry run's records collected | **Not done:** not granted |
| The bench TL's report, with the spend by part | This file |

## What waits, and for what

- **For the next benchmark brief** (after ATRIO's v2.7 tag, with ATRIO's Linux half, item 48; the CTO's word):
  - D3: the scripted CEO's user agent, the third arm's `CLAUDE.md`, the ATRIO arm's roles run headless.
  - The dry run: one ChainSWE task, the plain arm, the cheapest tier.
  - D-b: ICAE-Bench's launch shape, after its hidden-data question is closed.
- **Before any run is scored:** D2's open minors N2 (a restart reruns the image's entrypoint as root), N3 (tools found
  through the image's `PATH`), N4 (an unverified step counts as an ordinary failure), in `board/lanes/d2-chainswe.md`;
  D1's and D2's integration tests in the distribution, from their lane files' plans.
- **The machine:** the isolation check is run again whenever the pinned Claude Code version (2.1.345) changes, with a
  positive control for the Windows-side probe; root's hand mount of a Windows drive stays a recorded risk; the
  host-name log clean-up (`machine/08-clear-host-from-logs.sh`) is not yet run.
- **For gate 3:** the drafts' open values, each with its owner, and the design gap on the smallest effect (frozen at
  gate 3, measured by the pilot after it), which the CTO sent to ATRIO's Architect.

## Spend, measured

At the last merge (`fa09639`), from the session transcripts of the TL and every agent, every call's tokens with cache
reads included.

| Part | Guess | Measured |
|---|---|---|
| First fixes | — | 1.3M |
| A: the machine | 10M | 40.3M |
| A: the full isolation check | — | 3.6M |
| B: the study | 10M | 64.6M |
| C: the drafts | 5M (capped at 8M) | 4.9M |
| D1: the driver's core | 8M | 12.8M |
| D2: ChainSWE's adapter | 6M | 21.4M |
| The TL's own window | — | 34.0M |
| **Total** | **95M in the brief; 175M central at the end** | **182.7M** (ceiling 187.5M) |

Not in this sum: the isolation check's two Claude Code sessions, about 0.1M each on the cheapest tier (one on the
benchmark's own key, the Windows-side probe on the Windows side's sign-in), read from their own results.

## Lessons on cost

1. **Resumed long-context agents cost the most.** Phase A's worker, resumed over five rounds, cost 30.3M: each call
   re-read a context that grew past 350k tokens. From then on every round went to a fresh agent.
2. **Fresh agents fixed drafting, not code.** For documents, a fresh narrow agent cost 0.4M to 1.4M per round. For
   code, fix rounds cost 5.8M (D1, twelve minors) and 8.6M (D2, one blocking finding and five minors, guessed at 2M):
   they read a large module and its tests, and re-ran the tests many times. The size of the module and the number of
   test runs drove the cost, not the number of findings. One fix confined to one function cost 0.9M (D2's last).
3. **So:** a code fix round gets one finding, or one function, per agent, with the exact function named; a lane's
   guess is taken from this brief's measured code lanes (12.8M and 21.4M with review and fixes), not from drafting
   lanes; and a short review of the lane's plan before it is built would have caught D2's process-lifetime fault
   before it cost a fix round.
4. **The TL's own window was the largest single item,** 34.0M, 19% of the total: every one of its calls re-reads a
   long context. A TL on a brief this long should hand over to a fresh window earlier, read only summaries, and batch
   its bookkeeping.
5. **Research reviews that re-open every source** cost 12M to 16M. Checking a sample is cheaper, and was enough where
   it was used.
