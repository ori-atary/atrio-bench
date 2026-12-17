#!/bin/bash
# Fixes from the review of head 05fa3e3 (board/reviews/a1-machine.md), as root.
# WRITTEN, NOT YET APPLIED OR RUN: nothing may run inside the distribution until
# the CTO says so. When allowed:
#   cat machine/07-review-fixes.sh | wsl.exe -d atrio-bench -u root -- bash -s -- "$(hostname)"
#   wsl.exe --terminate atrio-bench
# The argument is the Windows host's name (Git Bash's `hostname` on the host). It is
# used only to count what is left in the logs and is never written to a file.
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
# Part m5: the Windows host's name in root-only logs. The first two starts of the
#   distribution ran before [network] hostname=atrio-bench took effect, so the systemd
#   journal and /var/log/{syslog,auth.log,kern.log} name the Windows host. bench cannot
#   read them (the reviewer found 0 hits as bench). This part rotates and vacuums the
#   journal and empties those files. NOTE: the review used the journal's session times
#   as independent evidence of the order of the first runs; the review records those
#   times. Run this part only after the CTO has accepted that account.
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
#   V5  the caps bite, through V2's path (and again through V3's):
#       memory: python3 -c 'b=bytearray(17*2**30)' -> killed (exit 137);
#               /sys/fs/cgroup/user.slice/user-1000.slice/memory.events oom_kill grows
#       CPU:    20 busy loops for 20 s -> user-1000.slice cpu.stat nr_throttled grows and
#               usage_usec rises by at most ~10 CPU-seconds per second
#       tasks:  start 5000 `sleep 60` -> forks fail near 4096 (pids.events max grows)
#   V6  isolation-check.sh as bench: P9 PASS; as root: P9 SKIP; P1 to P8 as before.
#   V7  this script's own output: 0 hits for the host name in the journal and /var/log.
set -euo pipefail
if [ "$(id -u)" != 0 ]; then echo "run as root" >&2; exit 1; fi
OLD_HOST="${1:-}"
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

echo "== m5 clear the Windows host's name from root-only logs =="
journalctl --rotate
journalctl --vacuum-time=1s
for f in /var/log/syslog* /var/log/auth.log* /var/log/kern.log*; do
  [ -f "$f" ] || continue
  case "$f" in *.gz) rm -f "$f" ;; *) : > "$f" ;; esac
done
if [ -n "$OLD_HOST" ]; then
  J=$(journalctl -o cat --no-pager 2>/dev/null | grep -ci -- "$OLD_HOST" || true)
  echo "journal lines still naming the old host: $J"
  echo "files under /var/log still naming it (names only):"
  grep -rlai -- "$OLD_HOST" /var/log 2>/dev/null || echo "  (none)"
else
  echo "no host name given: the remaining-hits count was skipped"
fi

echo "done; now: wsl.exe --terminate atrio-bench"
