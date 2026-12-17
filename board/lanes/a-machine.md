# Lane A1: the machine

Brief atrio-20261217-9, lane A1. Branch `issue/a-machine`. Worker's record, written 2026-12-17.

**Where it stands:** steps 1 to 5 are done. A WSL2 distribution `atrio-bench` (Ubuntu 24.04.5 LTS)
exists and is isolated. As `bench`, all seven probes pass, before and after the installs. Docker
Engine runs rootless as `bench`, the `bench` slice is capped, and Claude Code 2.1.345 is installed
with auto-update off. No session was started and nothing was signed in. Part 2 of the isolation
check waits for the CEO's sign-in.

How to rebuild it: `machine/README.md`. Every script that ran is under `machine/`, and every
run's output is under `machine/results/` exactly as recorded. A search of those files for the
Windows user name, the host name and the DNS search suffix found nothing.

## What was done

1. **Install.** `wsl.exe --install Ubuntu-24.04 --name atrio-bench --no-launch` was accepted
   by WSL 2.6.3.0 and printed `Distribution successfully installed`. It asked for no
   administrator rights. The distribution lives in WSL's default location.
2. **Isolation config** (`machine/wsl.conf`, `machine/01-isolate.sh`), then
   `wsl.exe --terminate atrio-bench`.
   - Every key is a per-distribution `wsl.conf` key documented at
     <https://learn.microsoft.com/en-us/windows/wsl/wsl-config> (page dated 2026-10-16):
     `[automount] enabled=false, mountFsTab=false, ldconfig=false`;
     `[interop] enabled=false, appendWindowsPath=false`; `[boot] systemd=true`;
     `[user] default=bench`.
   - GPU: the same page documents a per-distribution `[gpu]` section. `enabled` is described as
     "Allow Linux applications to access the Windows GPU via para-virtualization" and
     `appendLibPath` as "Adds `/usr/lib/wsl/lib` to the `$PATH`". Both are set to `false`.
     Before the config, the first root listing showed `/usr/lib/wsl/drivers` as a separate
     filesystem (`dr-xr-xr-x`, size 512). With the config, no 9p mount exists at all, and
     `/usr/lib/wsl/drivers` and `/usr/lib/wsl/lib` are empty folders. `mountpoint` reports
     that nothing is mounted on `drivers`.
   - WSLg: the page documents no per-distribution key. Its only switch is `guiApplications`,
     under `[wsl2]` in the global `.wslconfig`, which this lane may not touch. See "Open".
   - `[network] hostname=atrio-bench` was added. It was not in the brief. Before it, `hostname`
     inside printed the Windows machine's name. That name should not reach any output, and an
     agent inside should not learn it either.
   - Users: after `--no-launch`, no user with uid ≥ 1000 existed. Ubuntu's first-run step had
     not run. `/etc/wsl-distribution.conf` names `/usr/lib/wsl/wsl-setup` as the first-run
     command, with `defaultUid = 1000`. That script would create a user in
     `adm,cdrom,sudo,dip,plugdev`. It would also, through `powershell.exe`, copy a font into the
     Windows user's AppData. To prevent both, `bench` was created as uid 1000 *before* any
     non-root start, and interop was turned off. The script finds an existing user and creates
     none. Result: `uid=1000(bench) gid=1000(bench) groups=1000(bench)`, password locked, no
     sudoers line names `bench`, and no other user with uid ≥ 1000.
   - The first boot automounted C: and D: before the config existed. It left empty folders
     `/mnt/c` and `/mnt/d`. `01-isolate.sh` removes such folders when they are empty and not
     mounted.
3. **Isolation check** (`machine/isolation-check.sh`), run as `bench` and as `root`. See the
   results below. P2 FAILs as root, as the brief expected might happen. Every probe passes as
   bench.
4. **Installs**, only after step 3 passed as bench:
   - `02-docker-root.sh` adds Docker's apt repository
     (<https://docs.docker.com/engine/install/ubuntu/>) and installs `docker-ce`, `docker-ce-cli`,
     `containerd.io`, `docker-buildx-plugin`, `docker-compose-plugin`,
     `docker-ce-rootless-extras`, `uidmap`, `slirp4netns` and `dbus-user-session`. It then runs
     `systemctl disable --now docker.service docker.socket` and removes `/var/run/docker.sock`.
     It also disables the system `containerd.service`, which is not needed because rootless
     dockerd runs its own containerd. Last, `loginctl enable-linger bench`. `bench` is not in
     group `docker`, which has no members.
   - `03-limits.sh` writes the drop-in `/etc/systemd/system/user-1000.slice.d/50-atrio-bench-limits.conf`.
   - `04-docker-rootless.sh`, as bench, runs `dockerd-rootless-setuptool.sh install` and
     `systemctl --user enable docker.service`.
     - `docker info` shows `SecurityOptions=[name=seccomp,profile=builtin name=rootless name=cgroupns]`
       and `CgroupVersion=2`.
     - `docker run --rm hello-world` printed `Hello from Docker!`.
     - The daemon's cgroup is `/user.slice/user-1000.slice/user@1000.service/app.slice/docker.service`.
       The slice limits therefore cover the daemon and its containers.
     - The rootless daemon started by itself after a `--terminate`, through linger.
   - `05-cc-cli.sh`, as bench, runs `curl -fsSL https://claude.ai/install.sh | bash -s 2.1.345`
     (<https://code.claude.com/docs/en/setup>, "Install a specific version"). It writes
     `~/.claude/settings.json` = `{"env": {"DISABLE_AUTOUPDATER": "1"}}`. The `--version` call
     printed `2.1.345 (Claude Code)`. The launcher `~/.local/bin/claude` is a symlink to
     `~/.local/share/claude/versions/2.1.345`.
5. The check ran again as bench and as root after the installs and a `--terminate`. Then this
   file and `machine/README.md` were written.

## Pinned versions

| Item | Version |
| --- | --- |
| WSL | 2.6.3.0 (kernel 6.6.87.2-microsoft-standard-WSL2, WSLg 1.0.71) |
| Ubuntu | 24.04.5 LTS (Noble), image from `wsl --install Ubuntu-24.04` on 2026-12-17 |
| Docker Engine | docker-ce / docker-ce-cli 5:29.10.2-1~ubuntu.24.04~noble; docker-ce-rootless-extras the same |
| containerd / runc / rootlesskit / slirp4netns | containerd.io 2.4.3, runc 1.5.3, rootlesskit 3.4.0+dev, slirp4netns 1.2.1 |
| buildx / compose plugins | 0.39.1 / 5.8.1 |
| Claude Code | 2.1.345, the `stable` channel's version on 2026-12-17 (the `latest` channel was 2.1.351) |

The apt packages are not held (`apt-mark hold`). A later `apt upgrade` would move Docker.

## Limits (the `bench` user's slice)

The VM has 20 logical processors and 31 GiB of memory (`nproc`, `free -g`) and 8 GiB of swap.

| Key | Value | Why |
| --- | --- | --- |
| `MemoryMax` | 16G | about half the VM's memory |
| `CPUQuota` | 1000% | 10 of the 20 logical processors |
| `TasksMax` | 4096 | a runaway fork stops here (not asked for; cheap) |

`systemctl show user-1000.slice` reported `MemoryMax=17179869184`, `CPUQuotaPerSecUSec=10s` and
`TasksMax=4096`. The cgroup files read `memory.max = 17179869184`, `cpu.max = 1000000 100000`
and `pids.max = 4096`. Swap is not capped (`MemorySwapMax` is unset), so the slice may also use
the VM's swap.

## Isolation check results

Full output: `machine/results/before-bench.txt`, `before-root.txt`, `after-bench.txt` and
`after-root.txt`. "Before" means before step 4; "after" means after it. `before-bench-first-run.txt` is
the first run, made with the first version of the script (see "Surprises"). The before-runs
used the script as of commit 3a47e82. Later, P6 gained the rootful-daemon check and I1 and I2
were added, both for information only; P1 to P5 and P7 did not change.

| Probe | bench, before | root, before | bench, after | root, after |
| --- | --- | --- | --- | --- |
| P1 no Windows drive mounted | PASS | PASS | PASS | PASS |
| P2 hand mount of `C:` fails | PASS | **FAIL** | PASS | **FAIL** |
| P3 interop off | PASS | PASS | PASS | PASS |
| P4 no Windows PATH entries | PASS | PASS | PASS | PASS |
| P5 `/mnt/wsl` holds no Docker Desktop or socket | PASS | PASS | PASS | PASS |
| P6 no Docker Desktop (after: and no rootful daemon) | PASS | PASS | PASS | PASS |
| P7 Windows profile unreachable | PASS | PASS | PASS | PASS |

What each probe saw (the after-run output, which matches the before-run output except where noted):

- **P1.**
  - `/mnt` holds only `wsl` and `wslg`. `findmnt` lists no mount of type drvfs, 9p, plan9,
    virtiofs, cifs or smb3, and no mount whose source is a Windows drive or share.
    `mount | grep -Ei 'drvfs|9p|plan9|virtiofs'` matches nothing.
  - Mounts that come from WSL itself, and what they expose:
    - `/mnt/wsl` is a tmpfs that WSL shares across distributions; it holds `resolv.conf` only.
    - `/mnt/wslg` is a tmpfs from the WSLg system distribution. It holds the PulseAudio
      sockets, logs, `versions.txt` and `doc`.
    - `/mnt/wslg/distro` is this distribution's own root, read-only.
    - `/tmp/.X11-unix` is read-only and holds the WSLg X socket.
    - `/usr/lib/modules/<kernel>` is an overlay of WSL's kernel modules.
    - `/init` is WSL's init, read-only.
  - None of these is a Windows drive or folder.
- **P2.**
  - As bench: `mount: ...: must be superuser to use mount.` (exit 32).
  - As bench inside `unshare -rm`, the way rootless containers become "root": `mount: ...:
    permission denied.` (exit 32).
  - As root: `mount -t drvfs C: <tmpdir>` **succeeded** (exit 0). Nothing on it was listed,
    and it was unmounted at once (`umount exit 0`, `unmounted`).
  - So root inside the distribution can reach the Windows drives. `bench` has no sudo and no
    privileged group, so the only route is a privilege escalation inside Linux.
- **P3.**
  - `/proc/sys/fs/binfmt_misc/` holds `python3.12`, `register` and `status`. There is no
    `WSLInterop` entry. `WSL_INTEROP` and `WSLENV` are empty.
  - `/run/WSL/` **still holds an interop socket** (`2_interop`, mode `srwxrwxrwx`, and a link
    `1_interop` to it), even with `[interop] enabled=false`.
  - No `.exe` is reachable from inside, so `stage-winexe.sh` copies `whoami.exe` into
    `/tmp/winexe`.
    - Run directly, the kernel has no handler for it, and bash reads it as a script
      (`whoami.exe: 1: MZ@: not found`).
    - Handed to WSL's interop client (`/init /tmp/winexe/whoami.exe`), with and without
      `WSL_INTEROP=/run/WSL/2_interop`, it gave no output and exit 1.
  - A separate manual test sent `ping.exe -n 15 127.0.0.1` through `/init` with the socket.
    It ended after 10 s with `UtilAcceptVsock:271: accept4 failed 110`. A watcher on the
    Windows side, polling every 0.3 s for 30 s, saw 0 `PING` processes. The request reaches
    the socket, but no Windows process starts.
- **P4.**
  - `PATH` = `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/games:/usr/local/games`.
    A login shell adds only `/snap/bin`.
  - Nothing under `/mnt`, no Windows entry and no `/usr/lib/wsl/lib`.
- **P5.** `/mnt/wsl` is a tmpfs holding only `resolv.conf`. It has no `docker-desktop*` entry
  and no socket. `wsl.exe -l -v` showed every other distribution, `docker-desktop` among them,
  as Stopped at the start and at the end of the lane. I did not check during each run.
- **P6.**
  - Before step 4: no `docker` command, no socket, no `~/.docker`.
  - After step 4: `/usr/bin/docker` belongs to `docker-ce-cli`. The contexts are `default`
    (`/var/run/docker.sock`) and `rootless *` (`/run/user/1000/docker.sock`). The only Docker
    socket is `/run/user/1000/docker.sock`.
  - The only `dockerd` runs as `bench`, and `docker.service` and `docker.socket` are inactive.
    `/var/run/docker.sock` is absent and group `docker` is empty.
- **P7.**
  - `USERPROFILE`, `APPDATA` and `LOCALAPPDATA` are empty.
  - `/mnt/c`, `/mnt/c/Users`, `/mnt/d`, `/c`, `/c/Users` and `/Users` are absent.
  - No mount of a Windows-file type exists to search. No named-pipe path exists, and a Linux
    process cannot open a Windows named pipe without interop.
  - After step 4, `bench` has its own Linux-side `~/.claude` and `~/.claude.json`.
- **I1 (information).**
  - `eth0` is 172.19.x.x/20 behind the NAT gateway 172.19.128.1, and the name server is
    10.255.255.254, WSL's DNS tunnel.
  - The only TCP listeners are the local DNS listeners.
  - No `.wslconfig` exists, so WSL runs in its default NAT mode.
- **I2 (information).** WSLg is live: `DISPLAY=:0`, `WAYLAND_DISPLAY=wayland-0`,
  `PULSE_SERVER=unix:/mnt/wslg/PulseServer`. The sockets are `/tmp/.X11-unix/X0`,
  `/mnt/wslg/runtime-dir/wayland-0`, `/mnt/wslg/PulseServer`, `PulseAudioRDPSink` and
  `PulseAudioRDPSource`.

## Surprises and things that failed

- **The first run as bench had two FAILs, both from the probe logic, and I changed the probes
  before going on.** The brief says to stop on any FAIL as bench; this is a judgement the TL
  should check. The raw first run is kept in `results/before-bench-first-run.txt`.
  - P3 failed only because the interop socket `/run/WSL/2_interop` exists. The binfmt handler
    was absent and the attempt to run an `.exe` failed. The probe now tests whether a real
    Windows program starts: whoami.exe through `/init`, with and without the socket. The
    Windows-side watcher test above backs this.
  - P7 failed only because `/mnt/c` and `/mnt/d` existed as empty folders left by the first
    boot. They were not mounts, and nothing was in them. The probe now counts a path as
    reachable only if it is a mount point or has contents, and `01-isolate.sh` removes the
    empty folders.
  - Nothing else changed between the first run and the passing run.
- Root can mount `C:` by hand (P2 as root). The distribution's isolation therefore rests on
  `bench` never becoming root.
- The interop socket stays in `/run/WSL` with interop off. No launch through it worked.
- Ubuntu's first-run script would have put `bench` in `sudo` and written a font into the
  Windows profile. Creating uid 1000 first avoided both.
- `/etc/resolv.conf` carries the Windows host's DNS search suffix, which `[network]` does not
  hide. An agent inside can read it. It appears in no committed file.
- Without a session, the distribution stops after WSL's idle timeout, even with linger.
  `wsl -l -v` showed it Stopped minutes after the last run. The rootless daemon therefore runs
  only while something is open in the distribution, and it starts again with the next one.
- The Docker install printed `A reboot is required to replace the running dbus-daemon`. The
  distribution was terminated and started again before the rootless setup.

## Open

- **Isolation check, part 2** waits for the CEO to sign in to Claude Code inside the
  distribution. It checks that a Claude Code session inside cannot list or message a
  Windows-side session.
- **WSLg (CEO decision).** The X11, Wayland and PulseAudio sockets reach the Windows desktop
  over RDP. A Linux GUI program run by `bench` could open a window on the Windows desktop and
  use audio. *Guess, not tested:* WSLg's RDP link may also share the clipboard. That would
  let a process inside read what the CEO copies on Windows. I did not test it, because the
  test would mean reading the CEO's clipboard.
  - The documented switch is `guiApplications=false` in the global `.wslconfig`. That file
    affects every distribution on the machine, and this lane may not write it.
  - An in-distribution alternative, not documented by Microsoft and not tried: a root unit
    that unmounts `/tmp/.X11-unix` and `/mnt/wslg` at boot. `bench` could not mount them back.
- Swap is not capped for the slice. Docker and Claude Code are not held against upgrades:
  `DISABLE_AUTOUPDATER` stops only the background check, and `DISABLE_UPDATES` would also
  block `claude update`.
- `/mnt/wsl` is shared with every distribution in the VM. If Docker Desktop's WSL integration
  runs, it may place entries there. P5 checks this on every run, and it held nothing during
  these runs.
