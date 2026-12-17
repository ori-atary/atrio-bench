#!/bin/bash
# Step 4a, as root: Docker Engine from Docker's official apt repository
# (https://docs.docker.com/engine/install/ubuntu/), the rootless extras, and
# no rootful daemon left running.
#   cat machine/02-docker-root.sh | wsl.exe -d atrio-bench -u root -- bash -s
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

apt-get update -q
apt-get install -y -q ca-certificates curl
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
gpg --show-keys /etc/apt/keyrings/docker.asc 2>/dev/null | sed -n '1,3p' || true

cat > /etc/apt/sources.list.d/docker.sources <<SRC
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Signed-By: /etc/apt/keyrings/docker.asc
SRC
apt-get update -q
apt-get install -y -q docker-ce docker-ce-cli containerd.io docker-buildx-plugin \
  docker-compose-plugin docker-ce-rootless-extras uidmap slirp4netns dbus-user-session

# No rootful daemon (https://docs.docker.com/engine/security/rootless/).
systemctl disable --now docker.service docker.socket
rm -f /var/run/docker.sock
# containerd.io starts a system containerd for the rootful daemon; rootless
# dockerd runs its own containerd, so the system one is not needed.
systemctl disable --now containerd.service || true

# bench's user services (the rootless daemon) run without a login session.
loginctl enable-linger bench

echo "== bench groups (must not include docker) =="; id bench
echo "== subordinate ids =="; grep '^bench:' /etc/subuid /etc/subgid
echo "== rootful units (enabled? active?) =="
systemctl is-enabled docker.service docker.socket containerd.service || true
systemctl is-active docker.service docker.socket containerd.service || true
ls -la /var/run/docker.sock 2>&1 || true
echo "== versions =="
dpkg-query -W -f='${Package} ${Version}\n' docker-ce docker-ce-cli containerd.io \
  docker-ce-rootless-extras docker-buildx-plugin docker-compose-plugin uidmap slirp4netns
