# Bench TL state

Brief `atrio-20261217-9` (the benchmark's ground), with scope `/cto/2`. The brief lives in the ATRIO repository
(`board/briefs/atrio-20261217-9.md`); the accepted design is ATRIO's consult `atrio-20261217-2`, parts 1 and 3 to 7.
This file is the bench TL's board. It is rewritten at each phase and before the TL's window fills.

**How this board works.** Files under `board/` (this state, the lane files, the review records) are the TL's
bookkeeping and are committed to `main` directly. Everything else (the licence, the README, research, scripts, the
driver) is built on an `issue/<slug>` branch by a worker and merged only on a fresh reviewer's PASS, or a
PASS-WITH-MINORS with the minors folded in. Each verdict is recorded under `board/reviews/`.

## Now (2026-12-17)

Phase A, and the repository's first fixes, are starting. Nothing has run in the benchmark's machine yet. Nothing in
this repository is a result.

## Lanes

| Lane | Branch | What | State |
|---|---|---|---|
| A1 machine | `issue/a-machine` | The WSL2 distribution and the first half of the isolation check | starting |
| R1 first fixes | `issue/first-fixes` | An Apache-2.0 `LICENSE`; a short README | starting |
| B0 survey review | (a review, no branch) | A fresh reviewer checks `research/benchmarks.md` against its sources | starting |

Phase B's own lane (fixing and filling in the survey) starts on B0's findings. Phase C (the drafts) follows. The
checkpoint report to the CTO comes after A to C; phase D waits for the CTO's word.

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

| Part | Central | Measured |
|---|---|---|
| A | 10M | not yet measured |
| B | 10M | not yet measured |
| C | 5M | not yet measured |
| D | 70M | not yet measured |
