#!/bin/bash
# Step 4b, as root: cap the bench user's slice (user-1000.slice). It holds bench's
# login sessions and user services, the rootless Docker daemon and its containers
# included. It does NOT hold commands that wsl.exe starts as bench: those land in
# /init.scope, uncapped (found in review). machine/07-review-fixes.sh moves them in.
#   cat machine/03-limits.sh | wsl.exe -d atrio-bench -u root -- bash -s
# The values come from the VM read below: about half its memory and half its
# logical processors, so the Windows host keeps the rest.
set -euo pipefail
echo "VM: $(nproc) logical processors, $(free -g | awk '/^Mem:/{print $2}') GiB memory, $(free -g | awk '/^Swap:/{print $2}') GiB swap (free -g)"
MEM_MAX=16G        # about half of the VM's ~31 GiB
SWAP_MAX=0         # no swap: a run that outgrows MEM_MAX fails visibly in the slice
                   # instead of slowing down on the swap file, which sits on the
                   # Windows disk and would distort timings and load the host
CPU_QUOTA=1000%    # 10 of the VM's 20 logical processors
TASKS_MAX=4096     # beyond the brief: a runaway fork stops here, not at the VM's limit
UID_BENCH=$(id -u bench)
mkdir -p /etc/systemd/system/user-${UID_BENCH}.slice.d
cat > /etc/systemd/system/user-${UID_BENCH}.slice.d/50-atrio-bench-limits.conf <<CONF
[Slice]
MemoryMax=${MEM_MAX}
MemorySwapMax=${SWAP_MAX}
CPUQuota=${CPU_QUOTA}
TasksMax=${TASKS_MAX}
CONF
cat /etc/systemd/system/user-${UID_BENCH}.slice.d/50-atrio-bench-limits.conf
systemctl daemon-reload
systemctl show user-${UID_BENCH}.slice -p MemoryMax -p MemorySwapMax -p CPUQuotaPerSecUSec -p TasksMax -p DropInPaths
echo "cgroup files:"
for f in memory.max memory.swap.max cpu.max pids.max; do
  echo "  $f = $(cat /sys/fs/cgroup/user.slice/user-${UID_BENCH}.slice/$f 2>&1)"
done
