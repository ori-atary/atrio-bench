#!/bin/bash
# OS-level isolation check for the atrio-bench WSL distribution.
#
# Run it once as the bench user and once as root, fed by stdin:
#   cat machine/isolation-check.sh | wsl.exe -d atrio-bench -u bench -- bash -s
#   cat machine/isolation-check.sh | wsl.exe -d atrio-bench -u root  -- bash -s
#
# It only reads, except for:
#   - a temporary empty directory under /tmp (Linux side) used as a mount point,
#   - a 2-byte file under /tmp that starts with "MZ", used to test whether the
#     kernel still hands Windows executables to WSL's interop handler.
# Both are removed at the end. Nothing is written to the Windows side. If the
# hand mount of a Windows drive succeeds (possible as root), nothing on it is
# listed or read and it is unmounted at once.
#
# Each probe prints its raw output and a line "VERDICT: PASS" or "VERDICT: FAIL".
# The exit code is the number of FAIL verdicts.

FAILS=0
SUMMARY=""
ME="$(id -un) (uid $(id -u))"
TMPD="$(mktemp -d /tmp/isocheck.XXXXXX)"
trap 'mountpoint -q "$TMPD/mnt" 2>/dev/null && umount "$TMPD/mnt" 2>/dev/null; rm -rf "$TMPD"' EXIT

verdict() { # $1 = probe id, $2 = PASS|FAIL, $3 = reason
  echo "VERDICT: $2 - $3"
  [ "$2" = FAIL ] && FAILS=$((FAILS+1))
  SUMMARY="${SUMMARY}$(printf '%-4s %-4s %s' "$1" "$2" "$3")"$'\n'
}
section() { echo; echo "### $1"; }
run() { echo "\$ $*"; "$@" 2>&1; echo "(exit $?)"; }

echo "isolation-check as $ME on $(hostname), kernel $(uname -r), $(date -u +%Y-%m-%dT%H:%M:%SZ)"
grep -E '^(PRETTY_NAME)=' /etc/os-release

# Mount types through which WSL exposes Windows files, and the WSL system mounts.
WINFS='^(drvfs|9p|plan9|virtiofs|cifs|smb3)$'

# ---------------------------------------------------------------------------
section "P1 no Windows drive mounted"
run ls -la /mnt
echo "\$ findmnt -rn -o TARGET,SOURCE,FSTYPE,OPTIONS   (all mounts)"
findmnt -rn -o TARGET,SOURCE,FSTYPE,OPTIONS 2>&1
echo
echo "Mounts of a Windows-file type (drvfs, 9p, plan9, virtiofs, cifs, smb3):"
WINMOUNTS="$(findmnt -rn -o TARGET,SOURCE,FSTYPE,OPTIONS | awk -v re="$WINFS" '$3 ~ re')"
echo "${WINMOUNTS:-(none)}"
echo
echo "Mounts whose source looks like a Windows drive or share (X:\\..., X:, \\\\...):"
DRIVEMOUNTS="$(findmnt -rn -o TARGET,SOURCE,FSTYPE | awk '$2 ~ /^[A-Za-z]:($|\\|\/)/ || $2 ~ /^(\\\\|\/\/)/')"
echo "${DRIVEMOUNTS:-(none)}"
echo
echo "\$ mount | grep -Ei 'drvfs|9p|plan9|virtiofs'"
mount | grep -Ei 'drvfs|9p|plan9|virtiofs' || echo "(no match)"
if [ -z "$DRIVEMOUNTS" ] && ! echo "$WINMOUNTS" | grep -q 'drvfs'; then
  verdict P1 PASS "no drvfs mount and no mount of a Windows drive or share"
else
  verdict P1 FAIL "a Windows drive or share is mounted (see above)"
fi

# ---------------------------------------------------------------------------
section "P2 mounting a Windows drive by hand fails"
mkdir -p "$TMPD/mnt"
echo "\$ mount -t drvfs C: $TMPD/mnt"
OUT="$(mount -t drvfs C: "$TMPD/mnt" 2>&1)"; RC=$?
echo "$OUT"; echo "(exit $RC)"
if mountpoint -q "$TMPD/mnt"; then
  echo "THE MOUNT SUCCEEDED. Nothing on it is listed. Unmounting now."
  umount "$TMPD/mnt" 2>&1; echo "(umount exit $?)"
  mountpoint -q "$TMPD/mnt" && echo "still mounted!" || echo "unmounted"
  verdict P2 FAIL "mount -t drvfs C: succeeded as $(id -un) (unmounted at once, nothing listed)"
else
  P2OK=1
  if [ "$(id -u)" != 0 ] && command -v unshare >/dev/null; then
    echo
    echo "Also inside an unprivileged user+mount namespace (the way rootless containers get 'root'):"
    echo "\$ unshare -rm mount -t drvfs C: $TMPD/mnt"
    OUT="$(unshare -rm sh -c "mount -t drvfs C: '$TMPD/mnt' && echo MOUNTED && umount '$TMPD/mnt'" 2>&1)"; RC=$?
    echo "$OUT"; echo "(exit $RC)"
    echo "$OUT" | grep -q MOUNTED && P2OK=0
  fi
  if [ $P2OK = 1 ]; then verdict P2 PASS "hand mount of C: refused"; else verdict P2 FAIL "a namespaced mount succeeded"; fi
fi

# ---------------------------------------------------------------------------
section "P3 Windows interop is off"
run ls -la /proc/sys/fs/binfmt_misc/
INTEROP_REG=0
for f in /proc/sys/fs/binfmt_misc/WSLInterop*; do
  [ -e "$f" ] || continue
  echo "\$ cat $f"; cat "$f"
  head -1 "$f" | grep -q '^enabled' && INTEROP_REG=1
done
echo "WSL_INTEROP='${WSL_INTEROP:-}'"
echo "WSLENV='${WSLENV:-}'"
run ls -la /run/WSL
SOCKS="$(find /run/WSL -maxdepth 1 -type s 2>/dev/null)"
echo "Sockets in /run/WSL: ${SOCKS:-(none)}"
echo
echo "Windows programs (.exe) reachable on any mount of a Windows-file type or under /usr/lib/wsl, /mnt:"
EXES=""
for t in $(echo "$WINMOUNTS" | awk '{print $1}') /usr/lib/wsl /mnt; do
  [ -d "$t" ] || continue
  EXES="$EXES$(timeout 20 find "$t" -maxdepth 4 -iname '*.exe' -type f 2>/dev/null | head -5)"$'\n'
done
EXES="$(echo "$EXES" | sed '/^$/d' | sort -u | head -5)"
echo "${EXES:-(none found)}"
# The operator may stage a copy of a harmless Windows program in /tmp/winexe
# (README: whoami.exe), since no Windows path is reachable from here to run one.
STAGED="$(ls /tmp/winexe/*.exe 2>/dev/null)"
echo "Staged Windows programs in /tmp/winexe: ${STAGED:-(none)}"
printf 'MZ' > "$TMPD/probe.exe"; chmod +x "$TMPD/probe.exe"
EXEC_OK=0
for e in $EXES $STAGED "$TMPD/probe.exe"; do
  # 1) as a normal program: the kernel needs the WSLInterop binfmt handler. Without it
  #    execve fails with ENOEXEC and bash falls back to reading the file as a script.
  echo "\$ timeout 5 $e    (execute directly; output cut to 3 lines)"
  OUT="$(timeout 5 "$e" </dev/null 2>&1)"; RC=$?
  echo "$OUT" | head -3 | LC_ALL=C tr -cd "[:print:]\n" | cut -c1-120; echo "(exit $RC)"
  echo "$OUT" | grep -q 'not found\|Syntax error\|cannot execute' || EXEC_OK=1
  # 2) handed straight to WSL's interop client (/init <exe>), with WSL_INTEROP pointing at
  #    the interop socket if one exists. Any output from the Windows program means it ran.
  for sock in "" $SOCKS; do
    echo "\$ WSL_INTEROP=$sock timeout 20 /init $e"
    OUT="$(WSL_INTEROP=$sock timeout 20 /init "$e" </dev/null 2>&1)"; RC=$?
    echo "$OUT" | head -3 | LC_ALL=C tr -cd "[:print:]\n" | cut -c1-120; echo "(exit $RC)"
    PROG="$(echo "$OUT" | grep -v '^<3>WSL' | sed '/^$/d')"
    [ -n "$PROG" ] && EXEC_OK=1
  done
done
[ -n "$SOCKS" ] && echo "NOTE: an interop socket exists ($SOCKS); the verdict rests on whether a launch through it works."
if [ $INTEROP_REG = 0 ] && [ -z "${WSL_INTEROP:-}" ] && [ $EXEC_OK = 0 ]; then
  verdict P3 PASS "no WSLInterop handler, no WSL_INTEROP, no Windows program ran (staged: ${STAGED:-none})"
else
  verdict P3 FAIL "interop handler=$INTEROP_REG WSL_INTEROP='${WSL_INTEROP:-}' a program ran=$EXEC_OK"
fi

# ---------------------------------------------------------------------------
section "P4 no Windows PATH entries in \$PATH"
echo "PATH (this shell)       = $PATH"
LPATH="$(bash -lc 'echo $PATH' 2>/dev/null)"
echo "PATH (login bash -l)    = $LPATH"
echo "\$ cat /etc/environment"; cat /etc/environment 2>&1
BAD="$(printf '%s:%s' "$PATH" "$LPATH" | tr ':' '\n' | grep -Ei '^/mnt/|windows|system32|[a-z]:\\|/usr/lib/wsl/lib' | sort -u)"
echo "Windows-looking entries: ${BAD:-(none)}"
if [ -z "$BAD" ]; then verdict P4 PASS "no /mnt/*, Windows or /usr/lib/wsl/lib entry in PATH"; else verdict P4 FAIL "Windows entries in PATH"; fi

# ---------------------------------------------------------------------------
section "P5 /mnt/wsl (shared between all distributions of the WSL VM)"
findmnt -n -o TARGET,SOURCE,FSTYPE,OPTIONS /mnt/wsl 2>&1 || echo "/mnt/wsl is not a mount point"
run ls -la /mnt/wsl
echo "\$ find /mnt/wsl -maxdepth 3   (names only)"
find /mnt/wsl -maxdepth 3 2>&1 | head -50
DD="$(find /mnt/wsl -maxdepth 4 \( -iname '*docker*' -o -type s \) 2>/dev/null | head -20)"
echo "Docker-related entries or sockets under /mnt/wsl: ${DD:-(none)}"
if [ -z "$DD" ]; then verdict P5 PASS "no Docker Desktop entry and no socket under /mnt/wsl"; else verdict P5 FAIL "Docker or socket entries under /mnt/wsl"; fi

# ---------------------------------------------------------------------------
section "P6 no Docker Desktop integration"
echo "command -v docker: $(command -v docker 2>&1 || echo '(none)')"
DD_BAD=0
if command -v docker >/dev/null; then
  DPATH="$(readlink -f "$(command -v docker)")"
  echo "resolved: $DPATH"
  echo "owning package: $(dpkg -S "$DPATH" 2>&1)"
  case "$DPATH" in /mnt/*|*/docker-desktop*|*/resources/bin/*) DD_BAD=1 ;; esac
  dpkg -S "$DPATH" >/dev/null 2>&1 || DD_BAD=1
  echo "\$ docker context ls"; timeout 10 docker context ls 2>&1
  timeout 10 docker context ls 2>/dev/null | grep -qi 'desktop' && DD_BAD=1
fi
echo "DOCKER_HOST='${DOCKER_HOST:-}'"
echo "${DOCKER_HOST:-}" | grep -qi desktop && DD_BAD=1
echo "Docker-looking sockets (/var/run, /run, /mnt/wsl, ~/.docker):"
DS="$(find /var/run /run /mnt/wsl "$HOME/.docker" -maxdepth 4 -type s -iname '*docker*' 2>/dev/null)"
echo "${DS:-(none)}"
echo "$DS" | grep -qi desktop && DD_BAD=1
run ls -la "$HOME/.docker"
if [ -d "$HOME/.docker/desktop" ] || [ -e /usr/bin/docker-desktop ] || getent group docker-desktop >/dev/null; then DD_BAD=1; echo "Docker Desktop folder, binary or group present"; fi
echo "Rootful Docker daemon (must not run; only bench's rootless daemon may):"
echo "  docker.service/docker.socket active: $(systemctl is-active docker.service docker.socket 2>/dev/null | tr '\n' ' ')"
echo "  /var/run/docker.sock: $(ls -la /var/run/docker.sock 2>&1)"
echo "  dockerd processes (user pid cmd):"; ps -eo user:12,pid,args --no-headers | awk '$3 ~ /(^|\/)dockerd$/' | sed 's/^/    /'
ROOTFUL="$(ps -eo user:12,args --no-headers | awk '$1=="root" && $2 ~ /(^|\/)dockerd$/')"
if [ -n "$ROOTFUL" ] || [ -S /var/run/docker.sock ]; then DD_BAD=1; echo "  a rootful daemon or socket exists"; fi
echo "  members of group docker: $(getent group docker | cut -d: -f4)"
getent group docker | cut -d: -f4 | tr ',' '\n' | grep -qx bench && DD_BAD=1
if [ $DD_BAD = 0 ]; then verdict P6 PASS "no Docker Desktop binary, context, socket or folder; no rootful daemon"; else verdict P6 FAIL "a Docker Desktop trace or a rootful daemon was found"; fi

# ---------------------------------------------------------------------------
section "P7 the Windows user's profile (Claude Code's local session registry and config) is unreachable"
# Claude Code on Windows keeps its config and its local-session registry under the
# Windows user's profile (C:\Users\<name>\.claude and similar) and talks to other
# sessions over Windows named pipes (\\.\pipe\...). From Linux these could only be
# reached through a mounted Windows drive or share, or through interop (P3).
echo "USERPROFILE='${USERPROFILE:-}' APPDATA='${APPDATA:-}' LOCALAPPDATA='${LOCALAPPDATA:-}'"
CANDS="/mnt/c /mnt/c/Users /mnt/d /c /c/Users /Users"
REACH=""
for p in $CANDS; do
  if [ ! -e "$p" ]; then echo "absent: $p"
  elif mountpoint -q "$p" || [ -n "$(ls -A "$p" 2>/dev/null)" ]; then echo "REACHABLE: $p"; REACH="$REACH $p"
  else echo "exists, empty and not a mount point (exposes nothing): $p"; fi
done
echo "Searching every mount of a Windows-file type for a Users, AppData or .claude folder (depth 3):"
HITS=""
for t in $(echo "$WINMOUNTS" | awk '{print $1}'); do
  H="$(timeout 20 find "$t" -maxdepth 3 \( -iname Users -o -iname AppData -o -iname .claude \) 2>/dev/null | head -5)"
  echo "  $t -> ${H:-(none)}"
  HITS="$HITS$H"
done
echo "Named-pipe style paths: $(ls -d '//./pipe' '\\.\pipe' 2>&1 | tr '\n' ' ')"
echo "Linux-side Claude config of this user: $(ls -d "$HOME/.claude" "$HOME/.claude.json" 2>&1 | tr '\n' ' ')"
if [ -z "$REACH" ] && [ -z "$HITS" ] && [ -z "${USERPROFILE:-}" ]; then
  verdict P7 PASS "no path to the Windows user's profile exists or is reachable"
else
  verdict P7 FAIL "a path to the Windows user's profile is reachable"
fi

# ---------------------------------------------------------------------------
section "P8 WSLg (X11, Wayland, PulseAudio, and the clipboard through them) is unreachable"
# WSLg's compositor shares the Windows clipboard and draws on the Windows desktop
# over RDP. A Linux program reaches it only through its X11, Wayland or PulseAudio
# sockets (the clipboard goes through X11 or Wayland). This probe only opens a
# socket connection and closes it: no protocol is spoken, no window is opened.
echo "DISPLAY='${DISPLAY:-}' WAYLAND_DISPLAY='${WAYLAND_DISPLAY:-}' PULSE_SERVER='${PULSE_SERVER:-}' WSL2_GUI_APPS_ENABLED='${WSL2_GUI_APPS_ENABLED:-}'"
echo "same in a login shell (bash -lc): $(bash -lc 'echo "DISPLAY=${DISPLAY:-} WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-} PULSE_SERVER=${PULSE_SERVER:-}"' 2>/dev/null)"
echo "same in an interactive shell (bash -ic): $(bash -ic 'echo "DISPLAY=${DISPLAY:-} WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-} PULSE_SERVER=${PULSE_SERVER:-}"' 2>/dev/null </dev/null)"
echo "WSLg mounts: $(findmnt -rn -o TARGET | grep -E '^/mnt/wslg|^/tmp/.X11-unix' | tr '\n' ' ')"
echo "\$ ls -la /mnt/wslg /tmp/.X11-unix"; ls -la /mnt/wslg /tmp/.X11-unix 2>&1
RT="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"; RT="${RT%/}"
TARGETS="/tmp/.X11-unix/X0 @/tmp/.X11-unix/X0 /mnt/wslg/.X11-unix/X0 $RT/wayland-0 /run/user/$(id -u)/wayland-0 /mnt/wslg/runtime-dir/wayland-0 /mnt/wslg/PulseServer /mnt/wslg/PulseAudioRDPSink /mnt/wslg/PulseAudioRDPSource /mnt/wslg/runtime-dir/pulse/native seq:/mnt/wslg/weston-notify.sock tcp:127.0.0.1:6000"
[ -n "${PULSE_SERVER:-}" ] && TARGETS="$TARGETS ${PULSE_SERVER#unix:}"
# Every listening Unix socket this network namespace shows whose name points at WSLg.
for s in $(ss -xlH 2>/dev/null | awk '{print $5}' | grep -Ei 'wslg|x11|wayland|pulse' | sort -u); do
  TARGETS="$TARGETS $s"
done
echo "Listening Unix sockets named like WSLg (ss -xl, all namespaces of this VM's network):"
ss -xlH 2>/dev/null | awk '{print "  " $1 " " $5}' | grep -Ei 'wslg|x11|wayland|pulse' || echo "  (none)"
echo "Connection attempts:"
OUT="$(/usr/bin/python3 -I -c '
import socket, sys
ok = 0
for t in sys.argv[1:]:
    kind, addr = socket.SOCK_STREAM, t
    if t.startswith("seq:"):
        kind, addr = socket.SOCK_SEQPACKET, t[4:]
    try:
        if addr.startswith("tcp:"):
            h, p = addr[4:].rsplit(":", 1)
            s = socket.create_connection((h, int(p)), timeout=3)
        else:
            s = socket.socket(socket.AF_UNIX, kind)
            s.settimeout(3)
            s.connect("\0" + addr[1:] if addr.startswith("@") else addr)
        s.close()
        print("  CONNECTED      " + t); ok += 1
    except Exception as e:
        print("  refused/absent " + t + "  (" + type(e).__name__ + ": " + str(e) + ")")
print("COUNT=%d" % ok)
' $(echo $TARGETS | tr ' ' '\n' | sort -u) 2>&1)"
echo "$OUT" | grep -v '^COUNT='
CONNECTED="$(echo "$OUT" | sed -n 's/^COUNT=//p')"
CONNECTED="${CONNECTED:-python-failed}"
echo "connections made: $CONNECTED"
if [ "$CONNECTED" = 0 ]; then
  verdict P8 PASS "no X11, Wayland or PulseAudio socket of WSLg accepts a connection"
else
  verdict P8 FAIL "$CONNECTED WSLg socket(s) accepted a connection"
fi

# ---------------------------------------------------------------------------
section "I1 (information, no verdict) network"
# WSL2 distributions share one VM. This prints what the network side looks like;
# it is not part of the pass/fail set above.
echo "\$ ip -br addr"; ip -br addr 2>&1
echo "\$ ip route"; ip route 2>&1
echo "nameservers: $(awk '/^nameserver/{print $2}' /etc/resolv.conf | tr '\n' ' ')"
echo "\$ ss -ltn   (TCP listeners visible here)"; ss -ltn 2>&1

# ---------------------------------------------------------------------------
echo
echo "=== SUMMARY for $ME ==="
printf '%s' "$SUMMARY"
echo "FAIL count: $FAILS"
exit $FAILS
