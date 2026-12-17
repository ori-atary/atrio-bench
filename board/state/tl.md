# Bench TL state

Brief `atrio-20261217-9` (the benchmark's ground), with scope `/cto/2`. The brief lives in the ATRIO repository
(`board/briefs/atrio-20261217-9.md`); the accepted design is ATRIO's consult `atrio-20261217-2`, parts 1 and 3 to 7.
This file is the bench TL's board. It is rewritten at each phase and before the TL's window fills. After a
compaction, the TL re-reads the brief and this file before it acts.

**How this board works.** Files under `board/` (this state, the lane files, the review records, the proposals) are
the TL's bookkeeping and are committed to `main` directly. Everything else is built on an `issue/<slug>` branch by a
worker and merged only on a fresh reviewer's PASS, or a PASS-WITH-MINORS with the minors folded in. Each verdict is
recorded under `board/reviews/`.

## Now (2026-12-18): stopped near the ceiling, waiting for the CTO

- **Spend:** 177.8M measured (ceiling 187.5M, 9.7M left). Nothing new starts until the CTO decides (`tl/20`).
- **Isolation check, both halves: PASS** on branch `issue/a2-isolation-full` (`026b657`); its fresh review is running
  and is let finish, since the Definition of Done needs it. Half 2 was run by the TL: a guard on this machine lets
  only the TL start Claude Code, as `claude -p ... --max-budget-usd`.
- **D2 (ChainSWE adapter):** its delta review is PASS-WITH-MINORS (`board/reviews/d2-chainswe-2.md`); not merged.
  Minor N1 (the process check reports none left when it cannot read process status) must be fixed before any run;
  N4 (an unverified step counts as an ordinary failure) before any score is published.
- **Not started:** D3, the dry run.

**D2's measured cost:** build 7.5M, review 2.3M, fix round 8.6M (guessed 2M), delta review 2.1M: **20.5M** against a
6M guess. A fresh agent was not enough: the fix round read a large module and its tests and ran many rounds of tests.
**The TL's own window:** 31.0M; each of its calls re-reads a long context, so its bookkeeping costs more by the hour.

## Merged

R1 first fixes `7e4aea1`; A1 machine `83d4393`; B1 survey corrected with ChainSWE and SWE-EVO `d369306`; C1
pre-registration draft `d2d9162`; C2 scripted CEO records draft `358930e`; B2 four reports `39da9cb`; the row 124
fix `6eef21f`; D1 driver core `bf4d5fb`. Every review record is under `board/reviews/`.

## The CTO's decisions in this brief

- `cto/3`: the phase A plan accepted; nothing runs inside the distribution before the OS-level half passes.
- `cto/4`: ChainSWE stays main (its wrapper is phase D's); SWE-Chain not added (later list); SWE-EVO secondary
  through a scorer adapter; phase D plans both launch shapes. Nothing more runs inside until a fresh review re-runs
  the full check. Grant raised to 125M central, 187.5M ceiling; report lines at 65M and 110M.
- `cto/5`: the limits fix applied inside, one full check, then a fresh re-review (done: PASS-WITH-MINORS).

- `cto/6`: phase C goes ahead, capped at 8M, with fresh narrow agents; at the checkpoint, phase D is re-sized from
  measured lane costs with the two launch shapes split, and a smaller scope is proposed first if it would pass the
  ceiling; no grant before that. Step 1 went to the CEO.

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

Measured at `bf4d5fb`: **144.0M** (ceiling 187.5M). Phases A to C by part: `board/reports/checkpoint-a-to-c.md`.
D1: 12.8M (build 4.1M, review 2.9M, fix round 5.8M) against an 8M guess. The TL's own window: 20.2M so far.

**D2 (measured at its review, total 157.1M):** build 7.5M, review 2.3M: 9.8M, past its 9M line (run on the CTO's
word, `cto/9`). The review FAILed it on one blocking finding (processes the agent starts run on into the next step)
and five minors (`board/reviews/d2-chainswe.md`).

**Re-guess against the ceiling's margin (30.4M left; every figure a GUESS):**

| Part | Scope | Guess |
|---|---|---|
| D2 fix round | the blocking finding and minors 2 to 5 in code; minor 6 recorded | 2M |
| D2 re-review | the fix only | 1.5M |
| D3, narrowed | the scripted CEO's user agent (unit-tested); the third arm's `CLAUDE.md`; the ATRIO arm's interface only. The ATRIO roles run headless, their resume and re-boot after compaction wait for ATRIO on Linux (ATRIO's backlog item 48) | 6M |
| Dry run | one ChainSWE task, the plain arm, the cheapest tier, `--max-budget-usd 1`; after the isolation check passes | 2M |
| The TL's window | merges, reports | 4M |
| **Total** | | **15.5M**, ending near 172.6M, about 15M under the ceiling |
