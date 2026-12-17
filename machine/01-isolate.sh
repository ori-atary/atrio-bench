#!/bin/bash
# Step 2 of the machine: isolation config only. Run as root inside the new
# distribution, fed by stdin (the Windows drives are not mounted inside):
#   cat machine/wsl.conf     | wsl.exe -d atrio-bench -u root -- tee /etc/wsl.conf
#   cat machine/01-isolate.sh | wsl.exe -d atrio-bench -u root -- bash -s
#   wsl.exe --terminate atrio-bench
set -euo pipefail

if [ "$(id -u)" != 0 ]; then echo "run as root" >&2; exit 1; fi

echo "== /etc/wsl.conf =="
chmod 644 /etc/wsl.conf
cat /etc/wsl.conf

echo "== users with uid 1000..65533 before =="
getent passwd | awk -F: '$3>=1000 && $3<65534'

echo "== create user bench (no sudo) =="
if ! id bench >/dev/null 2>&1; then
  # uid 1000 matches defaultUid in /etc/wsl-distribution.conf, so Ubuntu's
  # first-run setup (/usr/lib/wsl/wsl-setup) finds a user and creates none.
  useradd --create-home --shell /bin/bash --uid 1000 --user-group bench
fi
# bench is in no privileged group.
for g in sudo docker adm lxd wheel admin; do
  if getent group "$g" >/dev/null && id -nG bench | tr ' ' '\n' | grep -qx "$g"; then
    gpasswd -d bench "$g"
  fi
done
# Locked password: no password login and no sudo by password.
passwd -l bench >/dev/null
id bench
echo "sudo rules naming bench:"; grep -rs bench /etc/sudoers /etc/sudoers.d/ || echo "(none)"

echo "== remove empty drive-letter folders under /mnt =="
# The first boot (before this wsl.conf) automounted C: and D: and left their
# empty mount-point folders behind. Remove them when empty and not mounted.
for d in /mnt/[a-z]; do
  [ -d "$d" ] || continue
  if ! mountpoint -q "$d" && [ -z "$(ls -A "$d")" ]; then rmdir "$d" && echo "removed $d"; else echo "kept $d (mounted or not empty)"; fi
done
ls -la /mnt

echo "== users with uid 1000..65533 after =="
getent passwd | awk -F: '$3>=1000 && $3<65534'
