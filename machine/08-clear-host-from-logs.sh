#!/bin/bash
# Review finding m5, as root. NOT YET RUN. Run ONLY AFTER lane A1 is accepted:
# the journal is the reviewer's evidence for the order of the first runs.
#   cat machine/08-clear-host-from-logs.sh | wsl.exe -d atrio-bench -u root -- bash -s
#
# The first two starts of the distribution ran before [network] hostname=atrio-bench
# took effect, so the systemd journal and /var/log/{syslog,auth.log,kern.log} name the
# Windows host. bench cannot read them (the reviewer found 0 hits as bench). This
# rotates and vacuums the journal, empties those files, and counts what is left.
#
# The old name is taken inside the distribution, from the journal's _HOSTNAME field
# (every value other than atrio-bench), not from the Windows side: the logs use a
# different form of the name than Git Bash's `hostname` prints (review round 2, N2).
# The names are held in a variable only; they are never printed or written to a file.
# Expected result: no _HOSTNAME other than atrio-bench, and 0 hits in messages and files.
set -euo pipefail
if [ "$(id -u)" != 0 ]; then echo "run as root" >&2; exit 1; fi

old_names() { journalctl -F _HOSTNAME 2>/dev/null | grep -vx 'atrio-bench' | sed '/^$/d' || true; }
count_hits() { # prints: <host fields> <journal lines> <files under /var/log>
  local names n f=0 j=0 files=0
  names="$1"
  f=$(old_names | wc -l)
  while IFS= read -r n; do
    [ -n "$n" ] || continue
    # Default output (it includes the host-name column) and full message text.
    j=$(( j + $(journalctl --no-pager -o short 2>/dev/null | grep -ciF -- "$n" || true) ))
    files=$(( files + $(grep -rlaiF -- "$n" /var/log 2>/dev/null | wc -l || true) ))
  done <<<"$names"
  echo "$f $j $files"
}

NAMES="$(old_names)"
echo "old host-name values in the journal's _HOSTNAME field: $(printf '%s' "$NAMES" | sed '/^$/d' | wc -l) (not printed)"
if [ -z "$NAMES" ]; then echo "nothing to clear"; exit 0; fi
read -r F0 J0 L0 <<<"$(count_hits "$NAMES")"
echo "before: _HOSTNAME values=$F0, journal lines=$J0, files under /var/log=$L0"

journalctl --rotate
journalctl --vacuum-time=1s
for f in /var/log/syslog* /var/log/auth.log* /var/log/kern.log*; do
  [ -f "$f" ] || continue
  case "$f" in *.gz) rm -f "$f" ;; *) : > "$f" ;; esac
done

read -r F1 J1 L1 <<<"$(count_hits "$NAMES")"
echo "after:  _HOSTNAME values=$F1, journal lines=$J1, files under /var/log=$L1"
if [ "$L1" != 0 ]; then
  echo "files under /var/log still naming it (paths only):"
  while IFS= read -r n; do grep -rlaiF -- "$n" /var/log 2>/dev/null || true; done <<<"$NAMES" | sort -u
fi
[ "$F1" = 0 ] && [ "$J1" = 0 ] && [ "$L1" = 0 ] && echo "CLEAN" || echo "NOT CLEAN"
