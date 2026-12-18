# Plan: the next benchmark brief, and part 2 of brief `atrio-20261218-5`

From the bench TL, 2026-12-18. This is part 1 of brief `atrio-20261218-5`: a priced plan, not a result and not a
grant. Every figure below is in tokens (every call's tokens, cache reads included, as the final report counts them).
Every estimate is a **GUESS** built from measured costs, and says how it was derived. Nothing here has run.

## 1. Where things stand

- **Git:** `main` is at `1c9ab1a`, the same as `origin/main`. No other branch and no worktree is open (checked with
  git when this plan was written).
- **The last brief, `atrio-20261217-9`, is closed** and accepted in part (`board/reports/final-report.md`;
  `board/state/tl.md`). Merged on fresh reviews: the isolated WSL2 distribution and its scripts (`machine/`), the
  isolation check with both halves passing (`board/lanes/a2-isolation-full.md`), the study (`research/`), the drafts
  for gate 3 (`method/`), the driver's core D1 and ChainSWE's adapter D2 (`driver/`, `driver/benchmarks/chainswe.py`).
- **The driver is tested on fakes only** (100 unit tests). Nothing of it has run in a real container
  (`board/reports/final-report.md`).
- **Carried to the next brief** (`board/reports/final-report.md`, "What waits"): D3, the dry run, D-b, D2's minors
  N2/N3/N4, D1's and D2's integration tests, the isolation re-run on a version change, the log clean-up.
- **Spend of the last brief:** 182.7M measured, against 175M central and a 187.5M ceiling. The TL's own window was
  34.0M of it (`board/reports/final-report.md`, "Spend, measured").
- **Small debt found while planning:** `README.md`, "What is here today", still says the survey has not been
  reviewed. It has been (`board/reviews/b0-duet-survey.md`). Part 2 fixes it (section 5).

## 2. The next brief, lane by lane

The next brief follows the v2.7 tag and ATRIO's Linux half (backlog item 48); its grant is the CEO's (brief
`atrio-20261218-5`). Its paid runs (the dry run and any live check) spend against the benchmark's key.

| # | Lane | What it builds or proves | Waits on |
|---|---|---|---|
| L1 | D2's minors | Fixes N2 (a restart reruns the image's entrypoint as root), N3 (tools found through the image's `PATH`), N4 (an unverified step scored as an ordinary failure) (`board/lanes/d2-chainswe.md`, "Review 2") | Nothing; code on fakes |
| L2 | Machine upkeep | The isolation check run again if the pinned Claude Code version (2.1.345) changes, with a positive control for the Windows-side probe (`board/lanes/a2-isolation-full.md`); the log clean-up script `machine/08-clear-host-from-logs.sh` run, with evidence | The version pinned for v2.7 |
| L3 | D1 integration | D1's seven integration steps in the distribution: runtime alone, one short plain run, the token sum against the transcript, a resumed turn, the stops, the credential, the record (`board/lanes/d1-driver-core.md`, "Integration test plan") | L2 |
| L4 | D2 integration | D2's steps 1-3 and 5: one real row, the repository steps and the restart on its image plus a sweep over the split's images, the scorer on gold patches, a regression on purpose (`board/lanes/d2-chainswe.md`, "Integration steps") | L1, L3 steps 1-2 |
| L5 | The dry run | One ChainSWE task (the shortest sequence), the plain arm, the cheapest tier, with a small safety stop and the headless spend backstop; checked as D2's integration step 4 lists. It also checks the scripted CEO's user agent if the plain arm asks a question | L4 |
| L6 | D3, the ATRIO arm headless | The ATRIO arm's roles run headless in the task container: launch, messages between roles (`crossSessionInbound`), resume with the role command after a compaction, the acceptance check on the tip of `main`; first a small probe of the gate-1 open question (does an idle resumed role boot again; backlog item 42); then one toy task live on the cheapest tier | Item 48 (section 4), L3 |
| L7 | D-b0, ICAE-Bench's hidden data | Closes the question first: can an agent on the host reach the gated bundle or the data host (`research/icae-bench.md`, "Open questions")? A probe in the distribution, and a layout that puts the bundle out of reach | L2 |
| L8 | D-b1, launch shape 2 | ATRIO in the distribution working on a container, with ICAE-Bench's adapter and scoring; one real row through the runtime, no session (`board/reports/checkpoint-a-to-c.md`, "Phase D, re-sized") | L7, L6 |
| L9 | Smoke run preparation | The 3 tasks chosen and recorded; each arm's frozen configuration; the safety-stop values; the v2.7 tag named for the run; a short live check of the third arm on a toy task; the gate-2 request to the CEO | L5, L6 |
| TL | The TL's own window | Briefs, merges, board; it also starts the Claude Code sessions (see open question 3) | All |

Each lane's figure is in section 3, after the pricing method.

**D3 in full** is three parts (brief `atrio-20261217-9`, scope `cto/10`): the scripted CEO's user agent, the third
arm's `CLAUDE.md`, and the ATRIO arm's roles run headless. The first two and the ATRIO arm's interface need neither
ATRIO on Linux nor a paid run, so they are part 2's lane P4 (section 5). Only the headless roles (L6) are priced here.
If part 2 is cut (section 5), they come back here.

**Order.** L1 can start at once. L2 comes before anything else runs inside the distribution. Then L3, L4, L5 in
that order; L6 after L3, beside L4 and L5. L7 after L2; L8 after L6 and L7. L9 last. Then the gate-2 request.

**The smoke run itself is not in this plan's figures.** It is 3 tasks, one run per arm, about 110M central and 165M
buffered, by the design's guess (consult `atrio-20261217-2`, part 6; backlog item 42). It needs the CEO's grant.

## 3. Pricing method

Stated before the numbers, from the lessons of brief `atrio-20261217-9` (`board/reports/final-report.md`, "Lessons
on cost") and brief `atrio-20261218-5`.

- **A lane costs (calls) x (average context the worker carries), plus its reading and its review rounds.** Every
  call re-reads the whole context, so context size drives cost.
- **Workers stay near 150k context.** A fresh, narrow worker per step. A worker that grows to 200k-300k runs two to
  three times its estimate (brief `atrio-20261218-5`, grounding). Above that cap the lane stops and reports.
- **A code fix round is one finding, or one function, per fresh agent.**
- **A short plan review before each code lane.**
- **The TL's window is priced as its own line.**

**Units, with how each was derived.**

| Unit | Figure | Derivation |
|---|---|---|
| A short boot's context | about 60k | GUESS: one read of a brief and a few board files; not a measured figure |
| Drafting round (fresh narrow agent) | 1.0M | Measured range 0.4M-1.4M; about 12 calls x 80k |
| Reviewed draft | 2.5M | Measured: phase C, two drafts with reviews, 4.9M |
| Plan review | 0.7M | GUESS: about 10 calls x 70k, a drafting round's size |
| Document review | 1.0M | GUESS: about 12 calls x 80k, a drafting round's size |
| TL boot (hand-over) | 0.8M | GUESS: about 8 calls x 100k, reading the board and the brief |
| Code build worker | 7.5M | Measured: D2's build, 7.5M (scope `cto/9`); about 60 calls x 125k. P4's user agent alone is guessed smaller (section 5) |
| Code review | 2.2M | Derived: D2 cost 20.5M before its last fold (scope `cto/12`): 20.5 - 7.5 build - 8.6 fix = 4.4M for two reviews |
| One-finding fix | 1.0M | Measured 0.9M for a fix confined to one function (D2's last), rounded up |
| Live worker in the distribution | 4.8M | GUESS: about 40 calls x 120k (commands with long outputs) |
| A cheapest-tier test session | about 0.1M | Measured: each isolation-check session, about 0.1M |
| Plain arm, one ChainSWE task | 3M | GUESS of consult `atrio-20261217-2`, part 6 |
| Buffer | 1.5x | The brief's stop rule: a lane past 1.5x stops. The units are already measured, so no larger buffer |

**Calibration check.** D1 measured 12.8M and D2 21.4M with review and fixes. The code lanes below, other than L1's small fixes, come out at
14.5M to 33.4M: L6 and L8 are larger than D2 because each holds two builds (two workers) and a live step.

### The arithmetic, per lane

| Lane | Arithmetic (M) | Central | Buffered |
|---|---|---|---|
| L1 | 3 fixes x 1.0 + delta review 2.2 | 5.2 | 7.8 |
| L2 | re-run worker 20 calls x 100k = 2.0 + sessions 0.2 + clean-up run 10 x 100k = 1.0 + review 2.2 | 5.4 | 8.1 |
| L3 | plan 0.7 + 2 live workers x 4.8 + about 10 sessions x 0.1 + review 2.2 + 3 fixes x 1.0 | 16.5 | 24.8 |
| L4 | plan 0.7 + 2 live workers x 4.8 + review 2.2 + 2 fixes x 1.0 | 14.5 | 21.8 |
| L5 | checklist review 0.7 + live worker 4.8 + the run 3.0 + review of the records 2.2 + 2 fixes x 1.0 | 12.7 | 19.1 |
| L6 | plan 0.7 + probe 1.0 and its sessions 0.5 + 2 builds x 7.5 + 2 reviews x 2.2 + 5 fixes x 1.0 + live worker 4.8 + toy-task sessions 2.0 (GUESS) | 33.4 | 50.1 |
| L7 | probe worker 15 x 100k = 1.5 + session 0.2 + layout draft 1.0 + review 1.0 | 3.7 | 5.6 |
| L8 | plan 0.7 + 2 builds x 7.5 + 2 reviews x 2.2 + 4 fixes x 1.0 + live worker 4.8 | 28.9 | 43.4 |
| L9 | 3 drafting rounds x 1.0 + review 1.0 + live worker 20 x 120k = 2.4 + sessions 1.0 | 7.4 | 11.1 |
| TL | 9 lanes x 20 calls x 110k = 19.8 + 3 boots (hand-overs) x 0.8 + 6 lanes with sessions (L2, L3, L5, L6, L7, L9) x 6 calls x 110k = 4.0 | 26.2 | 39.3 |
| **Total** | | **153.9** | **230.9** (1.5x the central total; the rounded rows sum to 231.1) |

The TL line is 17% of the total; it was 19% in the last brief (34.0M of 182.7M). To hold it there the TL hands over
to a fresh window earlier and reads only summaries.

**Without L8** (open question 2): 153.9 - 28.9 - its TL share 2.2 = **122.8M central, 184.2M buffered.**

## 4. What the benchmark needs from backlog item 48

Item 48 is ATRIO end to end on Linux and macOS: installer, hooks, gauge, role sessions, hand-over and recovery, with a
support matrix per OS (backlog item 48). The benchmark needs the Linux half to be **verified**, not "tests only", on
Ubuntu 24.04 (the distribution's release, brief `atrio-20261217-9`, phase A) and in a task container.

| Need | How the bench checks it (in L6) |
|---|---|
| **Install** | ATRIO installs into a fresh Ubuntu 24.04 container, non-interactively, as a non-root user; exit code 0; the version and file list recorded |
| **Hooks** | A headless session fires each hook; the hook's own log shows it; the guard refuses a planted write outside the repository |
| **Gauge** | A headless role's gauge lines appear at the set thresholds; the figures agree with the transcript's token counts |
| **The hand-over cycle** | A role driven past 60% of its window writes its state file and boots again as the same role from it, in place |
| **Resume after a compaction** | A busy role does not boot again by itself (gate 1, probe 2), so the driver resumes it with the role command; the role picks up its task from its state file. Also answers the open gate-1 question for an idle role |
| **Headless roles** | CTO, TL and Architect run under `claude -p`, send and receive with `crossSessionInbound` set to `accept` (gate 1, probe 3), and carry a toy brief to a merge on `main` inside the container |

A Linux installation profile for the container is also needed (consult `atrio-20261217-2`, part 3).

## 5. Part 2's lanes

Part 2 opens on the CTO's word after this report. Its grant is 12M central and 18M ceiling (brief
`atrio-20261218-5`). Nothing in it spends against the benchmark's key.

| Lane | What | Arithmetic (M) | Central | Buffered |
|---|---|---|---|---|
| P1 | **The environment script:** one re-runnable script, built on `machine/`: tools and versions pinned; each benchmark's data fetched and checked against its published checksums; the isolation check's OS half run. It names what waits for item 48 and for a paid session (the Claude Code half of the isolation check) | plan 0.7 + build 40 x 100k = 4.0 + clean run with evidence 20 x 100k = 2.0 + review 2.2 + 2 fixes x 1.0 | 10.9 | 16.4 |
| P2 | **Configurations:** each arm's and each benchmark's configuration in files, with only the values the design fixes; each loads through `driver/config.py` | reviewed draft 2.5 + a load test 0.5 | 3.0 | 4.5 |
| P3 | **Runbooks:** ChainSWE in full (clean machine to a scored result; dry run, smoke run, pilot, main run; each cap and stop rule; the CEO's start and go); SWE-EVO and ICAE-Bench shorter; the README refreshed | 2 reviewed drafts x 2.5 + README 0.3 | 5.3 | 8.0 |
| P4 | **D3's parts without ATRIO on Linux or a paid run:** the scripted CEO's user agent (code, on fakes); the third arm's `CLAUDE.md`; the ATRIO arm's interface only | user agent: plan 0.7 + build 40 x 110k = 4.4 (GUESS: one small module answering from a script, smaller than D2's adapter) + review 2.2 + 3 fixes x 1.0 = 10.3; `CLAUDE.md` reviewed draft 2.5; interface 2.0 | 14.8 | 22.2 |
| TL | Part 2's window | 4 lanes x 15 calls x 100k = 6.0 + one boot 0.8 | 6.8 | 10.2 |
| **Total** | | | **40.8** | **61.2** (1.5x the central total) |

**The honest figure is about 3.4 times the grant.** 40.8M central against 12M; 61.2M buffered against an 18M
ceiling. Two ways to cut, for the CTO:

- **Option A, the Definition of Done's core (recommended):** P1, P2 and ChainSWE's runbook, with a TL line of 3 lanes
  x 15 calls x 100k + one boot = 5.3M. That is 10.9 + 3.0 + 2.5 + 5.3 = **21.7M central, 32.6M buffered.** It needs
  the grant raised. It meets the brief's "environment check passing on a clean run" and gives the next brief's L2-L4
  a checked machine to start from.
- **Option B, at the grant (0.2M over central, 0.3M over the ceiling):** P2, ChainSWE's runbook and the third arm's `CLAUDE.md`, with a TL line of 3 lanes x
  12 calls x 100k + a boot of 10 calls x 60k = 4.2M. That is 3.0 + 2.5 + 2.5 + 4.2 = **12.2M central, 18.3M
  buffered:** at the grant, and its buffer reaches the ceiling. The environment check is then not done in part 2.

What either option cuts moves to the next brief. Under option A that adds the user agent (10.3M), the third arm's
`CLAUDE.md` (2.5M), the interface (2.0M), the other two runbooks and the README (2.8M), and a TL share of about 4.4M:
about **22.0M central** on top of section 3's total.

## 6. Open questions

1. **Part 2 is over its grant.** Recommend option A (21.7M central), raised by the CTO inside the standing envelope,
   because the environment check is in the Definition of Done and the next brief's first lanes depend on it.
2. **D-b's build (L8) in the next brief, or after the smoke run?** Recommend: close the hidden-data question (L7) in
   the next brief, and build launch shape 2 after the smoke run. ChainSWE is the main benchmark (scope `cto/4`), and
   this saves 31.1M of the next brief's central figure.
3. **Who starts Claude Code in the distribution?** A guard on the machine lets only the TL start Claude Code, and only
   with a spend backstop (`board/state/tl.md`). Whether it also catches the driver's launches inside containers is
   not checked. Recommend: the TL starts each paid launch itself, as priced in its line; workers prepare and read.
4. **Does v2.7 change the pinned Claude Code version (2.1.345)?** Recommend: pin one version at the v2.7 tag, run the
   isolation check once on it with the positive control (L2), and keep it until the main run ends, as the design
   keeps the ATRIO tag fixed (consult `atrio-20261217-2`, part 5).
5. **ICAE-Bench's code has no licence file** (`research/icae-bench.md`, "Licence"). Running its harness and
   publishing with it needs the CEO's word or the authors' answer (consult `atrio-20261217-2`, part 7). Recommend:
   ask before L8 is built, so its cost is not spent on a harness the bench may not use.
