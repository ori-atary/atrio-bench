#!/bin/bash
# Sets up and checks the Linux environment the benchmark's runs use, in the atrio-bench WSL
# distribution. Re-runnable: each step checks first and acts only on a mismatch; a second run
# reports zero changes.
#
# Run on the Windows host, from the repository root, in Git Bash:
#   bash machine/env.sh            # set up, then check
#   bash machine/env.sh --check    # say what would change; changes nothing except a transient
#                                  # whoami.exe in /tmp, staged and removed
#
# Parts (each streamed by stdin, since no Windows drive is mounted inside):
#   machine/env-root.sh   as root: the one install (python3.12-venv), version checks, apt-mark holds
#   machine/env-bench.sh  as bench: everything else (venv, data, scorer repository, caps, key counts)
#   machine/stage-winexe.sh and machine/isolation-check.sh (as bench and as root), unchanged
# Pins: machine/env.pins; the scorer's Python packages: machine/env-requirements.lock.
#
# Output: machine/results/env-<UTC timestamp>.tsv, one line per check:
#   check<TAB>PASS|FAIL|WAITS|SKIP<TAB>kept|changed|would-change|-<TAB>evidence
# then the counts. The exit code is the number of FAILs, less those marked EXPECTED (the
# isolation check's recorded residual risks, ISO_EXPECTED_FAILS in env.pins). The file is written only if every
# leak count is 0 (key pattern, Windows paths, the host's name, the Windows account name);
# the host's name and account name are taken from the environment at run time, used as grep
# patterns, and never printed or written.
set -uo pipefail
export MSYS_NO_PATHCONV=1
D=atrio-bench
MODE=apply
case "${1:-}" in --check) MODE=check ;; "") ;; *) echo "usage: bash machine/env.sh [--check]" >&2; exit 2 ;; esac
cd "$(dirname "$0")/.." || exit 2
[ -f machine/env.pins ] || { echo "run from the repository" >&2; exit 2; }


ISO_EXPECTED_FAILS=$(sed -n "s/^ISO_EXPECTED_FAILS='\(.*\)'.*/\1/p" machine/env.pins)
STAGED=0
unstage() { [ "$STAGED" = 1 ] && echo 'rm -f /tmp/winexe/whoami.exe; rmdir /tmp/winexe 2>/dev/null; true' | wsl.exe -d "$D" -u root -- bash -s; STAGED=0; }
WORK=$(mktemp -d); trap 'unstage; rm -rf "$WORK"' EXIT
OUT="$WORK/result.tsv"
wslrun() { wsl.exe -d "$D" -u "$1" -- bash -s 2>&1 | tr -d '\0\r'; }
add() { printf '%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$4" >> "$OUT"; }
collect() { grep $'^R\t' | cut -f2- >> "$OUT"; }

# 1. Root part, then bench part.
{ echo "MODE=$MODE"; cat machine/env.pins machine/env-root.sh; } | wslrun root | collect
LOCK_B64=$(grep -v '^#' machine/env-requirements.lock | base64 -w0)
{ echo "MODE=$MODE"; echo "LOCK_B64='$LOCK_B64'"; cat machine/env.pins machine/env-bench.sh; } | wslrun bench | collect
# A part that stops early prints no completion row: that is a FAIL, so the exit code is not 0.
for part in root bench; do
  grep -q "^$part-complete"$'\tPASS' "$OUT" || add "$part-complete" FAIL - "env-$part.sh stopped before its last check (no completion row)"
done

# 2. The isolation check's OS half (machine/README.md step 3). Probe P3 needs whoami.exe in the
#    distribution's /tmp/winexe: if absent, it is staged for the check and removed after it (in
#    both modes), so nothing is left behind; /tmp does not survive a restart of the distribution
#    anyway. The check's own scratch files are removed by it. Only its SUMMARY lines are kept
#    (I1 prints addresses).
if echo 'test -x /tmp/winexe/whoami.exe' | wsl.exe -d "$D" -u root -- bash -s; then
  add stage-winexe PASS kept "whoami.exe already staged for P3 (left in place)"
elif bash machine/stage-winexe.sh >/dev/null 2>&1; then
  STAGED=1; add stage-winexe PASS - "whoami.exe staged for P3 and removed after the check (transient)"
else add stage-winexe FAIL - "stage-winexe.sh failed"; fi
for u in bench root; do
  wslrun "$u" < machine/isolation-check.sh > "$WORK/iso-$u.txt"
  sed -n '/^=== SUMMARY/,$p' "$WORK/iso-$u.txt" | grep -E '^P[0-9]+ ' | while read -r id st reason; do
    case " $ISO_EXPECTED_FAILS " in *" $u:$id "*) [ "$st" = FAIL ] && reason="EXPECTED (recorded residual risk): $reason" ;; esac
    add "isolation-$u:$id" "$st" - "$reason"
  done
  n=$(sed -n 's/^FAIL count: //p' "$WORK/iso-$u.txt" | tail -1)
  exp=$(echo " $ISO_EXPECTED_FAILS " | grep -o " $u:P[0-9]*" | wc -l)
  if [ -z "$n" ]; then add "isolation-$u" FAIL - "isolation-check.sh printed no summary"
  elif [ "$n" = "$exp" ] && [ "$(awk -F"\t" -v p="isolation-$u:" 'index($1,p)==1 && $2=="FAIL" && $4 !~ /^EXPECTED/' "$OUT" | wc -l)" = 0 ]; then
    add "isolation-$u" PASS - "isolation-check.sh FAIL count $n = the recorded residual risks ($exp)"
  else add "isolation-$u" FAIL - "isolation-check.sh FAIL count $n, recorded residual risks $exp"; fi
done

unstage

# 3. What waits, by name.
add atrio-on-linux WAITS - "ATRIO installed and checked on Linux (the ATRIO arm's tooling): ATRIO item 48"
add isolation-claude-code-half WAITS - "the isolation check's Claude Code half needs a paid session"

# 4. shellcheck over this lane's scripts, with the pinned binary, as bench.
SC="\$HOME/scratch/shellcheck-$(sed -n "s/^SC_VERSION='\(.*\)'.*/\1/p" machine/env.pins)/shellcheck"
for f in machine/env.sh machine/env-root.sh machine/env-bench.sh; do
  if echo "test -x $SC" | wsl.exe -d "$D" -u bench -- bash -s; then
    if n=$(wsl.exe -d "$D" -u bench -- bash -c "$SC -s bash -f gcc - | wc -l" < "$f" | tr -d '\0\r') && [ "$n" = 0 ]; then
      add "shellcheck:${f#machine/}" PASS - "0 findings"
    else add "shellcheck:${f#machine/}" FAIL - "$n findings"; fi
  else add "shellcheck:${f#machine/}" SKIP - "pinned shellcheck not in the scratch folder"; fi
done

# 5. Leak counts over the result (counts only; patterns never printed). Files are counted with
#    grep -rl PATTERN DIR | wc -l over the folder that holds the result.
leak() { grep -rl "$@" "$WORK" --include=result.tsv 2>/dev/null | wc -l; }
c_key=$(leak -e 'sk-ant-')
c_users=$(leak -iF -e '/c/Users/' -e "\\Users\\" -e '/mnt/c')
c_drive=$(leak -E -e '(^|[^[:alnum:]])[A-Za-z]:[\\/]')
c_host=0; [ -n "${COMPUTERNAME:-}" ] && c_host=$(leak -iF -e "$COMPUTERNAME")
h=$(hostname 2>/dev/null || true); [ -n "$h" ] && c_host=$((c_host + $(leak -iF -e "$h")))
c_acct=0; [ -n "${USERNAME:-}" ] && c_acct=$(leak -iwF -e "$USERNAME")
leaks=$((c_key + c_users + c_drive + c_host + c_acct))
add leak-counts "$([ $leaks = 0 ] && echo PASS || echo FAIL)" - \
  "files matching: key pattern $c_key, Windows user paths $c_users, drive paths $c_drive, host name $c_host, account name $c_acct"

# 6. Totals and the result file.
cnt() { cut -f2 "$OUT" | grep -cx "$1"; }
expected=$(grep -c $'\tFAIL\t-\tEXPECTED ' "$OUT"); fails=$(($(cnt FAIL) - expected)); changes=$(cut -f3 "$OUT" | grep -cx changed)
{
  echo "# machine/env.sh$([ $MODE = check ] && echo ' --check'), $(date -u +%Y-%m-%dT%H:%M:%SZ), repo commit $(git rev-parse --short HEAD)$([ -z "$(git status --porcelain -- machine | grep -v '^?? machine/results/')" ] || echo ' (machine/ modified)')"
  printf 'check\tstatus\tchange\tevidence\n'
  cat "$OUT"
  echo "PASS $(cnt PASS), FAIL $(cnt FAIL) (of which EXPECTED, recorded residual risks: $expected), WAITS $(cnt WAITS), SKIP $(cnt SKIP); changed $changes"
  echo "FAIL count (not expected): $fails"
} > "$WORK/final.tsv"
if [ "$leaks" = 0 ]; then
  RES="machine/results/env-$(date -u +%Y%m%dT%H%M%SZ)$([ $MODE = check ] && echo -check).tsv"
  cp "$WORK/final.tsv" "$RES"; echo "result: $RES"
else
  echo "a leak count is not 0: result NOT written to machine/results/" >&2
fi
tail -3 "$WORK/final.tsv"
exit "$fails"
