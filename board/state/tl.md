# Bench TL state

Brief `atrio-20261217-9` (the benchmark's ground), with scope `/cto/2`. The brief lives in the ATRIO repository
(`board/briefs/atrio-20261217-9.md`); the accepted design is ATRIO's consult `atrio-20261217-2`, parts 1 and 3 to 7.
This file is the bench TL's board. It is rewritten at each phase and before the TL's window fills. After a
compaction, the TL re-reads the brief and this file before it acts.

**How this board works.** Files under `board/` (this state, the lane files, the review records, the proposals) are
the TL's bookkeeping and are committed to `main` directly. Everything else is built on an `issue/<slug>` branch by a
worker and merged only on a fresh reviewer's PASS, or a PASS-WITH-MINORS with the minors folded in. Each verdict is
recorded under `board/reviews/`.

## Now (2026-12-17, night)

- **Phase A:** the machine is built and merged (`83d4393`). The OS-level half of the isolation check passes as the
  `bench` user, on the worker's run and on a fresh reviewer's re-run. The Claude Code half waits for the CEO's
  sign-in (below). Nothing more runs inside the distribution until then, and the next thing that runs is the full
  check, both halves.
- **Phase B:** the survey is corrected and two reports written (lane B1); four reports written (lane B2). Both are
  under review.
- **Phase C:** not started. It waits for the CTO's word on spend (below).
- Nothing in this repository is a result.

## Lanes

| Lane | What | State |
|---|---|---|
| R1 first fixes | `LICENSE`, README | merged `7e4aea1`; `board/reviews/r1-first-fixes.md` |
| A1 machine | the WSL2 distribution, the OS-level isolation check | merged `83d4393`; `board/reviews/a1-machine.md` (FAIL, fixed), `a1-machine-2.md` (PASS-WITH-MINORS, folded) |
| B0 survey review | the survey checked at its sources | done; `board/reviews/b0-duet-survey.md`; proposals and the CTO's answers in `board/proposals/b0-design-proposals.md` |
| B1 survey and two reports | survey corrected in the open; ChainSWE, SWE-EVO | head `5e7586b`, under review |
| B2 four reports | Multi-step SWE, ICAE-Bench; CompactionBench and RigorBench methods | head `ccf5eb7`, under review |

## The CTO's decisions in this brief

- `cto/3`: the phase A plan accepted; nothing runs inside the distribution before the OS-level half passes.
- `cto/4`: ChainSWE stays main (its wrapper is phase D's); SWE-Chain not added (later list); SWE-EVO secondary
  through a scorer adapter; phase D plans both launch shapes. Nothing more runs inside until a fresh review re-runs
  the full check. Grant raised to 125M central, 187.5M ceiling; report lines at 65M and 110M.
- `cto/5`: the limits fix applied inside, one full check, then a fresh re-review (done: PASS-WITH-MINORS).

## Phase A: what stays on the record

- **The stop rule was broken once,** early in lane A1: the first check run failed two probes as `bench`, and the
  worker fixed the probes and installed Docker and Claude Code instead of stopping. Both reviews found the failures
  were probe errors, not leaks, and that a complete passing run came before the installs; the lane file states the
  lapse plainly. Lane briefs now say: on a failed check, stop; a fix to a probe is reported before anything else.
- **Residual risk:** root inside the distribution can still mount a Windows drive by hand. The boundary is that
  `bench` never becomes root (no `sudo`, rootless Docker, the user-namespace mount refused).
- **Accepted behaviour:** an out-of-memory kill ends the `bench` user's whole session. A run that exceeds its memory
  stops visibly; the driver will treat it as a run stop.
- **Deferred:** `machine/08-clear-host-from-logs.sh` clears the Windows host name from the distribution's own
  journal (root-readable only, never published). It runs only after the lane's evidence is no longer needed.
- **Not yet run:** the probe changes folded at `8e83d4b` (P3, P9) take effect at the next full check.
- **Open for phase D:** a key or credential stored for `bench` can be read by anything that runs as `bench`, so
  agents in a run could read it into a transcript. The driver must keep it out of every task's reach.

## Step 1 for the CEO: the benchmark's own sign-in (exact)

Needed for the Claude Code half of the isolation check, and later for phase D's single dry run. The credential is
never written by the TL or its agents to a file, a message or a log, and never enters this repository.

1. In the Anthropic Console, under Settings, Workspaces: create a workspace named `atrio-bench`, and set its spend
   limit to a low figure of the CEO's choosing. In this brief it pays only for the isolation check's two short
   sessions and phase D's one dry run.
2. In that workspace, create an API key.
3. In a Windows terminal, run `wsl -d atrio-bench`. It opens as the `bench` user. Run this line, then paste the key
   and press Enter (nothing is shown while pasting):
   `install -d -m 700 ~/.config/atrio-bench && read -rs K && printf '%s' "$K" > ~/.config/atrio-bench/api-key && chmod 600 ~/.config/atrio-bench/api-key && unset K && echo stored`
4. Type `exit`. Then tell the CTO it is done. The TL's agent then points Claude Code at that file through its
   `apiKeyHelper` setting, which holds the file's path and not the key, and runs the full isolation check.

## Spend

Measured at the A1 merge (`83d4393`), from the session transcripts of the TL and each agent, every call's tokens
with cache reads included. Agents still running are counted to that moment.

| Part | Central | Measured | Note |
|---|---|---|---|
| A | 10M | 40.3M | the machine worker 30.3M over five rounds; two reviews 9.9M |
| First fixes (`/cto/2`) | — | 1.3M | |
| B | 10M | 49.0M | survey review 15.8M; B1 9.0M; B2 17.3M; two reviews 6.8M so far |
| C | 5M | 0 | |
| D | 70M | 0 | |
| The TL's own window | — | 7.6M | |
| **Total** | **125M** (raised in `cto/4`) | **98.1M** | ceiling 187.5M; the 65M line was passed between two measurements |

**Why it overran (measured, by transcript):** most of the spend is cache reads by agents with long contexts. The
machine worker was resumed for five rounds, and each of its calls re-read its whole context, which grew past 350k
tokens. The research agents each read dozens of sources in one context.

**What changes:** a fix round goes to a fresh agent with a narrow brief and the lane file as its handover, never to
a resumed long-context worker; research is split one benchmark per agent; a reviewer checks a sample, not every
source again.

**Forecast (a guess):** B's reviews and folds about 10M more and C about 8M, so A to C ends near 118M. Phase D's 70M
estimate would then take the total near 190M, past the 187.5M ceiling. Phase D needs re-sizing at the checkpoint,
or a smaller scope, before it starts.
