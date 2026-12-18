# Lane P1: the environment script

Brief `atrio-20261218-5`, part 2, opened by the CTO's scope `atrio-20261218-5/cto/4` on the CEO's raise of
2026-12-18 (ATRIO `board/decisions/2026-12-18-grant-raise-atrio-20261218-5.md`).

**What:** one re-runnable script, built on `machine/`, that sets up and checks the Linux environment the runs use:
tools and versions pinned; each benchmark's data fetched and checked against its published checksums; the isolation
check's OS half run. It names what waits for ATRIO item 48 and for a paid session (the Claude Code half of the
isolation check). README's stale line ("What is here today": the survey reviewed) is fixed in the same lane.

**Done when:** the script runs clean with its evidence in this file, merged on a fresh review.

**Estimate:** 10.9M central, 16.4M buffered (`board/plans/next-brief.md`, section 5). Stop and report at 16.4M.

**Steps:** plan (a worker) -> short plan review (a fresh reviewer) -> build on `issue/p1-env-script` -> clean run
with evidence -> fresh review -> fix rounds, one finding per agent -> merge.

## Log

- 2026-12-18: lane opened by the bench TL in a fresh window.

## Plan

Written 2026-12-18 by the plan worker. Nothing was installed or changed. "Seen" means a read-only command run
that day: in the distribution as `bench` (stdin-fed, as `machine/README.md` does), or `curl` from the host against the
public Hugging Face and Zenodo APIs. **GUESS** marks an inference.

### 1. The script, where it lives, who runs what

- **`machine/env.sh`**, run on the host from the repository root in Git Bash: `bash machine/env.sh [--check]`. It is
  the one entry point. It streams two in-distribution parts by stdin (no Windows drive is mounted), the way
  `machine/README.md` "Rebuild" does: `machine/env-root.sh` (`wsl.exe -d atrio-bench -u root -- bash -s`) and
  `machine/env-bench.sh` (`-u bench`), and runs `machine/stage-winexe.sh` and `machine/isolation-check.sh` unchanged.
  Every pin lives in one new file, **`machine/env.pins`** (shell `KEY=value` lines, each with its source as a comment),
  which `env.sh` prepends to each part's stdin.
- **As bench (everything it can):** version checks, the venv, every fetch and checksum, the isolation check's bench
  run, the cap readout, the key and hygiene counts.
- **As root, only:** (a) `apt-get install` of the pinned `python3.12-venv` (seen: `python3-venv` not installed,
  `ensurepip` missing, so `bench` cannot make a venv) and of `shellcheck` for the test (section 7); (b) `apt-mark hold`
  on the Docker packages, because `02-docker-root.sh` installs whatever is newest and nothing stops an upgrade;
  (c) the isolation check's root half, which `machine/README.md` step 3 requires; (d) `stage-winexe.sh` writes
  `/tmp/winexe` as root today, kept as is.
- **Idempotent, check-then-act:** each step first checks (`dpkg-query`, `sha256sum`, `git rev-parse`) and acts only on
  a mismatch; each result line says `kept` or `changed`. A second run must report zero `changed`.

### 2. Pins

| Tool / item | Pin | Source | Exists or new |
|---|---|---|---|
| Ubuntu | 24.04.5 LTS, kernel 6.6.87.2-microsoft-standard-WSL2 | seen (`/etc/os-release`, `uname -r`); 24.04 in `machine/README.md` | exists (checked, not enforced: kernel is the host's WSL) |
| Docker Engine, CLI, rootless extras | 5:29.10.2-1~ubuntu.24.04~noble | `machine/results/step4-02-docker-root.txt` L288-290; seen again | **new as a pin** (02 installs latest); held |
| containerd.io / buildx / compose | 2.4.3-1~… / 0.39.1-1~… / 5.8.1-1~… | same file L286, L287, L291 | new as a pin; held |
| Claude Code | 2.1.345 | `machine/05-cc-cli.sh` L7; seen (`readlink ~/.local/bin/claude`; `claude` itself not started) | exists; WAITS the v2.7 pin (CTO decision (4)) |
| Python | 3.12.3-0ubuntu2.1 (driver needs >= 3.12) | seen (`dpkg-query`); `driver/README.md` L13 | new as a pin |
| git, curl | 1:2.43.0-1ubuntu7.3; 8.5.0-2ubuntu10.16 | seen (`dpkg-query`) | new as pins |
| python3.12-venv, shellcheck | the noble version current at build time, recorded in `env.pins` | GUESS: not yet read | new |
| `docker` and `pyarrow` Python packages (scorer; parquet to JSONL) | versions read from SWE-Edit's requirements at `cdf4907` if it pins them, else the build's choice; installed with `pip --require-hashes` (PyPI publishes each file's sha256) | not yet read; `docker` package missing (seen) | new |

### 3. The data

**No benchmark's authors publish a checksum file** in any source read (`research/*.md`; runbook section 2 already
says "not found"). What *is* published is the **host's** content hash per file. The script checks those and also
records its own sha256, labelled "ours, not published".

- **ChainSWE (main).** Four parquet files from `https://huggingface.co/datasets/C-lister/ChainSWE/resolve/<sha>/data/<split>.parquet`
  at the full revision `dcaa484eca5b38caca71420712b1b194c1235d6e` (seen: HF API `/revision/dcaa484`; configs hold
  only the short `dcaa484`, `configs/benchmarks/chainswe.json` L6). Checked against the hub's LFS sha256 for that
  revision (seen: HF API `/tree/dcaa484`): `len_3` e959bd48…5c11 (3,701,347 B), `len_4` bf8e7d04…d333 (3,690,411 B),
  `len_5` b0ef18f3…6bfa (4,403,235 B), `unique` f7de0d66…55fe (7,959,933 B); the full hashes go into `env.pins`.
  Then each split converted to JSONL (what the driver reads), its sha256 recorded as ours, and the row count checked
  against `research/chainswe.md`. The scorer: `git clone` of `C-lister/SWE-Edit`, checkout and `git rev-parse HEAD` ==
  `cdf49074401c801606e2203d5b1a96823643e1e9` (`chainswe.json` L10); a git commit is content-addressed.
  **Task images are not pulled:** 334.9 GB compressed for `unique` alone (runbook section 2); their pull and digest
  record are L4's sweep. P1 reports them as `WAITS L4`.
- **SWE-EVO (secondary).** `SWE-EVO/hf_dataset/test/data-00000-of-00001.arrow` from `Fsoft-AIC/SWE-EVO` at
  `77310c70d3648d6815f6a7555ecc492bc28c44ec` (the revision `research/swe-evo.md` L9 read; full sha seen via HF API),
  checked against the hub's LFS sha256 `9e571749…46ba`, 7,754,624 B (seen). 7.8 MB: cheap. Its configuration still
  has `dataset_revision` and `code_commit` OPEN (`configs/benchmarks/swe-evo.json`); P1 records this revision as "the
  study's", not as the configuration's. The code repository is not cloned (no adapter yet). The data's licence
  conflict (Apache-2.0 tag against MIT text, `research/swe-evo.md` L26-29) does not stop a private fetch; it stops
  republishing. Nothing fetched is committed.
- **ICAE-Bench: not fetched. Recommended.** Two reasons: the licence goes to the CEO before L8 (CTO decision (5),
  `board/state/tl.md`), and the gated bundle must never sit where an agent-under-test can reach it, which L7 has yet
  to settle (`research/icae-bench.md` L237-260). P1 only reads the four Zenodo records' metadata and records the
  **published md5** each carries (seen for 21076652: `md5:710cd23cec8bb2b8a6acf88549dd13ed`), so the later fetch has
  its expected values. Status `WAITS CEO (licence), L7 (layout)`.
- **Where the data goes:** `/home/bench/data/<benchmark>/<revision>/`, mode 700. It holds gold patches and hidden
  tests, so it is never bind-mounted into a task container (the driver copies only the problem statement in).

### 4. The isolation check's OS half

`stage-winexe.sh`, then `isolation-check.sh` fed as `bench` and as `root`, unchanged (`machine/README.md` step 3).
Probes P1 to P9 (P9 SKIP as root), I1 information only. **Pass:** exit code 0 as bench and as root (exit code = FAIL
count, `isolation-check.sh` header), as at `board/lanes/a2-isolation-full.md`. Plus a read-only cap readout as bench:
`memory.max`, `memory.swap.max`, `cpu.max`, `pids.max` of `user-1000.slice` equal to `03-limits.sh`'s values.
`verify-caps.sh` is **not** run: its memory test OOM-kills the scope (its own header).

### 5. The output

`env.sh` writes `machine/results/env-<UTC yyyymmddThhmmssZ>.tsv`, one line per check:
`check<TAB>PASS|FAIL|WAITS|SKIP<TAB>kept|changed|-<TAB>evidence` (a version string, a hash, a probe summary line), then
`FAIL count: N`; exit code = N. Only the isolation check's SUMMARY lines go in, not its raw output (I1 prints
addresses and nameservers). The raw logs stay in the distribution under `~/env-logs/`. Before writing, the host side
counts, and prints **only counts**, which must all be 0: `sk-ant-` in the output; Windows-path patterns (`C:\`,
`/mnt/c`, `\Users\`); and the Windows host's name, taken from the host environment and never printed. Inside the
distribution, as bench: the number of environment variables whose name matches `ANTHROPIC.*KEY` or whose value starts
with `sk-ant-` (must be 0); and `grep -rlc 'sk-ant-'` over the data folder, piped to `wc -l` (must be 0).
`~/.claude*` is never read.

### 6. What it names as WAITING

`WAITS item 48`: ATRIO installed and checked on Linux (the ATRIO arm's tooling). `WAITS paid session`: the isolation
check's Claude Code half (`board/lanes/a2-isolation-full.md`), and the run on the v2.7 Claude Code pin with its
positive control (L2). `WAITS CEO`: ICAE-Bench's licence (and its data, behind L7). `WAITS L4`: task image pulls
and digests. Shown as OPEN, not WAITS: ChainSWE's canonical split.

### 7. The test

(1) `bash -n` and `shellcheck` on every new script (shellcheck is on neither the host nor the distribution, seen; the
root part installs it, pinned). (2) `--check`: no install, no download, no write; each line says what it *would*
change. (3) A first run, then a second: the second shows zero `changed` and the same hashes. (4) One planted
mismatch on a copy (a truncated parquet in a scratch folder) must FAIL its check. All four with output in this file.

### 8. Risks and open points

1. **The lane's "published checksums" do not exist as such.** Recommend: accept host hashes (HF LFS sha256, Zenodo
   md5, git commits) plus our own sha256, and say so in the runbook (its section 2 OPEN line closes here).
2. **The configs carry the short `dcaa484`.** Recommend: `env.pins` carries the full sha; P2 owns whether configs do.
3. **Parquet to JSONL needs `pyarrow`** (not stdlib). The other way, the datasets-server `/rows` API, is paginated
   and not content-addressed. Recommend parquet + pyarrow in the venv, hash-pinned.
4. **Docker can drift** under a later `apt upgrade`. Recommend `apt-mark hold`, checked each run.
5. **The Claude Code pin moves at v2.7.** Recommend one `CC_VERSION` in `env.pins`, read by `05-cc-cli.sh` too, in a
   later lane, not this one.
6. **The data is a leak source** (gold patches, hidden tests). Recommend mode 700 and a check that no running
   container mounts it.
7. **Hub downloads may redirect** (xet/CDN). Recommend `curl -fL --retry 3`, with the hash check as the only judge.

**Token estimate for the build (GUESS, from the lane's own pricing method):** build 35 calls x 90k = 3.2M; clean run
with evidence 15 x 100k = 1.5M; plan review 0.7M; fresh review 2.2M; 2 fixes x 1.0M = 2.0M. With this plan (0.7M),
**10.3M central, 15.5M buffered (x1.5)**, inside the lane's 10.9M / 16.4M.

**README.** In the same branch, `README.md` "What is here today" (L14-15: "It has not been reviewed yet. A review is
under way") becomes: the survey was reviewed claim by claim, and its record is `board/reviews/b0-duet-survey.md`.
The paragraph at L23-24 ("which is why it is being reviewed now") is updated to match.

## Log (continued)

- 2026-12-18: plan reviewed, FAIL on one blocking finding (Ubuntu pins not held), eight minors:
  `board/reviews/p1-env-script-plan.md`. The TL's disposition there; the build carries every finding. ICAE-Bench's
  data is not fetched in P1, accepted by the TL on the record (see the review's finding 6).
- 2026-12-18: built on `issue/p1-env-script` (`machine/env.sh`, `env-root.sh`, `env-bench.sh`, `env.pins`,
  `env-requirements.lock`); reviewed (PASS-WITH-MINORS), minors folded, delta reviewed (PASS-WITH-MINORS), its two
  minors folded by the TL; merged at `3179faf`. Reviews: `board/reviews/p1-env-script.md`.

## Evidence (the clean run)

From `machine/results/` at the merge:
- `env-20261218T214521Z.tsv`, the apply run: PASS 83, FAIL 1 (expected), WAITS 5, SKIP 2, 0 changes, exit 0.
- `env-20261218T215211Z-check.tsv`, `--check` at `b5c6e85`: the same counts, exit 0.
- `env-20261218T214811Z-check-negative.tsv`: one byte appended to SWE-EVO's file gave FAIL "wrong hash", exit 1; the
  file was restored to its pin, shown "kept" by the check run after it.
- The one FAIL, marked EXPECTED: root can mount `C:` by hand (`isolation-root:P2`), the residual risk recorded in
  `board/lanes/a2-isolation-full.md`. Every leak count 0.
- WAITS: Claude Code inside the task image (L4); the task images (L4); ICAE-Bench's data (the CEO's licence word, L7);
  ATRIO on Linux (item 48); the isolation check's Claude Code half (a paid session). SKIP: root's P9; ChainSWE's
  canonical split (open in `configs/`).
- Changes in the distribution: `python3.12-venv` installed by root, which moved python3.12 from 0ubuntu0.16 to
  0ubuntu0.19 and three unheld dependencies; 18 packages held; as bench: the data, SWE-Edit at `cdf4907`, the scorer's
  venv, a checksum-verified shellcheck in a scratch folder.

**Spend:** 13.1M measured (the TL's window 3.6M, plan 1.7M, plan review 0.5M, build 4.7M, review 0.7M, fixes 1.5M,
delta review 0.5M) against 10.9M central and the 16.4M stop: 1.2x.
