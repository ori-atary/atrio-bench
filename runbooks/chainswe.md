# Runbook: ChainSWE, from a clean machine to a scored result

ChainSWE is the benchmark's main benchmark (consult `atrio-20261217-2`, decision 3; `research/chainswe.md`). This
runbook says how a run of it goes, step by step, on each of the three arms: plain Claude Code, the standardized single
agent, and ATRIO.

**Status. Nothing in this runbook has run.** No ChainSWE task has gone through a real container, and the scorer has not
been run (`board/lanes/d2-chainswe.md`, "What is NOT proven"). The driver is unit-tested on fakes only
(`board/reports/final-report.md`). Nothing here is a result.

**How to read it.**
- Every fact names its source: a file in this repository, or an ATRIO document cited by its id (for example "consult
  `atrio-20261217-2`", the accepted design of the benchmark).
- **GUESS** marks an estimate. It says how it was derived and what will replace it.
- **OPEN** marks a value no source fixes yet. It names who sets it and at which gate.
- Every figure is in tokens: every call's tokens, cache reads included, the unit this repository measures in
  (`board/plans/next-brief.md`, header). "M" is a million tokens, "B" a billion.
- A dollar cap appears only as a harness flag (`--max-budget-usd`, the driver's `max_budget_usd`), never with a value.

## 1. Prerequisites: what exists today, and what does not

| Need | State today | Source |
|---|---|---|
| The Linux machine: a WSL2 distribution (Ubuntu 24.04) on a Windows 11 host, cut off from the Windows side; a user `bench` with no sudo; rootless Docker; a capped slice for `bench`; Claude Code at one pinned version, no auto-update | **Exists**, rebuilt by the scripts in `machine/`, in the order `machine/README.md` gives ("Rebuild") | `machine/README.md` |
| The isolation check (`machine/isolation-check.sh`, probes P1 to P9; its exit code is the number of FAILs) | **Passed**, both halves: the OS half and the Claude Code half | `board/lanes/a2-isolation-full.md` |
| The pinned Claude Code version | 2.1.345 today (`machine/05-cc-cli.sh`). One version is pinned at the v2.7 tag (it may differ from 2.1.345); see section 8 | The CTO's decision on open question 4 of `board/plans/next-brief.md` (`board/state/tl.md`, "The CTO's decisions in brief `atrio-20261218-5`", `cto/2`) |
| The log clean-up (`machine/08-clear-host-from-logs.sh`) | **Not yet run** | `machine/README.md`; `board/reports/final-report.md` |
| The environment script: one re-runnable script that pins tools and versions, fetches and checks each benchmark's data, and runs the isolation check's OS half | **Not built.** It is lane P1 of brief `atrio-20261218-5`, part 2, and is not yet granted: it waits for the CEO's word on raising part 2 | `board/plans/next-brief.md`, section 5; `board/state/tl.md`, `cto/2` |
| The driver (`driver/`) and ChainSWE's adapter (`driver/benchmarks/chainswe.py`) | **Merged, tested on fakes only** (100 unit tests). Python 3.12 or later, standard library only | `driver/README.md`; `board/reports/final-report.md` |
| The configurations (`configs/`) | **Being written** in parallel (lane P2) | `board/plans/next-brief.md`, section 5 |
| The scripted CEO's user agent; the third arm's `CLAUDE.md` | **Not built** (lane P4 of part 2, or the next brief) | `board/plans/next-brief.md`, sections 2 and 5 |
| The ATRIO arm run headless | **Not possible yet:** ATRIO does not run on Linux (backlog item 48) | `board/plans/next-brief.md`, section 4 |

**Machine size.** The caps in `machine/03-limits.sh` were set for a host of 20 logical processors and about 31 GiB of
memory, about half of each (`machine/README.md`). ChainSWE's paper ran 4 evaluations at once on 32 cores and 64 GB.
**GUESS** (the survey review's): about 16 GB of memory per run, from 64 GB shared by 4 runs. Disk per run is not
stated anywhere (`research/chainswe.md`, "What one task's run needs").

## 2. The data

Three things are fetched. Each is pinned, and its pin is recorded with the run.

1. **The dataset** `C-lister/ChainSWE` on Hugging Face, card revision `dcaa484` (MIT licence, 19.8 MB of parquet
   files). Fetch the rows of one split from the datasets-server `/rows` API, or the parquet files at `dcaa484`, and
   save them as JSONL, one row per line (`board/lanes/d2-chainswe.md`, integration step 1; `research/chainswe.md`,
   "Where it is"). The split is a value of the chain's configuration (`split`) and is recorded; the revision is
   `dataset_revision`, by default `dcaa484` (`driver/README.md`, "ChainSWE").
2. **The scorer:** a checkout of `C-lister/SWE-Edit` at commit `cdf4907` (in full,
   `cdf49074401c801606e2203d5b1a96823643e1e9`). Check it with `git rev-parse HEAD` before scoring
   (`board/lanes/d2-chainswe.md`, integration step 3).
3. **The task images:** one Docker image per sequence, named in the row's `docker_image`, all linux/amd64 on Docker
   Hub. Pull each by name, then record its digest; the run uses the image pinned by that digest
   (`board/lanes/d2-chainswe.md`, integration step 2). Compressed sizes: 0.45 to 8.63 GB per image; 334.9 GB summed
   over the `unique` split's 213 images, 397.8 GB over the three length splits' 249 (`research/chainswe.md`, read from
   the registry's API on 2026-12-17; GB is 10^9 bytes). **GUESS:** a full pull downloads less, since images share
   base layers, and takes more on disk; neither is measured.

**The checks.**
- The driver checks every field of a row when it loads it, refuses a truncated `/rows` answer, and records the
  sequence's `sequence_sha256` (`driver/README.md`, "Tasks"; `board/lanes/d2-chainswe.md`, integration step 1).
- **Published checksums: not found in the sources read so far.** The study and the lane file pin the dataset by its
  card revision and the scorer by its commit; they name no checksum file the authors publish. Which checksums the
  environment script checks against, and where it reads them, is **OPEN**: lane P1 sets it, and its review fixes it.
- **OPEN, the split.** Which split is canonical is not settled: the paper's 100 chains and 304 bugs do not match the
  card's 376 sequences and 1,504 fixes (`research/chainswe.md`, "Open questions"). The task count is also open
  (consult `atrio-20261217-2`, "Not answered here"). Set before the pilot; no source names who sets it
  (`method/preregistration-draft.md`, "Values still open").
- **OPEN, how many images pass the leak checks.** Only the dry run and a sweep over the split's images will tell
  (`board/lanes/d2-chainswe.md`, "What is NOT proven").

## 3. The configurations

The configurations live in `configs/`, written in parallel with this runbook (lane P2). Read `configs/README.md`
first. It holds:
- one file per arm, `configs/arms/<arm>.json`;
- ChainSWE's own, `configs/benchmarks/chainswe.json`;
- the smoke run's chain templates, `configs/chains/chainswe-smoke-<arm>.json` (one per arm, in the shape of
  `CHAIN.json`, read by `parse_chain_config`).

The dry run has no file in `configs/`; lane L5 writes it from the plain template.

A configuration holds only the values the accepted design fixes (brief `atrio-20261218-5`, part 2). A run's
configuration loads through the driver's own parser: `driver/config.py` for a single run, and `parse_chain_config` in
`driver/benchmarks/chainswe.py` for a ChainSWE chain. A configuration that holds the API key is refused.

**The chain's keys** (`driver/README.md`, "ChainSWE"): `chain_id`, `dataset_file`, `split`, `dataset_revision`,
`continuous_id`, `arm`, `arm_kind` (`single` for both single arms, `atrio` for ATRIO), `mode` (default and only built
value `sequential`), `model`, `permission_mode`, `container_user` (never root), `step_wall_clock_limit_s`,
`token_safety_stop` and `max_budget_usd` (both for the whole chain), and optional keys. The driver refuses an unset
`token_safety_stop` unless `smoke_run` is true. Every `{"OPEN": ...}` value must be replaced before a run: both
loaders refuse it (`configs/README.md`).

**Values the configurations cannot hold yet** (each **OPEN**; `method/preregistration-draft.md`, "Values still open";
the rows for `permission_mode`, `container_user` and `max_budget_usd` are from `configs/README.md`). The full list,
with each field, is `configs/README.md`, "Values left open".

| Value | Who sets it | When |
|---|---|---|
| The model tier, one for every seat and every arm | No source names the setter | Before the first run; the dry run uses the cheapest tier (`board/plans/next-brief.md`, L5) |
| The permission mode (`permission_mode`) | Not named; the design fixes only that permissions come from settings, never from a prompt; the plan's L9 | Before the first run; gate 2 |
| The agent's container user, never root (`container_user`) | Not named; inferred to fall under the plan's L9 ("each arm's frozen configuration") | Before the first run |
| The print-mode spend backstop (`max_budget_usd`) | Not named; the design calls it "only a backstop, reported in tokens" and gives no value | Not stated in the sources. Both loaders require a positive value before any run (`configs/README.md`, "What the driver's configuration cannot yet say") |
| ATRIO's frozen release tag | Not named in the sources; decision 6 fixes the rule (the first tag that runs on Linux and holds v2.7) | Smoke run preparation (L9); unchanged until the main run ends |
| Claude Code's frozen version | The CTO's decision on open question 4 (`board/state/tl.md`, "The CTO's decisions in brief `atrio-20261218-5`", `cto/2`): one version pinned at the v2.7 tag | Lane L2 of the next brief |
| The token safety stop | No source names the setter | Set far above measured normal use, after the smoke run (consult, "Forward lines") |
| The wall-clock limit per run | No source names value or setter | Not stated; the dry run uses the runner's 1800 s per step |
| The task ids | No source names the setter | Before the first run; the smoke run's 3 tasks in L9 |
| The scripted CEO's records and their hash | Written by a fresh session that has not read ATRIO's skills; reviewed for leaks by the CTO; frozen and hashed | Before the first run |

## 4. How the driver is started

The driver runs inside the distribution, as `bench`, from the repository root (`driver/README.md`; `driver/__main__.py`).

```
python3 -m driver chainswe run --config CHAIN.json --runs-dir runs --key-env NAME_OF_KEY_VARIABLE
```

1. **The key.** The driver reads the API key from its own environment variable, whose *name* is given with
   `--key-env`. No key and no key file path is ever written on the command line or in a configuration
   (`driver/__main__.py`, docstring).
2. **One chain, one container.** The driver starts the sequence's image once, makes the task repository leak-free
   before any session (history rebuilt as one commit; no other copy of the base commit; no hidden test or fix already
   in the tree), then runs each bug as one step, in order. Each step's prompt is the bug's `problem_statement`,
   verbatim, the same for every arm (`driver/README.md`, "ChainSWE").
3. **Each launch** is `claude -p` in stream-json, with the model and what is left of the chain's dollar backstop as
   `--max-budget-usd` (`driver/README.md`, "What the run does").
4. **Who starts a paid launch.** A guard on the machine lets only the bench TL start Claude Code, and only with a
   spend backstop (`board/lanes/a2-isolation-full.md`, "Half 2"). Whether that guard also catches the driver's
   launches inside containers is not checked. So, under the CTO's decision on open question 3 of
   `board/plans/next-brief.md` (`board/state/tl.md`, "The CTO's decisions in brief `atrio-20261218-5`", `cto/2`): **the bench TL starts each paid launch itself**, with `--max-budget-usd` set; workers
   prepare the configuration and read the records, and never start a session.

## 5. How a run stops

**Each step** stops at the first of: the session's own end with a clean result (the plain arm); the wall-clock limit;
the token safety stop, which the driver sums itself; the ATRIO arm's acceptance (lane D3, not built); the dollar
backstop; an error result; a session with no result; an interruption (`driver/README.md`, "What the run does").

**The chain** goes on after a step stopped by `session_end`, `task_accepted` or `wall_clock`, as ChainSWE's runner goes
on after a timeout. Any other stop ends the chain; the bugs not run get an empty patch, which the scorer fails. A step
whose leftover processes cannot be cleared is marked `unverified` and its patch is not taken
(`board/lanes/d2-chainswe.md`, "Choices" and fix round 1).

**The design's stop rule per run:** the first of the CTO recording the task accepted, the safety stop, or a wall-clock
limit; the dollar cap is only a backstop, reported in tokens. There is no tight token cap inside a run, and the rule
is the same for every arm (`method/preregistration-draft.md`, "The safety stop and the stop rule per run").

## 6. The order: dry run, smoke run, pilot, main run

The CEO does at most two things at each step: a **start** (the grant that opens it) and a **go** (at the gate that
follows). Everything else is the bench TL's, under the CTO (brief `atrio-20261218-5`, part 2; consult
`atrio-20261217-2`, "Who decides what"). Costs are the design's **GUESS**es, per task of about three steps: plain
Claude Code about 3M, the third arm about 3.5M, ATRIO about 30M. They come from ATRIO's own measured brief costs,
not from any benchmark task, and the smoke run replaces them (consult, part 6).

### Step 1: the dry run

- **Size:** one ChainSWE task (the shortest sequence of the split), the plain arm (`arm_kind: "single"`), the
  cheapest model tier, the runner's 1800 s per step (`board/lanes/d2-chainswe.md`, integration step 4;
  `board/plans/next-brief.md`, L5).
- **Cap:** a small token safety stop and the headless dollar backstop. Their values are **OPEN**: no source gives
  them; the bench TL sets them in lane L5. **GUESS** of the run itself: 3M (plan, section 3, from the design's plain-arm
  guess); the lane, with its checks, 12.7M central and 19.1M buffered.
- **Stop rule:** the chain's own stops (section 5). The lane stops and reports past 1.5 times its estimate (brief
  `atrio-20261218-5`, "Rules carried").
- **Checked before the next step** (`board/lanes/d2-chainswe.md`, integration step 4): one container, removed at the
  end; each step's prompt is its bug's text; the log shows `container_restarted` and `agent_processes_checked` before
  `step_end` for each step, and `session_files_removed` after; each step's `model_patch` equals the diff between its
  refs in the chain's `repo.bundle`; `predictions.jsonl` scores; `summary.json` holds the score; the run folder holds
  no key and no machine path. If the plain arm asks a question, the scripted CEO's user agent is checked too (L5).
  If the plain arm asks a question before the scripted CEO's user agent exists, the step's stop is recorded as it
  falls, and the agent's check waits for lane P4 or the next brief. With no user agent, nothing reads a question: a
  session that ends with a clean result is the step's end, recorded as `session_end`, and the chain goes on to the
  next bug (`driver/run.py`, `NoContinuation`; read from the code, not run).
- **The CEO:** the start is his grant of the next benchmark brief, at the v2.7 tag (brief `atrio-20261218-5`,
  "Decisions for the CEO"). No go of his own: the dry run is inside that brief.

### Step 2: the smoke run

- **Size:** 3 tasks, one run on each arm (consult, part 6).
- **Cap:** **GUESS** about 110M central, 165M buffered (1.5 times), by the design's per-task guesses (consult,
  part 6). The smoke templates leave the token safety stop unset (`token_safety_stop: null`, `smoke_run: true`;
  `configs/chains/`): the driver allows it on the smoke run alone, and it is set from this run's measured cost. L9's
  "safety-stop values" are for the runs after it.
- **Prepared first (L9):** the 3 tasks chosen and recorded; each arm's frozen configuration; the v2.7 tag named for
  the run; a short live check of the third arm on a toy task; the gate-2 request to the CEO.
- **Stop rule:** per run, section 5. For the whole smoke run, no source fixes a stop beyond the CEO's grant.
- **Checked before the next step:** the cost per task on each arm, measured, which replaces the guesses above.
- **The CEO:** gate 2, the smoke run's grant (consult, part 6, gate 2). If the measured cost puts the main run beyond
  any grant he will make, the pilot is published as a pilot and the main run waits (consult, part 6).

### Step 3: the pilot

- **Size:** **GUESS** 10 tasks, 2 runs per arm, smaller than the original plan's (consult, part 6). **OPEN:** the
  CEO sets it at gate 3, from the smoke run's measured cost.
- **Cap:** **GUESS** about 730M central, 1.1B buffered (consult, part 6). The token safety stop is required on every
  run from here on (`driver/README.md`, the run's keys); its value is **OPEN** (section 3).
- **Before it:** the pre-registration is frozen at gate 3 by the CEO: the smallest effect, the null result and the
  cost ceiling (`method/preregistration-draft.md`, "Status"). Its open values stay open until then.
- **Stop rule:** per run, section 5. If the pilot meets the null result clearly, it is reported and the main run is
  not bought (consult, part 6). A fault the pilot finds in ATRIO is fixed in a new tag and the pilot runs again on it;
  ATRIO is never patched in the middle of a run (consult, part 5).
- **Checked before the next step:** the measured variance, which replaces the guessed smallest effect.
- **The CEO:** gate 3, the pilot's size and grant.

### Step 4: the main run

- **Size:** **GUESS** 100 tasks, 2 runs per arm, plus the equal-cost reading on 30 tasks (consult, part 6). The
  equal-cost reading is now the main comparison: each single arm may retry, fresh, up to the ATRIO arm's mean tokens
  for the task (`method/preregistration-draft.md`). **OPEN:** the CEO sets the size and the benchmarks at gate 4.
- **Cap:** **GUESS** about 9B central, 13.5B buffered (consult, part 6).
- **Stop rule:** per run, section 5. Claude Code's version and ATRIO's tag stay as pinned until the main run ends.
- **The CEO:** gate 4, the main run's size, or stop. Then gate 5: the CTO accepts the write-up, and the CEO decides
  its publication.

## 7. How a result is scored and recorded

On the benchmark's machine, after the chain has stopped (`driver/README.md`, "ChainSWE"; `driver/__main__.py`):

1. Print the scorer's argument list, for a new output file:
   ```
   python3 -m driver chainswe score-command --chain-dir runs/<chain_id> --harness-dir SWE-EDIT --python PY \
       --output NEW_RESULTS.jsonl --audit-dir AUDIT
   ```
   It prints the scorer's argument list as JSON (`driver/__main__.py`); the list runs ChainSWE's own
   `evaluate.py --mode sequential --test-timeout 900 --workers 1` on this chain. It needs Docker, the `docker` Python
   package and the image.
2. Run that list as-is, in the SWE-Edit checkout, with no shell quoting.
3. Read the rows back into the chain's record:
   ```
   python3 -m driver chainswe read-scores --chain-dir runs/<chain_id> --output NEW_RESULTS.jsonl
   ```
   It checks that the rows score these very predictions (the scorer's `prediction_sha256`), the mode and the timeout,
   then writes `score.json` and a `score` entry into `summary.json`.

**What the chain folder keeps:** `config.json` (unchanged), `chain.jsonl` (the driver's log, one JSON event per line
with a UTC timestamp, the key redacted; `driver/log.py`), each step's run under `steps/`, `predictions.jsonl`,
`repo.bundle` (a ref for the task's start and each step's end), `summary.json`, and `score.json` after scoring.

**What the score means.** Only committed work counts: the tip of `main` for ATRIO, the commit left checked out for a
single arm. The scorer runs each earlier bug's tests again after every step and names a regression in
`regression_of`. It stops at the first failed step: later steps are `prior_step_failed`, unscored
(`board/lanes/d2-chainswe.md`, "What is NOT proven").

**Tokens** per run are summed from each session's per-model figure, sub-agents included, cache reads included
(`driver/README.md`, "The token sum"). Tokens per solved task is the headline (consult, part 4).

## 8. What waits

No run is scored until items 1 to 4 and 6 are done; item 5 holds back only the ATRIO arm.

1. **D2's minors N2, N3 and N4, before any run is scored** (`board/lanes/d2-chainswe.md`, "Review 2"): a restart
   reruns the image's entrypoint as root (N2); the driver's tools are found through the image's `PATH` (N3); an
   unverified step counts as an ordinary failure in the score (N4). Lane L1 of the next brief.
2. **D1's integration tests** (`board/lanes/d1-driver-core.md`, "Integration test plan"): seven steps in the
   distribution, from the runtime alone to the run's record. Lane L3.
3. **D2's integration tests** (`board/lanes/d2-chainswe.md`, "Integration steps" 1 to 3 and 5): one real row, the
   repository steps and the restart on its image, a sweep over the split's images, the scorer on gold patches, a
   regression on purpose. Lane L4. Step 4 is the dry run.
4. **One Claude Code version, pinned at the v2.7 tag** and kept until the main run ends. The isolation check runs once
   on it, with a positive control for the Windows-side probe, which the last run lacked
   (`board/lanes/a2-isolation-full.md`, "No positive control"). The CTO's decision on open question 4 of
   `board/plans/next-brief.md` (`board/state/tl.md`, "The CTO's decisions in brief `atrio-20261218-5`", `cto/2`);
   lane L2. The driver also needs Claude Code v2.1.277 or later for its spend and token
   figures across resumes (`driver/README.md`, "The token sum").
5. **ATRIO on Linux (backlog item 48), for the ATRIO arm only.** The bench checks install, hooks, gauge, the
   hand-over cycle, resume after a compaction and headless roles in a task container (`board/plans/next-brief.md`,
   section 4), then runs the arm headless (lane L6). The two single arms do not wait for it.
6. **The environment script** (lane P1; not yet granted: it waits for the CEO's word on raising part 2,
   `board/state/tl.md`, `cto/2`) and **the configurations** (lane P2), so that a clean machine is set up and
   checked by one script, and every run loads a reviewed configuration.

**Not built, and not needed for ChainSWE's `sequential` mode:** the modes `sequential-memory` and `interleaved`, and
launch shape 2, the agent on the host working through `docker exec` (`board/lanes/d2-chainswe.md`, "What is NOT
proven").
