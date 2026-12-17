#!/bin/bash
# Run on the Windows host in Git Bash. Copies a harmless Windows program
# (whoami.exe) into the distribution's /tmp/winexe through stdin, so that
# isolation-check.sh can try to launch a real Windows program (probe P3).
# If interop were on, running it would print the Windows account name.
set -euo pipefail
cat /c/Windows/System32/whoami.exe | MSYS_NO_PATHCONV=1 wsl.exe -d atrio-bench -u root -- \
  sh -c 'mkdir -p /tmp/winexe && cat > /tmp/winexe/whoami.exe && chmod 755 /tmp/winexe /tmp/winexe/whoami.exe && ls -la /tmp/winexe'
