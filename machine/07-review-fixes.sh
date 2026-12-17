#!/bin/bash
# Fix B2 from the review of head 05fa3e3 (board/reviews/a1-machine.md), as root.
# Applied on the CTO's word (atrio-20261217-9/cto/5):
#   cat machine/07-review-fixes.sh | wsl.exe -d atrio-bench -u root -- bash -s
#   wsl.exe --terminate atrio-bench
# The log clean-up for review finding m5 is NOT here: it is machine/08-clear-host-from-logs.sh,
# to run only after the lane is accepted (the journal is the reviewer's evidence).
#
# Part B2: put every process of bench inside bench's capped slice.
#   Measured by the reviewer: a command started as `wsl.exe -u bench -- ...` runs in
#   /init.scope, which has no memory, CPU or task cap; only a /bin/login session
#   (session-N.scope) and bench's user services (the rootless Docker daemon) were under
#   user-1000.slice. Two layers:
#   1. bench's login shell becomes a small wrapper. When it is started outside
#      user-1000.slice, it re-executes bash through `systemd-run --user --scope`, so
#      bash and all its children run in a scope of bench's own user manager
#      (user-1000.slice/user@1000.service/app.slice/run-*.scope), under the slice's
#      caps. If that fails, it exits without running anything (fail closed).
#      This covers `wsl.exe -u bench -- <command>` and an interactive start, as long
#      as WSL starts the command through the user's login shell. That is a guess, to be
#      checked by step V2 below.
#   2. A root sweeper (backstop) for anything that does not pass through the shell,
#      for example `wsl.exe -u bench --exec <program>`. About once a second it moves every
#      process whose real uid is bench's and which sits in /init.scope into a transient
#      scope under user-1000.slice (systemd's StartTransientUnit with PIDs). Such a
#      process is uncapped for up to about one second.
#
# Verification (when allowed), all from the Windows host in Git Bash, MSYS_NO_PATHCONV=1:
#   V1  systemctl is-active atrio-bench-sweep.service           -> active
#       getent passwd bench | cut -d: -f7                        -> /usr/local/bin/bench-shell
#   V2  wsl.exe -d atrio-bench -u bench -- cat /proc/self/cgroup
#       -> 0::/user.slice/user-1000.slice/user@1000.service/app.slice/run-*.scope
#   V3  wsl.exe -d atrio-bench -u bench --exec /bin/sh -c 'sleep 3; cat /proc/self/cgroup'
#       -> 0::/user.slice/user-1000.slice/bench-wsl-<pid>.scope (moved by the sweeper)
#   V4  interactive: wsl.exe -d atrio-bench, then cat /proc/self/cgroup
#       -> under /user.slice/user-1000.slice/
#   V5  the caps bite, through V2's path and again through V3's: machine/verify-caps.sh
#       memory: write 17 GiB -> killed (exit 137), slice memory.events oom_kill grows
#       CPU:    20 busy loops for 20 s -> about 10 CPUs used, slice cpu.stat nr_throttled grows
#       tasks:  fork 5000 sleeping children -> forks refused, slice pids.current peaks at 4096
#   V6  isolation-check.sh as bench: P9 PASS; as root: P9 SKIP; P1 to P8 as before.
set -euo pipefail
if [ "$(id -u)" != 0 ]; then echo "run as root" >&2; exit 1; fi
BENCH_UID=$(id -u bench)

echo "== B2.1 bench's login shell: re-enter the capped slice =="
cat > /usr/local/bin/bench-shell <<'SH'
#!/bin/bash
# Login shell of the bench user in atrio-bench. Makes sure bash, and everything it
# starts, runs under user-1000.slice, where MemoryMax, MemorySwapMax, CPUQuota and
# TasksMax apply. Fails closed: if it cannot get there, nothing runs.
CG="$(sed -n 's/^0:://p' /proc/self/cgroup)"
case "$CG" in
  /user.slice/user-"$(id -u)".slice/*) exec -a "$0" /bin/bash "$@" ;;
esac
export XDG_RUNTIME_DIR="/run/user/$(id -u)"
export DBUS_SESSION_BUS_ADDRESS="unix:path=$XDG_RUNTIME_DIR/bus"
# bench's user manager is started at boot (linger); wait for it briefly on a cold start.
for _ in $(seq 1 50); do [ -S "$XDG_RUNTIME_DIR/bus" ] && break; sleep 0.2; done
LOGIN=""; case "$0" in -*) LOGIN="-l" ;; esac
exec systemd-run --user --scope --quiet --collect -- /bin/bash $LOGIN "$@"
echo "bench-shell: cannot enter the capped slice; refusing to run" >&2
exit 1
SH
chmod 0755 /usr/local/bin/bench-shell
grep -qx /usr/local/bin/bench-shell /etc/shells || echo /usr/local/bin/bench-shell >> /etc/shells
usermod -s /usr/local/bin/bench-shell bench
getent passwd bench

echo "== B2.2 root sweeper: move bench's processes out of /init.scope =="
cat > /usr/local/sbin/atrio-bench-sweep <<SH
#!/bin/bash
# Moves every process with real uid ${BENCH_UID} found in /init.scope into a transient
# scope under user-${BENCH_UID}.slice, about once a second.
while sleep 1; do
  for pid in \$(cat /sys/fs/cgroup/init.scope/cgroup.procs 2>/dev/null); do
    uid=\$(awk '/^Uid:/{print \$2}' /proc/\$pid/status 2>/dev/null) || continue
    [ "\$uid" = "${BENCH_UID}" ] || continue
    busctl call org.freedesktop.systemd1 /org/freedesktop/systemd1 \\
      org.freedesktop.systemd1.Manager StartTransientUnit 'ssa(sv)a(sa(sv))' \\
      "bench-wsl-\$pid.scope" fail 3 PIDs au 1 \$pid Slice s user-${BENCH_UID}.slice \\
      CollectMode s inactive-or-failed 0 >/dev/null 2>&1 \\
      && echo "moved pid \$pid into user-${BENCH_UID}.slice/bench-wsl-\$pid.scope"
  done
done
SH
chmod 0755 /usr/local/sbin/atrio-bench-sweep
cat > /etc/systemd/system/atrio-bench-sweep.service <<'UNIT'
[Unit]
Description=atrio-bench: move bench's processes started by wsl.exe into bench's capped slice
After=systemd-logind.service

[Service]
ExecStart=/usr/local/sbin/atrio-bench-sweep
Restart=always
RestartSec=1

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable atrio-bench-sweep.service

echo "done; now: wsl.exe --terminate atrio-bench"
