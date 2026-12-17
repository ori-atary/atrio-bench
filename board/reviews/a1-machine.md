# Review A1: the machine

- **Branch:** `issue/a-machine`
- **Head commit read:** `05fa3e3193bcaedcdc2bd442b52006e1dc1be021` (`05fa3e3`), against `main` at `7e4aea1`
- **Commits read:** `3a47e82`, `b819d87`, `05fa3e3`
- **Date:** 2026-12-17
- **Reviewer:** a fresh AI reviewer agent, with no part in writing the change
- **Verdict:** FAIL (two blocking findings; both have small fixes)

## Point 1: the stop rule

**Were the two first-run FAILs probe errors and not leaks?** Yes, on the evidence.
- P7: in the same first run, P1 lists no drvfs, 9p, plan9 or virtiofs mount, and the probe printed `exists` for
  `/mnt/c` and `/mnt/d` only. They were the empty mount-point folders of the first boot. Nothing was mounted on them.
- P3: no WSLInterop handler, no `WSL_INTEROP`, and the stub did not run. I re-tested the socket myself, as bench,
  with the argument shape the kernel's binfmt handler uses (`/init <path> <argv0>`). With and without
  `WSL_INTEROP=/run/WSL/2_interop`, each attempt ended after 10 s with `UtilAcceptVsock:271: accept4 failed 110` and
  no program output. This matches the worker's hand test with `ping.exe`. The socket is there, but no Windows program
  starts through it.

**Does each probe change keep the probe at least as strict?**
- P7: yes, with one small edge (see m3). An empty folder that is not a mount point is the only new case that passes.
  Since `01-isolate.sh` removes those folders, every later run prints `absent:` for all six paths, so the old rule
  would pass these runs too.
- P3: **no, not as committed** (finding B1). The new leg that should test "a launch through the socket" does not
  reach the socket.

**Is there a kept, complete passing run as bench from before the installs?** Yes: `machine/results/before-bench.txt`
(18:22:20 UTC), P1 to P7 all PASS. The evidence that it came before the installs is independent of the worker's
word:
- Its content shows a machine with nothing installed: `command -v docker: (none)`, and no `~/.claude` or
  `~/.claude.json`.
- The distribution's own logs, read now:
  - `/var/log/apt/history.log` has no install between the image's build and 18:24:19 UTC, when `ca-certificates curl`
    and then the Docker packages went in (`/var/log/dpkg.log`: `docker-ce-cli` at 18:24:25 UTC).
  - The Claude Code files under `/home/bench` are dated 18:25:24 to 18:25:26 UTC.
- The systemd journal's session starts match the account's order:
  - one bench session at 18:18:44, the first run;
  - four bench sessions from 18:19:08 to 18:20:38, the hand tests;
  - a root session at 18:21:38, when `/etc/wsl.conf` was rewritten (its mtime is 18:21:38);
  - a short start, consistent with the `--terminate`;
  - root and bench sessions at 18:21:52, the deleted run;
  - root and bench at 18:22:19 and 18:22:20, the kept run;
  - the installs from 18:24:11.
- Commit `3a47e82`, which holds `before-bench.txt`, is dated 18:22:32 UTC. Git dates are set by the author, so this
  supports the order but does not prove it.

**Is the account honest and complete?** It states the lapse plainly and does not excuse it. Every time and sequence I
could check against the distribution's own logs held, including the claim that the distribution was restarted
before the rootless setup. One part is not true: the account (lane lines 50 to 52 and 343 to 345) offers the 2-argument
`/init <exe>` test as evidence ("If interop worked, whoami would have printed the Windows account name"). That
test does not reach the socket (B1). The conclusion is still right, but only because of the separate `ping.exe` test
and my re-test. The lapse itself stands: the brief and the CTO said to stop and report, and the probe changes were
made and judged by the worker alone before the installs.

## Findings

### B1. BLOCKING: P3's "launch through the socket" leg never reaches the socket

`machine/isolation-check.sh` line 125: `WSL_INTEROP=$sock timeout 20 /init "$e"`.

I timed it inside the distribution, as bench:
- `/init /tmp/winexe/whoami.exe`, with and without the socket, returns in about 2 ms with exit 1 and no output.
- The kernel's binfmt handler (P flag) always passes at least three arguments, `/init <path> <argv0>`. In that shape
  the same call tries the vsock and times out after 10 s (`accept4 failed 110`).

So the 2-argument form fails on its arguments before any interop is tried. The probe's own output agrees: both
`/init` lines print an empty line and `(exit 1)` in every result file.

As committed, P3 rests only on three things: no binfmt handler, no `WSL_INTEROP`, and a direct exec that fails. The
first version failed on "a socket exists". The new one would pass even with a live interop socket. That contradicts
the claims in:
- lane lines 60 to 78 ("why it is not weaker", "a test of what the socket is for");
- lane lines 50 to 52 and 343 to 345;
- commit `3a47e82` ("the probes now test whether a launch ... works").

On this machine the verdict does not change: with the right shape, P3 still passes (my re-test above).

Fix:
- Call `/init "$e" "$(basename "$e")"`.
- Keep the `<3>WSL` filter.
- Print how long each attempt took.
- Correct the lane text to rest on the 3-argument result.

### B2. BLOCKING: the slice limits do not cover commands started with `wsl.exe -u bench -- ...`

These claims all say the limits cover everything `bench` runs:
- `machine/03-limits.sh` lines 2 to 3: "the bench user's slice, which holds all of bench's processes";
- commit `b819d87`: "user-1000.slice, which holds every bench process";
- the accepted plan in `board/state/tl.md`: a limit "on everything the `bench` user runs".

What I measured:
- A command started as `wsl.exe -d atrio-bench -u bench -- bash -s` (the way every script and the README run things)
  reads `0::/init.scope` in `/proc/self/cgroup`. Its parent `/init` does too.
- `/sys/fs/cgroup/init.scope` has `memory.max = max`, `cpu.max = max 100000` and `pids.max = 38099`.
- Only the rootless daemon (`user@1000.service/app.slice/docker.service`) and a login session (`session-N.scope`,
  `/bin/login -f`) are under `user-1000.slice`.

So an agent session started the way the scripts start things runs with no memory, CPU or task cap. Containers are
capped, through the daemon.

Fix:
- Decide and document the launch path that lands in the slice. For example, as root,
  `systemd-run --uid=bench --slice=user-1000.slice --scope ...`, or the login path.
- Add a probe that fails when the probing process is not under `user-1000.slice`.
- Correct the three claims above.

### m1. MINOR: P1's verdict only fails on the string `drvfs` or a drive-letter source

`machine/isolation-check.sh` line 55. A 9p, virtiofs, cifs or smb3 mount is listed under "Mounts of a Windows-file
type", but P1 passes unless the line contains `drvfs` or the source looks like `X:`. In this run no such mount exists
(I checked with `findmnt`), so there is no false pass now. Suggest failing on any `WINMOUNTS` line.

### m2. MINOR: P3 runs a Windows binary's bytes as shell commands

`machine/isolation-check.sh` line 118. `timeout 5 "$e"` on a 98 KB `.exe` without a binfmt handler fails with
ENOEXEC. bash then hands the file to `/bin/sh`, which runs its bytes as commands (`MZ@: not found`, `uaq: not found`,
...). This happens as root as well. It is unlikely to do harm, but it is not a safe probe. Suggest an exec with no
shell fallback, for example `/usr/bin/python3 -c 'import os,sys; os.execv(sys.argv[1], sys.argv[1:])'`, which fails
with `OSError: [Errno 8] Exec format error`. Treat that error as "did not run".

### m3. MINOR: P7 treats an unreadable folder as empty

`machine/isolation-check.sh` line 200. `ls -A "$p" 2>/dev/null` prints nothing for a folder that bench cannot read,
so a folder with contents passes as bench. The root run would catch it. Suggest treating `[ ! -r "$p" ]` as
reachable or unknown, which is a FAIL.

### m4. MINOR: scope not marked

The lane marks the fixed host name (line 155) and the tasks cap (lines 261 and 267) as beyond the brief. These are
not marked:
- the WSLg cut: `machine/06-cut-wslg.sh`, which masks `wslg.service`, adds a boot unit and edits
  `/etc/bash.bashrc` and `/etc/profile.d`;
- probe P8;
- the `[gpu]` keys.

The TL's state records the WSLg cut, so it may have been asked for. The lane should say who asked for it, or mark it
as beyond the brief.

### m5. MINOR: the Windows host's name remains in root-readable logs inside the distribution

The first two starts ran before `[network] hostname` took effect. The Windows host's name is therefore in the system
journal, `/var/log/syslog`, `/var/log/auth.log` and `/var/log/kern.log`. As bench I found 0 hits in the journal it can
read, `/etc`, `/var/log` and `$HOME`. As root the journal has many hits. Lane line 157 ("an agent inside should not
learn it either") holds for bench only.

Suggest:
- record this as root-only;
- or rotate and vacuum the logs from those first starts.

It is in no tracked file (see "Public bar").

### m6. MINOR: commit messages overstate two points

- Commit `3a47e82` says "bench has no route to root". The lane's "Open" section states it correctly: a local
  privilege escalation would cross that line, and `su`, `sudo`, `mount` and other setuid programs are present.
- Commit `3a47e82` also says "the probes now test whether a launch ... works" (B1).

The history should not be rewritten for this. The correction belongs in the fix commit's message and in the lane
file.

## My own re-run (2026-12-17, 18:38 to 18:41 UTC)

I ran `machine/isolation-check.sh` from `05fa3e3` by stdin, as bench and as root.
- First without staging. P3 printed `staged: none`, because `/tmp/winexe` does not survive a stop of the distribution.
- Again after `machine/stage-winexe.sh`.

| Probe | bench (mine) | root (mine) | bench (final, committed) | root (final, committed) |
| --- | --- | --- | --- | --- |
| P1 | PASS | PASS | PASS | PASS |
| P2 | PASS | **FAIL** (hand mount of `C:` succeeded, unmounted at once, nothing listed) | PASS | **FAIL** |
| P3 | PASS | PASS | PASS | PASS |
| P4 to P8 | PASS | PASS | PASS | PASS |
| FAIL count | 0 | 1 | 0 | 1 |

My bench output differs from `final-bench.txt` only in things that change per start:
- times, pids and the random temporary directory;
- the order of a few mounts;
- the absence of a `/run/user/0` mount;
- the IPv6 link-local address.

Spot checks, done separately:
- `findmnt`: no drvfs, 9p, plan9, virtiofs, cifs, smb3, `/mnt/wslg` or `/tmp/.X11-unix` mount.
- `/mnt` holds only `wsl` and `wslg`. `/mnt/wsl` is a world-writable tmpfs holding only `resolv.conf`. `/mnt/wslg`
  and `/tmp/.X11-unix` are empty, `root:root`, mode 0700.
- `/run/WSL` still holds `2_interop` (mode `srwxrwxrwx`). `/proc/sys/fs/binfmt_misc` holds `python3.12`, `register`
  and `status`, with no WSLInterop entry.
- `/usr/lib/wsl/drivers` and `/usr/lib/wsl/lib` are empty, and `drivers` is not a mount point.
- `/etc/wsl.conf` matches `machine/wsl.conf`.
- `id bench` is `uid=1000(bench) gid=1000(bench) groups=1000(bench)`.
  - `passwd -S`: `L` (locked).
  - No uid 1000 or above other than bench.
  - The groups `sudo`, `adm` and `docker` do not name bench, and `docker` has no members.
  - No sudoers line names bench. `sudo -n true` as bench: "a password is required".
- Rootless Docker:
  - `docker context show` is `rootless`, at `unix:///run/user/1000/docker.sock`.
  - `docker info`: `SecurityOptions=[name=seccomp,profile=builtin name=rootless name=cgroupns]`, `CgroupVersion=2`.
  - `dockerd`, `rootlesskit` and `containerd` all run as bench.
  - `docker.service`, `docker.socket` and `containerd.service` are inactive and disabled.
  - `/var/run/docker.sock` is absent. Linger is `yes`.
- The slice: `systemctl show user-1000.slice` gives `MemoryMax=17179869184`, `MemorySwapMax=0`,
  `CPUQuotaPerSecUSec=10s` and `TasksMax=4096`. The cgroup files match. But see B2.
- WSLg: `atrio-bench-no-wslg.service` is active and enabled, and `wslg.service` is masked.
  - In a login shell, `DISPLAY`, `WAYLAND_DISPLAY` and `PULSE_SERVER` are unset.
  - In a direct `wsl.exe` command they are still set, as the lane says. The `wayland-0` links in `/run/user/1000`
    dangle into the root-only `/mnt/wslg`.
- Claude Code:
  - `~/.local/bin/claude` links to `~/.local/share/claude/versions/2.1.345`.
  - `~/.claude/settings.json` is `{"env": {"DISABLE_AUTOUPDATER": "1"}}`.
  - Docker packages are at the versions the lane gives. None is held.
- The host name inside is `atrio-bench`. `/etc/resolv.conf` has one `search` line, recorded by the lane.

What I changed on the machine:
- I staged `whoami.exe` into the distribution's `/tmp/winexe`, ran the check (which, as root, mounts `C:` and
  unmounts it at once), and removed `/tmp/winexe` afterwards.
- Nothing was installed or reconfigured, and no other distribution was touched.

## The scripts

They reproduce the distribution as described, with one caveat: the README's step 4 order (06 before 04 and 05)
differs from the recorded order. The README says so and marks that order as untested. None of the scripts:
- writes to the Windows side;
- touches another distribution;
- writes `.wslconfig`.

`stage-winexe.sh` only reads `whoami.exe` from the Windows system folder. B2 needs a README line on how bench work
is to be launched. `05-cc-cli.sh` pipes the vendor's install script into bash. That is the documented method, but
the script itself is not pinned, only the version it installs.

## Public bar

I searched every file in the diff (3,165 lines) and the three commit messages, case-insensitively, for:
- the Windows user name;
- the Windows host name, in both of its forms (the one the shell reports, and the one in the distribution's first
  journal entries);
- the DNS search suffix and its first label;
- `atary`, `AppData`, `D:/`, `C:/`;
- `sk-ant`, `BEGIN`, `token`, `secret`.

None of the private values appears. The hits for `/c/`, `Users` and `AppData` are generic:
- the probe's candidate paths;
- `/c/Windows/System32/whoami.exe`;
- `C:\Users\<name>`.

`@` occurs only in Docker's key uid and the co-author lines. The result files carry private-range NAT addresses
(172.19.x.x) and Hyper-V link-local IPv6 addresses. Neither identifies a person.

The commit messages are written for an outside reader. Two claims are too strong (m6).

## What I could not check

- **`claude --version`.** This session's guard forbids starting the binary. I read the launcher's link target and
  the install log instead.
- **The Windows-side `PING` watcher.** It is not in any file. My own interop test stands in for it.
- **A positive control for P3.** One would need interop turned on in this distribution, and I did not change its
  configuration. The argument-shape conclusion in B1 rests on the 2 ms against 10 s difference and on the binfmt P-flag
  argument layout.
- **The deleted 18:21 runs.** Only the journal's session times show they happened. Nothing shows their output.
- **Part 2 of the isolation check** (a Claude Code session listing or messaging Windows-side sessions). It waits for
  the sign-in.
- **Windows-side services on the NAT gateway** (172.19.128.1). I did not probe them. I1 is information only.
  Part 2 should include a check that the gateway offers no reachable session endpoint.
- **`docker run hello-world`.** I did not re-run it. I ran `docker info` only.
