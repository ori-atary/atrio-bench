# machine: the benchmark's Linux machine

The benchmark runs inside a WSL2 distribution named `atrio-bench` (Ubuntu 24.04 LTS) on a
Windows 11 host. The distribution is cut off from the Windows side: no Windows drive is
mounted, Windows programs cannot be launched, no Windows PATH, no GPU para-virtualisation.
WSLg, the bridge that carries GUI, audio and clipboard to the Windows desktop, is cut off by a
boot unit. The benchmark user `bench` has no sudo. Docker runs rootless as `bench`. The
`bench` user's slice is capped in memory, swap, CPU and tasks.

## Rebuild

Run from the repository root in Git Bash on the Windows host. Git Bash rewrites Linux
paths given to `wsl.exe`, hence `MSYS_NO_PATHCONV=1`; `wsl.exe` output contains NUL bytes,
hence `tr -d '\0'`. The scripts are fed by stdin because no Windows drive is mounted
inside.

```bash
export MSYS_NO_PATHCONV=1
D=atrio-bench

# 1. The distribution (WSL 2.6.3). No administrator rights were asked.
wsl.exe --install Ubuntu-24.04 --name $D --no-launch

# 2. Isolation config only; nothing installed yet. Then restart the distribution.
cat machine/wsl.conf      | wsl.exe -d $D -u root -- tee /etc/wsl.conf >/dev/null
cat machine/01-isolate.sh | wsl.exe -d $D -u root -- bash -s
wsl.exe --terminate $D

# 3. The isolation check, as bench and as root. stage-winexe.sh first copies the
#    Windows program whoami.exe into the distribution's /tmp/winexe, so probe P3
#    can try to launch a real Windows program.
bash machine/stage-winexe.sh
cat machine/isolation-check.sh | wsl.exe -d $D -u bench -- bash -s | tr -d '\0'
cat machine/isolation-check.sh | wsl.exe -d $D -u root  -- bash -s | tr -d '\0'
#    Go on only if every probe passes as bench.

# 4. Docker Engine (rootless), the limits, WSLg cut off, Claude Code (pinned, no auto-update).
cat machine/02-docker-root.sh     | wsl.exe -d $D -u root  -- bash -s
cat machine/03-limits.sh          | wsl.exe -d $D -u root  -- bash -s
cat machine/06-cut-wslg.sh        | wsl.exe -d $D -u root  -- bash -s
wsl.exe --terminate $D
cat machine/04-docker-rootless.sh | wsl.exe -d $D -u bench -- bash -s
cat machine/05-cc-cli.sh          | wsl.exe -d $D -u bench -- bash -s

#    (On the recorded machine 06-cut-wslg.sh ran last, after 05, followed by another
#    --terminate; this order is untested but the boot unit does not touch Docker.)

# 4b. Review fix B2: bench's commands into the capped slice. Then check that the caps bite.
cat machine/07-review-fixes.sh    | wsl.exe -d $D -u root  -- bash -s
wsl.exe --terminate $D
cat machine/verify-caps.sh        | wsl.exe -d $D -u bench -- bash -s

# 5. The isolation check again, as bench and as root (step 3's commands).

# 6. Only after the lane is accepted (NOT YET RUN on the recorded machine): clear the
#    Windows host's name from the root-only logs of the first two starts.
cat machine/08-clear-host-from-logs.sh | wsl.exe -d $D -u root -- bash -s
```

The limits in `03-limits.sh` were chosen for a VM with 20 logical processors and about
31 GiB of memory. On another host, read `nproc` and `free -g` inside the distribution and
set about half of each. Swap for the slice is 0 on any host.

The first default start of the distribution, `wsl.exe -d atrio-bench` with no `-u`, runs
Ubuntu's first-run setup, `/usr/lib/wsl/wsl-setup`. With `bench` already present and interop
off, it creates no user and starts nothing on Windows. It does create
`/etc/cloud/cloud-init.disabled`, which turns cloud-init off at every later start, and it
touches `/etc/wsl.conf` without changing it.

The limits apply only to processes under `user-1000.slice`. Without `07-review-fixes.sh`, a
command started as `wsl.exe -u bench -- ...` runs in `/init.scope` and is not capped. With it,
bench's login shell moves itself into the slice, and a sweeper moves anything else.

## Files

| File | What it does |
| --- | --- |
| `wsl.conf` | `/etc/wsl.conf`: automount, fstab, interop, Windows PATH and GPU off; host name; systemd; default user |
| `01-isolate.sh` | creates `bench` (uid 1000, no sudo, no privileged group, locked password); removes empty `/mnt/<letter>` folders |
| `isolation-check.sh` | probes P1 to P9 with PASS/FAIL (P9 SKIP as root), and I1 for information; exit code = number of FAILs; P3 needs `stage-winexe.sh` first |
| `stage-winexe.sh` | copies `whoami.exe` into the distribution for probe P3 |
| `02-docker-root.sh` | Docker's apt repository, Docker Engine and its rootless extras; rootful daemon disabled; linger for `bench` |
| `03-limits.sh` | systemd drop-in for `user-1000.slice`: `MemoryMax`, `MemorySwapMax`, `CPUQuota`, `TasksMax` |
| `06-cut-wslg.sh` | boot unit `atrio-bench-no-wslg.service`: unmounts `/mnt/wslg`, `/tmp/.X11-unix` and the WSLg bind on `/run/user`; masks `wslg.service`; unsets `DISPLAY`, `WAYLAND_DISPLAY`, `PULSE_SERVER` in shells |
| `04-docker-rootless.sh` | rootless Docker for `bench`; `docker info`; `docker run --rm hello-world` |
| `07-review-fixes.sh` | (applied) bench's login shell re-enters `user-1000.slice` via `systemd-run --user --scope`; a root sweeper moves bench processes out of `/init.scope`; verification steps in its header |
| `verify-caps.sh` | as bench: checks that the memory, CPU and task caps bite on the calling process |
| `08-clear-host-from-logs.sh` | (not yet run; only after the lane is accepted) clears the Windows host's name from root-only logs |
| `05-cc-cli.sh` | Claude Code by the native installer at a pinned version; `DISABLE_AUTOUPDATER=1`; `--version` only |
| `results/` | the output of each run, as recorded |
