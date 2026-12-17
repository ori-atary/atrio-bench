#!/bin/bash
# Review B2, verification step V5: do the slice's caps bite on this process?
# Run as bench, through each launch path (see machine/07-review-fixes.sh):
#   cat machine/verify-caps.sh | wsl.exe -d atrio-bench -u bench -- bash -s
#   cat machine/verify-caps.sh | wsl.exe -d atrio-bench -u bench --exec /bin/bash -c 'sleep 3; exec /bin/bash -s'
# It changes nothing on the machine: it allocates memory, burns CPU and starts sleeps,
# and every one of those ends or is killed before it returns.
# Seen on the first run: after the memory test's OOM kill, systemd stops the whole
# scope (its default OOMPolicy=stop). Through the --exec path that ends this script
# right after the memory test; run the rest without it:
#   sed '/== memory/,/MEMORY CAP/d' machine/verify-caps.sh | wsl.exe ... --exec ...
S=/sys/fs/cgroup/user.slice/user-1000.slice
echo "this process: $(sed -n 's/^0:://p' /proc/self/cgroup)"
echo "slice caps: memory.max=$(cat $S/memory.max) memory.swap.max=$(cat $S/memory.swap.max) cpu.max='$(cat $S/cpu.max)' pids.max=$(cat $S/pids.max)"

echo; echo "== memory: write 17 GiB (cap 16 GiB, no swap) =="
before=$(awk '/^oom_kill /{print $2}' $S/memory.events)
/usr/bin/python3 -c 'b = b"x" * (17 << 30); print("allocated", len(b))'; rc=$?
after=$(awk '/^oom_kill /{print $2}' $S/memory.events)
echo "python exit=$rc (137 = killed by SIGKILL); slice memory.events oom_kill: $before -> $after"
[ "$rc" = 137 ] && [ "$after" -gt "$before" ] && echo "MEMORY CAP: BITES" || echo "MEMORY CAP: DID NOT BITE"

echo; echo "== CPU: 20 busy loops for 20 s (cap 10 CPUs) =="
read -r _ u0 < <(grep '^usage_usec' $S/cpu.stat); t0=$(awk '/^nr_throttled/{print $2}' $S/cpu.stat)
for i in $(seq 20); do timeout 20 sh -c 'while :; do :; done' & done; wait
read -r _ u1 < <(grep '^usage_usec' $S/cpu.stat); t1=$(awk '/^nr_throttled/{print $2}' $S/cpu.stat)
cpus=$(awk -v a="$u0" -v b="$u1" 'BEGIN{printf "%.2f", (b-a)/1e6/20}')
echo "slice CPU used: $cpus CPUs on average over 20 s; nr_throttled: $t0 -> $t1"
awk -v c="$cpus" 'BEGIN{exit !(c <= 10.5)}' && [ "$t1" -gt "$t0" ] && echo "CPU CAP: BITES" || echo "CPU CAP: DID NOT BITE"

echo; echo "== tasks: fork 5000 sleeping children (cap 4096 tasks in the slice) =="
p0=$(awk '/^max /{print $2}' $S/pids.events)
# Python, not bash: bash retries a refused fork for many seconds each time.
/usr/bin/python3 -c '
import os, signal, time
kids, refused = [], 0
for i in range(5000):
    try:
        pid = os.fork()
    except OSError:
        refused += 1
        continue
    if pid == 0:
        time.sleep(60); os._exit(0)
    kids.append(pid)
cur = open("/sys/fs/cgroup/user.slice/user-1000.slice/pids.current").read().strip()
for k in kids:
    os.kill(k, signal.SIGKILL)
for k in kids:
    os.waitpid(k, 0)
print("children started: %d, forks refused: %d, slice pids.current at peak: %s" % (len(kids), refused, cur))
' | tee /tmp/verify-caps-tasks.txt
TASKS_OUT="$(cat /tmp/verify-caps-tasks.txt)"; rm -f /tmp/verify-caps-tasks.txt
failed=$(sed -n 's/.*forks refused: \([0-9]*\).*/\1/p' <<<"$TASKS_OUT")
p1=$(awk '/^max /{print $2}' $S/pids.events)
OWN=/sys/fs/cgroup$(sed -n 's/^0:://p' /proc/self/cgroup)
echo "slice pids.events max: $p0 -> $p1; this cgroup's pids.events max: $(awk '/^max /{print $2}' $OWN/pids.events)"
# On this kernel (6.6) a refused fork is counted in the forking cgroup's pids.events, not in
# the slice whose limit was hit, so the verdict rests on refused forks and the peak count.
peak=$(sed -n 's/.*pids.current at peak: \([0-9]*\).*/\1/p' <<<"$TASKS_OUT")
[ "${failed:-0}" -gt 0 ] && [ "${peak:-0}" = "$(cat $S/pids.max)" ] && echo "TASKS CAP: BITES" || echo "TASKS CAP: DID NOT BITE"
