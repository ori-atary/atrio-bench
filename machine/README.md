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

# 5b. The environment the runs use: pinned packages installed or checked and held, the
#     scorer's venv, each benchmark's data fetched and checked against its published hash,
#     the isolation check (step 3) again. Re-runnable; --check changes nothing except a
#     transient whoami.exe in /tmp, staged and removed.
#     Result: machine/results/env-<UTC timestamp>.tsv. See "The environment script" below.
bash machine/env.sh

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

## The environment script

`env.sh` (lane P1) runs `env-root.sh` as root and `env-bench.sh` as bench, both fed by stdin with
`env.pins` prepended, then `stage-winexe.sh` and `isolation-check.sh` as bench and as root. It changes
the machine in these ways, and in no other:

- **Root:** installs `python3.12-venv` at its pinned version, only if absent and only if the archive
  still offers that version. On the recorded machine this also moved `python3.12` and its libraries
  from 3.12.3-1ubuntu0.16 to 3.12.3-1ubuntu0.19, and upgraded `libexpat1`, `python3-setuptools` and
  `python3-pkg-resources` as dependencies (seen: `apt-get -s install`). Files in `results/` written
  before this lane record the earlier 3.12.3-1ubuntu0.16; they are records of that time, not of the
  current machine.
- **Root: every pinned package is held** (`apt-mark hold`): the Docker packages and the Ubuntu ones
  in `env.pins` (git, curl, python3, python3.12 and its libraries, python3.12-venv, and the pip and
  setuptools wheels a venv is built from). unattended-upgrades stays on, so security updates still reach
  every other package; a held package moves only when its pin is changed by hand. A version that does
  not match its pin is reported FAIL; the script never installs a superseded version to fix it.
- **Bench:** `~/data/` (mode 700: gold patches and hidden tests; never mounted into a task container)
  with ChainSWE's four parquet files and SWE-EVO's arrow file, each kept only if its sha256 equals the
  Hugging Face hub's published LFS hash; the scorer's repository at its commit in `~/src/SWE-Edit`; the
  scorer's venv in `~/venvs/scorer`, installed with `pip --require-hashes` from `env-requirements.lock`;
  the pinned shellcheck binary (for the test only, checksum-verified) in `~/scratch/`; logs in `~/env-logs/`.
- **/tmp:** `whoami.exe` staged for probe P3 if absent, and removed after the check (nothing left behind).

ICAE-Bench's data is not fetched (its licence goes to the CEO, and its gated bundle needs lane L7's
layout); only each Zenodo record's published md5 is recorded and re-read. Root's P2 FAIL in the isolation
check is the recorded residual risk (`board/lanes/a2-isolation-full.md`): the result shows it as FAIL,
marked EXPECTED, and the exit code leaves it out.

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
| `env.sh` | the environment script (run on the host): runs the parts below and the isolation check; writes `results/env-<UTC>.tsv`; `--check` changes nothing except a transient whoami.exe in /tmp, staged and removed |
| `env-root.sh` | its root part: installs `python3.12-venv` (pinned), checks every pinned package's version, `apt-mark hold` on each |
| `env-bench.sh` | its bench part: versions, the scorer's venv, the data and their hashes, the scorer's repository, caps readout, key counts |
| `env.pins` | every pin `env.sh` uses, each with its source |
| `env-requirements.lock` | the scorer's Python packages, every transitive one, each with every published file hash |
| `results/` | the output of each run, as recorded |
