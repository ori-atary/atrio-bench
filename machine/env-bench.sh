#!/bin/bash
# The bench part of machine/env.sh. Do not run it alone: env.sh streams it by stdin,
#   (MODE=...; LOCK_B64=...; machine/env.pins; this file) | wsl.exe -d atrio-bench -u bench -- bash -s
# Everything bench can do: version checks, the scorer's venv (pip --require-hashes), each
# benchmark's data fetched and checked against the host's published hash, the scorer's repository
# at its commit, the pinned shellcheck in a scratch folder, the caps readout, the key counts.
# Check-then-act: each step acts only on a mismatch. MODE=check changes nothing (it only reads,
# including the public APIs it compares against).
# Never reads ~/.claude* and never starts claude. Prints counts, never a key.
# Output: one line per check, "R<TAB>check<TAB>PASS|FAIL|WAITS|SKIP<TAB>kept|changed|would-change|-<TAB>evidence".
# r() only prints and returns 0, so "test && r PASS ... || r FAIL ..." is if-then-else here.
# shellcheck disable=SC2015
set -uo pipefail
: "${MODE:?}" "${LOCK_B64:?}" "${VENV_DIR:?}"
r() { printf 'R\t%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$4"; }
apply() { [ "$MODE" = apply ]; }
DATA="$HOME/data"
LOGS="$HOME/env-logs"
SCRATCH="$HOME/scratch"
apply && mkdir -p "$LOGS"
LOG="$LOGS/env-bench.log"; apply || LOG=/dev/null
export PIP_DISABLE_PIP_VERSION_CHECK=1

# --- The operating system (checked, not enforced) ---
# shellcheck source=/dev/null
os=$(. /etc/os-release && echo "$PRETTY_NAME")
[ "$os" = "$OS_PRETTY" ] && r os PASS - "$os" || r os FAIL - "'$os', pinned '$OS_PRETTY'"
k=$(uname -r)
[ "$k" = "$KERNEL" ] && r kernel PASS - "$k (the host's WSL kernel; checked, not enforced)" || r kernel FAIL - "'$k', pinned '$KERNEL'"

# --- Claude Code in the distribution. Not the runs' pin: runs use the one inside the task image. ---
cc=$(readlink "$HOME/.local/bin/claude" 2>/dev/null); cc=${cc##*/}
[ "$cc" = "$CC_VERSION" ] && r claude-code-distribution PASS - "$cc (the distribution's binary, NOT the runs' pin; not started)" \
  || r claude-code-distribution FAIL - "'$cc', pinned $CC_VERSION (not started)"
r claude-code-in-task-image WAITS - "the pinned Claude Code inside the task image: lane L4"

# --- Data folder: mode 700 (gold patches and hidden tests; never mounted into a task container) ---
dirmode() { # $1 = dir, $2 = check name
  if [ -d "$1" ] && [ "$(stat -c %a "$1")" = 700 ]; then r "$2" PASS kept "mode 700"
  elif ! apply; then r "$2" FAIL would-change "would create or chmod 700"
  else mkdir -p "$1" && chmod 700 "$1" && r "$2" PASS changed "created or chmod 700"; fi
}
dirmode "$DATA" data-dir

# --- A file at a pinned hash: fetch only if absent or wrong; the hash is the only judge ---
fetch() { # $1 = check, $2 = dest, $3 = url, $4 = bytes, $5 = sha256
  local got was
  if [ -f "$2" ] && got=$(sha256sum "$2" | cut -d' ' -f1) && [ "$got" = "$5" ]; then
    r "$1" PASS kept "sha256 $5 = host's published hash; $(stat -c %s "$2") B"; return
  fi
  if [ -f "$2" ]; then was="wrong hash (was ${got:0:12}), re-fetched"; else was="absent, fetched"; fi
  if ! apply; then r "$1" FAIL would-change "${was%%,*}; would fetch"; return; fi
  mkdir -p "$(dirname "$2")"
  if ! curl -fsSL --retry 3 -o "$2.part" "$3" >>"$LOG" 2>&1; then rm -f "$2.part"; r "$1" FAIL - "download failed"; return; fi
  got=$(sha256sum "$2.part" | cut -d' ' -f1)
  if [ "$got" = "$5" ] && [ "$(stat -c %s "$2.part")" = "$4" ]; then
    mv "$2.part" "$2"; r "$1" PASS changed "$was; sha256 $5 = host's published hash; $4 B"
  else rm -f "$2.part"; r "$1" FAIL - "fetched sha256 $got, expected $5 (discarded)"; fi
}

# --- ChainSWE: four parquet files at the full revision ---
dirmode "$DATA/chainswe" data-dir-chainswe
for f in $CHAINSWE_FILES; do
  IFS=: read -r split bytes sha <<<"$f"
  fetch "chainswe:$split.parquet" "$DATA/chainswe/$CHAINSWE_REV/$split.parquet" \
    "https://huggingface.co/datasets/C-lister/ChainSWE/resolve/$CHAINSWE_REV/data/$split.parquet" "$bytes" "$sha"
done
r chainswe:split SKIP - "which split is canonical is OPEN in configs/benchmarks/chainswe.json (not P1's)"
r chainswe:task-images WAITS - "task image pulls and digests: lane L4 (334.9 GB compressed for unique)"

# --- The scorer's repository at its commit (a git commit is content-addressed) ---
SRC="$HOME/src/SWE-Edit"
head_ok() { [ -d "$SRC/.git" ] && [ "$(git -C "$SRC" rev-parse HEAD 2>/dev/null)" = "$SWEEDIT_COMMIT" ] \
  && [ -z "$(git -C "$SRC" status --porcelain 2>/dev/null)" ]; }
if head_ok; then r chainswe:scorer-repo PASS kept "HEAD $SWEEDIT_COMMIT, clean"
elif ! apply; then r chainswe:scorer-repo FAIL would-change "absent or not at the commit; would clone and check out"
else
  { [ -d "$SRC/.git" ] || git clone -q "$SWEEDIT_REPO" "$SRC"; } >>"$LOG" 2>&1
  git -C "$SRC" -c advice.detachedHead=false checkout -q "$SWEEDIT_COMMIT" >>"$LOG" 2>&1
  head_ok && r chainswe:scorer-repo PASS changed "cloned or checked out; HEAD $SWEEDIT_COMMIT, clean" \
    || r chainswe:scorer-repo FAIL - "HEAD is not $SWEEDIT_COMMIT or tree not clean"
fi

# --- The scorer's venv: python3.12 -m venv, then pip --require-hashes from the full lock ---
LOCK=$(echo "$LOCK_B64" | base64 -d)
want=$(echo "$LOCK" | sed -n 's/^\([A-Za-z0-9._-]*==[^ ]*\).*/\1/p' | tr 'A-Z_' 'a-z-' | sort)
have_pkgs() { "$VENV_DIR/bin/python" -m pip freeze 2>/dev/null | tr 'A-Z_' 'a-z-' | sort; }
if [ -x "$VENV_DIR/bin/python" ]; then r venv PASS kept "$("$VENV_DIR/bin/python" --version)"
elif ! apply; then r venv FAIL would-change "absent; would create with python3.12 -m venv"
elif python3.12 -m venv "$VENV_DIR" >>"$LOG" 2>&1; then r venv PASS changed "created; $("$VENV_DIR/bin/python" --version)"
else r venv FAIL - "python3.12 -m venv failed (is python3.12-venv installed?)"; fi
if [ -x "$VENV_DIR/bin/python" ] && [ "$(have_pkgs)" = "$want" ]; then
  r venv-packages PASS kept "$(echo "$want" | tr '\n' ' ')(every file hash-locked)"
elif ! apply; then r venv-packages FAIL would-change "would pip install --require-hashes from the lock"
elif [ -x "$VENV_DIR/bin/python" ] && "$VENV_DIR/bin/python" -m pip install -q --require-hashes --only-binary :all: \
      -r <(echo "$LOCK") >>"$LOG" 2>&1 && [ "$(have_pkgs)" = "$want" ]; then
  r venv-packages PASS changed "pip install --require-hashes: $(echo "$want" | tr '\n' ' ')"
else r venv-packages FAIL - "pip install --require-hashes failed or the set differs from the lock"; fi
if [ -x "$VENV_DIR/bin/python" ] && "$VENV_DIR/bin/python" -c 'import docker, unidiff' 2>/dev/null; then
  r venv-imports PASS - "import docker, unidiff (the scorer's two non-stdlib imports)"
else r venv-imports FAIL - "import docker, unidiff failed"; fi

# --- SWE-EVO: one arrow file at the study's revision ---
dirmode "$DATA/swe-evo" data-dir-swe-evo
fetch "swe-evo:${SWEEVO_PATH##*/}" "$DATA/swe-evo/$SWEEVO_REV/${SWEEVO_PATH##*/}" \
  "https://huggingface.co/datasets/Fsoft-AIC/SWE-EVO/resolve/$SWEEVO_REV/$SWEEVO_PATH" "$SWEEVO_BYTES" "$SWEEVO_SHA256"

# --- ICAE-Bench: not fetched; the published md5 of each Zenodo record is re-read and compared ---
for rec in $ICAE_RECORDS; do
  IFS=: read -r id file md5 <<<"$rec"
  pub=$(curl -fsSL --retry 3 "https://zenodo.org/api/records/$id" 2>/dev/null | python3 -c '
import json, sys
d = json.load(sys.stdin)
print(" ".join(f["checksum"] for f in d["files"] if f["key"] == sys.argv[1]))' "$file" 2>/dev/null)
  if [ "$pub" = "md5:$md5" ]; then r "icae:zenodo-$id" PASS - "published $pub for $file recorded (data not fetched)"
  else r "icae:zenodo-$id" FAIL - "published '${pub:-unreadable}' for $file, recorded md5:$md5"; fi
done
r icae:data WAITS - "ICAE-Bench data not fetched: licence to the CEO; the gated bundle's layout is lane L7's"

# --- shellcheck for the test: pinned static binary, checksum-verified, in a scratch folder ---
SC="$SCRATCH/shellcheck-$SC_VERSION/shellcheck"
if [ -x "$SC" ]; then r shellcheck-binary PASS kept "$("$SC" --version | awk '/^version:/{print $2}') in a scratch folder"
elif ! apply; then r shellcheck-binary FAIL would-change "absent; would fetch $SC_VERSION and check its sha256"
else
  mkdir -p "$SCRATCH"; tb="$SCRATCH/shellcheck-$SC_VERSION.tar.xz"
  if curl -fsSL --retry 3 -o "$tb" "$SC_URL" >>"$LOG" 2>&1 && [ "$(sha256sum "$tb" | cut -d' ' -f1)" = "$SC_SHA256" ] \
     && tar -xJf "$tb" -C "$SCRATCH" && rm -f "$tb" && [ -x "$SC" ]; then
    r shellcheck-binary PASS changed "fetched $SC_VERSION, sha256 = the release's published digest"
  else rm -f "$tb"; r shellcheck-binary FAIL - "fetch, checksum or unpack failed"; fi
fi

# --- The caps of user-1000.slice (read only; verify-caps.sh is not run: it OOM-kills its scope) ---
S=/sys/fs/cgroup/user.slice/user-1000.slice
caps="memory.max=$(cat $S/memory.max) memory.swap.max=$(cat $S/memory.swap.max) cpu.max=$(cat $S/cpu.max) pids.max=$(cat $S/pids.max)"
[ "$caps" = "memory.max=$CAP_MEMORY_MAX memory.swap.max=$CAP_SWAP_MAX cpu.max=$CAP_CPU_MAX pids.max=$CAP_PIDS_MAX" ] \
  && r caps PASS - "$caps" || r caps FAIL - "$caps"

# --- Key hygiene, counts only ---
n_env=$(env | awk -F= '$1 ~ /ANTHROPIC.*KEY/ || $2 ~ /^sk-ant-/' | wc -l)
[ "$n_env" = 0 ] && r key-env PASS - "environment variables named ANTHROPIC*KEY or valued with the key prefix: $n_env" \
  || r key-env FAIL - "environment variables named ANTHROPIC*KEY or valued with the key prefix: $n_env"
n_files=0
for d in "$DATA" "$HOME/src" "$LOGS" "$SCRATCH"; do
  [ -d "$d" ] && n_files=$((n_files + $(grep -rl 'sk-ant-' "$d" 2>/dev/null | wc -l)))
done
[ "$n_files" = 0 ] && r key-files PASS - "files holding the key prefix under data, src, env-logs, scratch: $n_files" \
  || r key-files FAIL - "files holding the key prefix under data, src, env-logs, scratch: $n_files"

# Last: the completion row. env.sh reports a FAIL if it is missing (the part stopped early).
r bench-complete PASS - "the part ran to its end"
