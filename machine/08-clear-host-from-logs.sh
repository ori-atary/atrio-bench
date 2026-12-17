#!/bin/bash
# Review finding m5, as root. NOT YET RUN. Run ONLY AFTER lane A1 is accepted:
# the journal is the reviewer's evidence for the order of the first runs.
#   cat machine/08-clear-host-from-logs.sh | wsl.exe -d atrio-bench -u root -- bash -s -- "$(hostname)"
# The argument is the Windows host's name (Git Bash's `hostname` on the host). It is
# used only to count what is left and is never written to a file.
#
# The first two starts of the distribution ran before [network] hostname=atrio-bench
# took effect, so the systemd journal and /var/log/{syslog,auth.log,kern.log} name the
# Windows host. bench cannot read them (the reviewer found 0 hits as bench). This
# rotates and vacuums the journal, empties those files, and counts what is left.
# Expected result: 0 journal lines and no file under /var/log naming the old host.
set -euo pipefail
if [ "$(id -u)" != 0 ]; then echo "run as root" >&2; exit 1; fi
OLD_HOST="${1:-}"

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
