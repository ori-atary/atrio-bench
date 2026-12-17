# Bench TL state

Brief `atrio-20261217-9` (the benchmark's ground), with scope `/cto/2`. The brief lives in the ATRIO repository
(`board/briefs/atrio-20261217-9.md`); the accepted design is ATRIO's consult `atrio-20261217-2`, parts 1 and 3 to 7.
This file is the bench TL's board. It is rewritten at each phase and before the TL's window fills.

**How this board works.** Files under `board/` (this state, the lane files, the review records) are the TL's
bookkeeping and are committed to `main` directly. Everything else (the licence, the README, research, scripts, the
driver) is built on an `issue/<slug>` branch by a worker and merged only on a fresh reviewer's PASS, or a
PASS-WITH-MINORS with the minors folded in. Each verdict is recorded under `board/reviews/`.

## Now (2026-12-17, evening)

Phase A's machine is built and under review; the first half of its isolation check passed as the `bench` user on its
final run. Phase B's lanes are starting on the survey review's findings. Nothing in this repository is a result.

## Lanes

| Lane | Branch | What | State |
|---|---|---|---|
| R1 first fixes | `issue/first-fixes` | An Apache-2.0 `LICENSE`; a short README | merged `7e4aea1` on PASS-WITH-MINORS (`board/reviews/r1-first-fixes.md`) |
| A1 machine | `issue/a-machine` | The WSL2 distribution and the first half of the isolation check | head `05fa3e3`, under review |
| B0 survey review | (a review) | A fresh reviewer checked `research/benchmarks.md` against its sources | done: FAIL as it stands (`board/reviews/b0-duet-survey.md`); proposals to the CTO in `board/proposals/b0-design-proposals.md` |
| B1 survey and two reports | `issue/b1-survey-chainswe-sweevo` | Correct the survey in the open; report files for ChainSWE and SWE-EVO | starting |
| B2 four reports | `issue/b2-reports` | Report files for Multi-step SWE and ICAE-Bench; the methods of CompactionBench and RigorBench | starting |

Phase C (the drafts) follows B. The checkpoint report to the CTO comes after A to C; phase D waits for the CTO's word.

## Lane A1: what the TL records now

- **The stop rule was broken once.** The lane's first isolation-check run failed two probes as `bench`. The worker
  judged both to be probe errors, not leaks, fixed the probes, and went on to install Docker and Claude Code, where
  the brief and the CTO (`atrio-20261217-9/cto/3`) said to stop and report. The lane file states this with its raw
  evidence. The reviewer is asked to judge whether those were truly probe errors and whether the changed probes are
  as strict as before. Future lane briefs say: on a failed check, stop; a fix to a probe is reported before anything
  is installed.
- **Root can still mount a Windows drive by hand** inside the distribution. The `bench` user cannot (no `sudo`,
  rootless Docker, the user-namespace mount refused). This stays recorded as a residual risk.
- **WSLg** (WSL's graphics and audio bridge to the Windows desktop) is cut inside the distribution by a boot unit, so
  no machine-wide `.wslconfig` change is needed. The clipboard was not tested on its own.

## Phase A plan

**The distribution.** Ubuntu 24.04 LTS, installed as a separate WSL2 distribution named `atrio-bench`. No other
distribution on the machine is touched. Its `/etc/wsl.conf`:
- the Windows drives are not mounted (`[automount] enabled=false`, `mountFsTab=false`);
- Windows interop is off, and the Windows `PATH` is not appended (`[interop] enabled=false`, `appendWindowsPath=false`);
- its own Linux user, `bench`, is the default user, with no `sudo`;
- systemd is on, for Docker.

**Limits.** WSL2's memory and CPU limits in `.wslconfig` apply to the whole WSL virtual machine, so to every
distribution on the machine, not to this one alone. So the limits are set inside the distribution instead: a systemd
cgroup limit (memory and CPU) on everything the `bench` user runs, and a per-container limit on every task container.
A machine-wide `.wslconfig` cap is offered to the CEO as an option, not required.

**Docker Engine** from Docker's own apt repository, in **rootless mode** for `bench`. Rootful Docker would make
membership of the `docker` group equal to root, and root inside a WSL2 distribution may still be able to mount a
Windows drive by hand even with automount off. The lane tests that, and says what it found.

**Claude Code** at one pinned version, with its auto-updater off. The version is recorded in the lane file.

**The isolation check runs before anything else runs inside.** It passes only if all of these hold:
1. *(OS level, run now as `bench`.)* No Windows drive is mounted; mounting one fails; a Windows program cannot be
   started; no Docker Desktop socket or Windows path is reachable. The same probes are run as root and reported
   separately, since the `bench` user cannot become root.
2. *(Claude Code level, needs the CEO's sign-in, step 1 below.)* A Claude Code session inside the distribution lists
   no session of the Windows side, and its message to a named Windows-side probe session fails, and that probe
   receives nothing. Reason to expect a pass (observed on this machine, one reading): on Windows, Claude Code finds
   local sessions through a registry folder in the Windows user's Claude configuration and messages them over Windows
   named pipes. A distribution with no drives and no interop reaches neither. That is why it is checked, not assumed.

The evidence goes in `board/lanes/a-machine.md`. If any part fails, phase A stops and the TL reports.

## Steps only the CEO can take (batched; the CTO brings them to the CEO)

1. **The benchmark's own sign-in inside the distribution,** with its own spend limit. Needed for part 2 of the
   isolation check, and later for phase D's dry run. Exact step, once lane A1 reports the distribution ready:
   - in the Anthropic Console, create a workspace for the benchmark alone and set its spend limit there;
   - open a terminal, run `wsl -d atrio-bench`, run `claude`, choose the Console account sign-in, and sign in to
     that workspace.
   The credential then lives only in Claude Code's own store inside the distribution. It is never written to a file
   of this repository, a message or a log by the TL or its agents.
2. **An administrator prompt:** none expected. A distribution is installed per user. If the install asks for
   elevation, the TL sends that exact step.
3. **Optional, the CEO's choice:** a machine-wide WSL memory and CPU cap in the user's `.wslconfig`. It would also
   limit every other WSL distribution on the machine, so it is not recommended; the limits above are inside the
   distribution.
4. **Run nights (a proposal, needed before the smoke run, not now):** on a run night the machine must not sleep or
   restart for updates. Proposed: set "sleep when plugged in" to Never for that night, pause Windows Update for one
   week before it, and set active hours to cover the run. The TL will write the exact steps before the first run.
5. **For the CEO's information:** the repository's first commit, made on GitHub's website, carries the owner's
   personal email address in its metadata. Commits from the TL's side use a GitHub noreply address. GitHub's setting
   "Keep my email addresses private" covers future web commits. Rewriting the first commit would change the
   repository's history; it is the CEO's call, and not recommended.

## Spend

Measured at each merge, in tokens, every call with cache reads included. Lines to the CTO past 50M and past 90M.

Measured 2026-12-17 at the B0 record (`fce48c1`), from the session transcripts of the TL and each agent. Agents
still running are counted to that moment.

| Part | Central | Measured | Note |
|---|---|---|---|
| A | 10M | 14.1M | the machine lane 12.1M (two rounds); its review 2.0M so far |
| First fixes (`/cto/2`) | not in the brief's parts | 1.3M | the lane and its review |
| B | 10M | 15.8M | the survey's review alone, 126 claims checked at their sources |
| C | 5M | 0 | |
| D | 70M | 0 | |
| The TL's own window | spread over the parts | 3.5M | |
| **Total** | **95M** | **34.7M** | ceiling 142.5M |

**Forecast (a guess):** phase B's two lanes and their reviews about 12M more, phase C about 6M, and the TL's window
about 3M more, so A to C (with the first fixes) at about 55M against 25M central. Phase D's 70M would then take the
total to about 125M: past the 95M central, inside the 142.5M ceiling. The phase A and B overruns come from agents that read many sources in one long context; the B lanes are
scoped to build on the review's checked facts and not re-check them.
