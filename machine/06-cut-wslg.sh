#!/bin/bash
# Step 4e, as root: cut WSLg off inside the distribution, at every boot.
#   cat machine/06-cut-wslg.sh | wsl.exe -d atrio-bench -u root -- bash -s
#   wsl.exe --terminate atrio-bench
#
# WSLg (the GUI bridge to the Windows desktop) has no per-distribution switch:
# its only documented switch is guiApplications in the global .wslconfig, which
# would change every distribution on the host. Inside this distribution WSL
# exposes it as:
#   - /mnt/wslg, a tmpfs from the WSLg system distribution (X11, Wayland and
#     PulseAudio sockets), with sub-mounts;
#   - /tmp/.X11-unix, a read-only bind of /mnt/wslg/.X11-unix (WSL's generated
#     wslg.service re-creates it after tmp.mount);
#   - /run/user, a bind of the WSLg tmpfs's /run/user over WSL's own tmpfs, and
#     links /run/user/<uid>/wayland-0 -> /mnt/wslg/runtime-dir/wayland-0;
#   - DISPLAY, WAYLAND_DISPLAY, PULSE_SERVER and WSL2_GUI_APPS_ENABLED in the
#     environment of every process WSL starts.
# This script installs a boot unit that removes the first three before any user
# session starts, masks wslg.service, and unsets the variables in every login
# and interactive bash. WSL still sets the variables for a command started
# directly by wsl.exe without a shell; with the sockets gone they point nowhere.
set -euo pipefail
if [ "$(id -u)" != 0 ]; then echo "run as root" >&2; exit 1; fi

install -d -m 0755 /usr/local/sbin
cat > /usr/local/sbin/atrio-bench-no-wslg <<'SH'
#!/bin/sh
# Boot step of the atrio-bench distribution: make WSLg unreachable.
set -u
# 1. The X11 socket folder bound from WSLg.
while mountpoint -q /tmp/.X11-unix; do umount -l /tmp/.X11-unix || break; done
# 2. The /run/user bind from the WSLg tmpfs (WSL's own /run/user tmpfs stays).
while findmnt -rn -o SOURCE --mountpoint /run/user | tail -1 | grep -q '\[/run/user\]'; do
  umount -l /run/user || break
done
# 3. /mnt/wslg and everything mounted below it.
while mountpoint -q /mnt/wslg; do umount -R -l /mnt/wslg || break; done
# 4. Empty, root-only folders left in place, so nothing can be bound or created there.
for d in /mnt/wslg /tmp/.X11-unix; do
  mkdir -p "$d"; chown root:root "$d"; chmod 0700 "$d"
done
# 5. Links into WSLg left in runtime folders.
for l in /run/user/*/wayland-0 /run/user/*/wayland-0.lock; do
  [ -L "$l" ] && case "$(readlink "$l")" in /mnt/wslg/*) rm -f "$l" ;; esac
done
findmnt -rn -o TARGET | grep -E '^/mnt/wslg|^/tmp/.X11-unix' && echo "WSLg mount still present" >&2
exit 0
SH
chmod 0755 /usr/local/sbin/atrio-bench-no-wslg

cat > /etc/systemd/system/atrio-bench-no-wslg.service <<'UNIT'
[Unit]
Description=atrio-bench: make WSLg unreachable inside this distribution
DefaultDependencies=no
After=local-fs.target systemd-tmpfiles-setup.service tmp.mount wslg.service
Before=systemd-logind.service systemd-user-sessions.service user-runtime-dir@1000.service user@1000.service sysinit.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/local/sbin/atrio-bench-no-wslg

[Install]
WantedBy=sysinit.target
UNIT

# WSL's generator writes wslg.service to /run/systemd/generator; a mask in /etc wins.
systemctl mask wslg.service
systemctl daemon-reload
systemctl enable atrio-bench-no-wslg.service

# The variables WSL sets, out of every login shell and every interactive bash.
cat > /etc/profile.d/00-atrio-bench-no-wslg.sh <<'ENV'
# atrio-bench: WSLg is cut off in this distribution; do not point at it.
unset DISPLAY WAYLAND_DISPLAY PULSE_SERVER WSL2_GUI_APPS_ENABLED
ENV
chmod 0644 /etc/profile.d/00-atrio-bench-no-wslg.sh
grep -q 'atrio-bench-no-wslg' /etc/bash.bashrc || \
  printf '\n# atrio-bench-no-wslg: WSLg is cut off in this distribution.\nunset DISPLAY WAYLAND_DISPLAY PULSE_SERVER WSL2_GUI_APPS_ENABLED\n' >> /etc/bash.bashrc

systemctl is-enabled atrio-bench-no-wslg.service
systemctl is-enabled wslg.service || true
echo "installed; takes effect at the next start (wsl.exe --terminate atrio-bench)"
