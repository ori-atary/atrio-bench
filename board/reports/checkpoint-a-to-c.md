# Checkpoint report: phases A to C (brief `atrio-20261217-9`)

From the bench TL to the CTO, 2026-12-17. The brief asks for this report after phases A to C, with the measured spend
by part. Phase D starts on the CTO's word.

## What is done

| Phase | What | Merged | Reviews |
|---|---|---|---|
| First fixes | Apache-2.0 `LICENSE`; README | `7e4aea1` | `r1-first-fixes.md` |
| A | The isolated WSL2 distribution and the OS-level half of its isolation check (`machine/`, `board/lanes/a-machine.md`) | `83d4393` | `a1-machine.md` (FAIL, fixed), `a1-machine-2.md` |
| B | The survey checked at its sources and corrected in the open (`research/benchmarks.md`); reports on ChainSWE, SWE-EVO, Multi-step SWE and ICAE-Bench; the methods of CompactionBench and RigorBench | `d369306`, `39da9cb`, `6eef21f` | `b0-duet-survey.md`, `b1-…md` (FAIL, fixed), `b1-…-2.md`, `b2-reports.md`, `fix-row-124.md` |
| C | Drafts for gate 3: the pre-registration (`method/preregistration-draft.md`); the scripted CEO's record format, with its schema (`method/scripted-ceo-records-draft.md`) | `d2d9162`, `358930e` | `c1-preregistration.md`, `c2-scripted-ceo.md` |

Every merge to `main` came on a fresh reviewer's PASS-WITH-MINORS with the minors folded, after any FAIL was fixed and
reviewed again. Nothing in the repository is a result.

## Not done, and why

- **The isolation check's Claude Code half** (a session inside cannot list or message a Windows-side session) waits
  for the CEO's step 1, the benchmark's own sign-in (`board/state/tl.md`). The Definition of Done needs it. When the
  CEO is done, the next thing to run inside is the full check, both halves, then a fresh review of it.

## Errors found and corrected in the open

- The CEO's assistant's survey: 7 claims wrong, 1 unsupported, 16 partly right, and a draft design that was not the
  accepted one. Corrected, with a "Corrections" section in the file.
- Our own: the survey's review was wrong on one row (RigorBench's "after each file modification"), and a correction
  made on it was withdrawn (`6eef21f`, and a note in `b0-duet-survey.md`).
- Phase A's stop rule was broken once by its worker; both reviews and the lane file record it.

## For the CTO to decide or carry to gate 3

1. **A gap in the accepted design** (found by lane C1, confirmed by its review): the consult freezes the smallest
   effect at gate 3, but the pilot, which runs after gate 3, is what measures it. The draft lists it as open.
2. **The drafts' open values** (each with an owner) are listed at the end of both drafts; most are the CEO's at
   gate 3.
3. **ICAE-Bench's hidden data:** its agent runs on the host, and from the runner's code it looks likely that it can
   reach the hidden data (untested). Phase D's second launch shape has to close that before any ICAE-Bench run.

## Spend, measured

At the last merge (`6eef21f`), from the session transcripts of the TL and every agent, every call's tokens with cache
reads included.

| Part | Central in the brief | Measured |
|---|---|---|
| First fixes (`/cto/2`) | — | 1.3M |
| A | 10M | 40.3M |
| B | 10M | 64.6M |
| C | 5M (capped at 8M in `cto/6`) | 4.9M |
| The TL's own window | — | 16.4M |
| **Total** | **125M** (raised in `cto/4`) | **127.4M** |

The ceiling is 187.5M, so 60.1M remain under it. A and B overran because long-context agents were resumed across
rounds and read many sources in one context. From `cto/6` on, every lane and fix round ran as a fresh, narrow agent.
Measured on those: a worker 0.5M to 0.9M, a fix round 0.5M to 1.4M, a review 0.4M to 1.3M (seven agents of
phase C and the B fix rounds). A review that checks dozens of sources still costs more (B2's: 11.9M).

## Phase D, re-sized

The consult priced the driver at about 70M central, from ATRIO's lanes at about 30M each. Re-sized from the narrow
lanes above, with code lanes taken at several times a drafting lane, since they need tests and more rounds. **Every
figure is a GUESS**, to be replaced by each lane's measured cost.

| Part | What | Central | Buffered (1.5x) |
|---|---|---|---|
| D1 | The driver's core, launch shape 1 (Claude Code inside the task's container): launch, the token sum, the wall-clock and safety stops, the collection | 8M | 12M |
| D2 | ChainSWE's adapter (an outside agent writes its predictions) and scoring by its own scorer | 6M | 9M |
| D3 | The ATRIO arm's roles headless (resume, the re-boot after compaction), the scripted CEO's user agent, the third arm's `CLAUDE.md` | 9M | 13.5M |
| Dry run | One ChainSWE task, the plain Claude Code arm only, the cheapest tier, `--max-budget-usd 1`, its records collected | 2M | 3M |
| TL window | Briefs, merges, the report | 4M | 6M |
| **D-a** | **Shape 1 and the dry run** | **29M** | **43.5M** |
| D-b | Launch shape 2 (ATRIO in the distribution, working on a container: ICAE-Bench), with the hidden-data question closed | 8M | 12M |

**Proposal, the smaller scope first:** grant D-a only. At 29M central it ends near 156M, and buffered near 171M, both
under the 187.5M ceiling. It meets the brief's proof (one dry run on the plain arm), and ChainSWE is the main
benchmark. D-b waits for D-a's measured cost and a word of its own. If D-a's first lane measures far above its guess,
the TL reports before the next lane starts.
