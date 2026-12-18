#!/bin/bash
# The root part of machine/env.sh. Do not run it alone: env.sh streams it by stdin,
#   (MODE=...; machine/env.pins; this file) | wsl.exe -d atrio-bench -u root -- bash -s
# Root does only this:
#   - installs the one pinned package bench cannot do without (APT_INSTALL: python3.12-venv),
#     at its pinned version, and only if it is absent and the archive still offers that version;
#   - checks every pinned Ubuntu and Docker package against its version (a mismatch is FAIL,
#     never "fixed" by installing a superseded version);
#   - apt-mark hold-s every pinned package, so unattended-upgrades cannot move it.
# MODE=check changes nothing and says what it would change.
# Output: one line per check, "R<TAB>check<TAB>PASS|FAIL<TAB>kept|changed|would-change|-<TAB>evidence".
set -uo pipefail
: "${MODE:?}" "${APT_PINS_DOCKER:?}" "${APT_PINS_UBUNTU:?}" "${APT_INSTALL:?}"
[ "$(id -u)" = 0 ] || { printf 'R\troot-part\tFAIL\t-\tnot root\n'; exit 1; }
export DEBIAN_FRONTEND=noninteractive
r() { printf 'R\t%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$4"; }
installed() { dpkg-query -W -f='${db:Status-Abbrev}${Version}' "$1" 2>/dev/null | sed -n 's/^[ih]i *//p'; }
pin_of() { # $1 = package -> its pinned version
  local p; for p in $APT_PINS_DOCKER $APT_PINS_UBUNTU; do [ "${p%%=*}" = "$1" ] && { echo "${p#*=}"; return; }; done
}

# 1. The one install. Absent -> install at the pin; present -> leave it to step 2's version check.
for pkg in $APT_INSTALL; do
  want=$(pin_of "$pkg"); have=$(installed "$pkg")
  if [ -n "$have" ]; then r "apt-install:$pkg" PASS kept "installed $have"; continue; fi
  cand=$(apt-cache policy "$pkg" | awk '/Candidate:/{print $2}')
  if [ "$cand" != "$want" ]; then
    r "apt-install:$pkg" FAIL - "absent; archive candidate $cand is not the pin $want (not installed)"; continue
  fi
  if [ "$MODE" = check ]; then r "apt-install:$pkg" FAIL would-change "absent; would install $want"; continue; fi
  if apt-get install -y -q --no-install-recommends "$pkg=$want" > /root/env-apt-install.log 2>&1; then
    r "apt-install:$pkg" PASS changed "installed $want"
  else
    r "apt-install:$pkg" FAIL - "apt-get install failed (log: /root/env-apt-install.log)"
  fi
done

# 2. Every pin: version, then hold.
holds=" $(apt-mark showhold | tr '\n' ' ') "
for p in $APT_PINS_DOCKER $APT_PINS_UBUNTU; do
  pkg=${p%%=*}; want=${p#*=}; have=$(installed "$pkg")
  if [ "$have" = "$want" ]; then r "apt-version:$pkg" PASS - "$have"
  else r "apt-version:$pkg" FAIL - "installed '${have:-none}', pinned $want (not changed)"; fi
  if [ -z "$have" ]; then r "apt-hold:$pkg" FAIL - "not installed, cannot hold"; continue; fi
  case "$holds" in
    *" $pkg "*) r "apt-hold:$pkg" PASS kept "held" ;;
    *) if [ "$MODE" = check ]; then r "apt-hold:$pkg" FAIL would-change "not held; would apt-mark hold"
       elif apt-mark hold "$pkg" >/dev/null; then r "apt-hold:$pkg" PASS changed "apt-mark hold"
       else r "apt-hold:$pkg" FAIL - "apt-mark hold failed"; fi ;;
  esac
done

# Last: the completion row. env.sh reports a FAIL if it is missing (the part stopped early).
r root-complete PASS - "the part ran to its end"
