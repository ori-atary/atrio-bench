#!/bin/bash
# Step 4c, as bench: rootless Docker (https://docs.docker.com/engine/security/rootless/).
#   cat machine/04-docker-rootless.sh | wsl.exe -d atrio-bench -u bench -- bash -s
set -euo pipefail
export XDG_RUNTIME_DIR=/run/user/$(id -u)
dockerd-rootless-setuptool.sh install
systemctl --user enable docker.service
systemctl --user is-active docker.service
grep -q 'DOCKER_HOST' ~/.bashrc || echo "export DOCKER_HOST=unix://$XDG_RUNTIME_DIR/docker.sock" >> ~/.bashrc
export DOCKER_HOST=unix://$XDG_RUNTIME_DIR/docker.sock
docker context ls
docker info --format 'ServerVersion={{.ServerVersion}} SecurityOptions={{.SecurityOptions}} CgroupVersion={{.CgroupVersion}} CgroupDriver={{.CgroupDriver}}'
docker info 2>/dev/null | grep -iA4 'security options'
docker run --rm hello-world
echo "== the rootless daemon's cgroup (must sit under user-$(id -u).slice) =="
cat /proc/$(pgrep -u "$(id -u)" -x dockerd | head -1)/cgroup
