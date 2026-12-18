# configs: each arm's and each benchmark's configuration

These files hold **only the values the accepted design fixes**. Each value names its source. A value the design
leaves open has no number: it is written as `{"OPEN": "..."}`, which both of the driver's loaders refuse, so a file
with an open value cannot be run by mistake. Every open value is listed below with who sets it and when.

Nothing here has run. No file holds a token figure, a dollar figure or a machine path.

## Sources

- **The consult:** ATRIO's consult `atrio-20261217-2`, the accepted design of the benchmarks (parts 1 to 7, "Who
  decides what", "Not answered here" and its "Forward lines").
- **Decision N:** the CEO's eight decisions as the consult lists them in "Who decides what", accepted on 2026-12-17,
  with the forward lines of that day ("no limit" inside a run).
- **The CTO's answers:** `board/proposals/b0-design-proposals.md`, "The CTO's answers".
- **The adapter:** `driver/benchmarks/chainswe.py` and `driver/README.md`, "ChainSWE" (lane D2, merged after review).
  `driver/tests/test_configs_files.py` checks that `benchmarks/chainswe.json` agrees with the adapter's constants.
- **The pre-registration draft:** `method/preregistration-draft.md` (gate 3's draft; its open values stay open).
- **The plan:** `board/plans/next-brief.md` (part 1 of brief `atrio-20261218-5`): where the next brief's lanes set
  values. A plan, not a decision.

## The files

| File | What it is |
|---|---|
| `arms/plain.json` | The plain arm: Claude Code as shipped, in one window. |
| `arms/standardized.json` | The standardized single agent: plain Claude Code with one `CLAUDE.md` carrying the standard's four working rules. |
| `arms/atrio.json` | The ATRIO arm: the frozen tag's seats and sub-agents, run by the driver. |
| `benchmarks/chainswe.json` | ChainSWE, the main benchmark: dataset, revision, harness, scorer, mode, and how it is scored. |
| `benchmarks/swe-evo.json` | SWE-EVO, the secondary benchmark: its sources and how it is to be scored. No adapter yet. |
| `chains/chainswe-smoke-<arm>.json` | One run template per arm for the smoke run on ChainSWE, in the shape of the adapter's chain configuration (`CHAIN.json`). The three differ only in `arm` and `arm_kind`. |

**Why the run templates are chain configurations.** A ChainSWE run is one sequence of bugs, and the driver takes it
as a chain configuration (`python3 -m driver chainswe run --config CHAIN.json`), read by `parse_chain_config` in
`driver/benchmarks/chainswe.py`. The adapter writes each step's run configuration itself and loads it through
`driver/config.py` (`step_config`, then `parse_config`): the prompt is the bug's own text, so a run configuration
written by hand for ChainSWE would not be the one that runs. The test therefore loads each template through
`parse_chain_config`, then each step's configuration through `driver/config.py`. The folder is `chains/`, not
`runs/`: `runs/` is the driver's output folder, and the repository ignores it.

**Why the smoke run.** It is the first run on every arm (consult, part 6), and its task is "a chain of about three
steps" (consult, part 6), which is ChainSWE's shape. The dry run of the next brief (plain arm only) is not a
design value and has no file here.

**ICAE-Bench has no file.** The design adds it for the scripted CEO and abstention (decision 3; decision 7 takes its
method), but fixes no configuration value for it, and its work waits (the plan, lanes L7 and L8).

## Values fixed, with their source

| Value | Where | Source |
|---|---|---|
| Three arms: plain, standardized single agent, ATRIO | `arms/*.json` | consult, part 1; decision 1 |
| The arm ids `plain`, `standardized`, `atrio` | `arms/*.json`, `chains/*.json` | this repository's labels for the three arms, not a design value |
| The standardized arm's four rules: plan before building, test before committing, read one's own diff, ask when a decision is not one's own | `arms/standardized.json` | consult, part 1 |
| `arm_kind`: `single` for the plain and standardized arms, `atrio` for ATRIO (a single arm is scored on what it committed; ATRIO on merged work only) | `arms/*.json`, `chains/*.json` | consult, part 4, "Outcome"; the adapter, `END_REFS` |
| ATRIO adopted by running `/atrio`, answered by the scripted CEO; its required check is the repository's own test command; `origin` is a local bare repository with history and tags stripped | `arms/atrio.json` | consult, part 3, "The launch"; part 1, "Leaks" |
| The ATRIO roles message each other themselves (`crossSessionInbound` set to `accept`) | `arms/atrio.json` | consult, "Forward lines", probe 3 |
| After a compaction the driver resumes the session with its role command | `arms/atrio.json` | consult, "Forward lines", probe 2; part 3, "Compaction" |
| For every arm: one model tier for every seat, sub-agent and arm; the same task text, channel to ask and answers; no tight token cap inside a run; the stop at the first of task accepted, safety stop, wall-clock limit; Linux runs on a Windows 11 host | `fixed_for_every_arm` in `arms/*.json` | consult, parts 1, 3 and 7, and "Forward lines"; decisions 2 and 4 |
| ChainSWE is the main benchmark; SWE-EVO secondary, scored through an adapter to its scorer | `benchmarks/*.json` | decision 3; the CTO's answers P1 and P3 |
| ChainSWE: dataset `C-lister/ChainSWE` at revision `dcaa484`; harness `C-lister/SWE-Edit` at `cdf4907…`; scorer `evaluation/chainswe/evaluate.py`; its test timeout 900 s; the four splits | `benchmarks/chainswe.json` | consult, part 2; the adapter's constants |
| ChainSWE's `mode`: `sequential` (the agent restarts between bugs, the repository is kept) | `benchmarks/chainswe.json`, `chains/*.json` | the merged adapter's choice (lane D2), the only mode built; consult atrio-20261217-2, part 2, infers the fit |
| ChainSWE's runner gives 1800 s per bug: a fact about the benchmark, recorded, **not** the bench's wall-clock limit | `benchmarks/chainswe.json` | `driver/README.md`, "ChainSWE" |
| Each step's prompt is the bug's `problem_statement`, the same for every arm; regressions are run after every step | `benchmarks/chainswe.json` | consult, parts 1 and 4; the adapter |
| SWE-EVO: paper arXiv 2512.18470, code `SWE-EVO/SWE-EVO`, data `Fsoft-AIC/SWE-EVO` split `test`; one release jump per instance | `benchmarks/swe-evo.json` | consult, part 2; `research/swe-evo.md`; the CTO's answer P3 |
| `smoke_run: true` and `token_safety_stop: null` for the smoke run: the safety stop is set after the smoke run, far above the normal use it measures | `chains/*.json` | consult, "Forward lines" (08:36 and 08:37); the pre-registration draft, "The safety stop"; `driver/config.py` allows an unset stop only for the smoke run |

## Values left open

Each is `{"OPEN": ...}` in the files, or left out. "Not named" means the sources name no owner; the plan's lane is
where the next brief proposes to set it, for the CEO's gate.

| Value | Field | Who sets it | When | Source |
|---|---|---|---|---|
| The model tier, one for every seat, sub-agent and arm | `model` | Not named; proposed in the plan's lane L9 ("each arm's frozen configuration") | Before the first run; in the gate-2 request | pre-registration draft, "Values still open"; decision 2 |
| The permission mode | `permission_mode` | Not named; the design fixes only that permissions come from settings, never from a prompt; the plan's L9 | Before the first run; gate 2 | consult, part 3; not in the pre-registration's open list (a gap) |
| The agent's container user (never root) | `container_user` | Not named; inferred to fall under the plan's L9 ("each arm's frozen configuration") | Before the first run | `driver/config.py`; `driver/README.md` |
| The wall-clock limit | `step_wall_clock_limit_s` | Not named | Not stated in the sources | pre-registration draft, "Values still open" and "Gaps" |
| The print-mode spend backstop | `max_budget_usd` | Not named; the design calls it "only a backstop, reported in tokens" and gives no value | Not stated in the sources (both loaders need a value before any run) | consult, part 3, "The stop" |
| The token safety stop for runs after the smoke run | `token_safety_stop` (null in the smoke run) | Not named in the sources; the plan's L9 lists "the safety-stop values" | After the smoke run, at gate 3 | consult, "Forward lines"; pre-registration draft |
| Which ChainSWE split is canonical | `split` | Not named; the authors' answer or a later paper version | Before the smoke run's tasks are chosen | `research/chainswe.md`, "Open questions"; consult, "Not answered here" |
| The task ids, and each chain's id | `continuous_id`, `chain_id` | Not named; the plan's L9 ("the 3 tasks chosen and recorded") | Before the first run | pre-registration draft, "Values still open" |
| The rows file of the chosen split | `dataset_file` | The environment script (part 2's lane P1), which fetches each benchmark's data | Before the first run | the plan, section 5 |
| ATRIO's frozen release tag | `atrio_tag` | Not named; decision 6 fixes the rule (the first tag that runs on Linux and holds v2.7) | Named at the smoke run; unchanged until the main run ends | consult, part 5; decision 6 |
| The autocompact window ATRIO's profile sets | `autocompact_window` | Read from the frozen tag | With the tag | consult, part 3, "Compaction" |
| The standardized arm's `CLAUDE.md` text | `text` in `arms/standardized.json` | Part 2's lane P4 | Before the first run | the plan, section 5 |
| SWE-EVO's adapter, and the code commit and data revision it pins | `adapter`, `code_commit`, `dataset_revision` in `benchmarks/swe-evo.json` | A later lane; not in the next brief's plan | Before any SWE-EVO run | the CTO's answer P3; `research/swe-evo.md` |
| Claude Code's frozen version | none (it is in the task image) | Not named | Before the first run | pre-registration draft, "Values still open" |
| The scripted CEO's records and their hash | none | A fresh session writes them; the CTO reviews them for leaks | Before the first run | consult, part 5 |
| The pilot's and main run's sizes, the cost ceiling, the tasks of the equal-cost reading | none (not run configuration) | The CEO | Gates 3 and 4 | consult, part 6; pre-registration draft |
| The smallest effect | none (not run configuration) | Not named | After the pilot, before the main run | pre-registration draft; consult atrio-20261217-2, part 1 |

## What the driver's configuration cannot yet say

The driver's loaders (`driver/config.py`, `parse_chain_config`) have no field for these fixed parts of the design.
They are recorded here, not worked around:

1. **One tier for sub-agents.** The driver passes one `--model`; nothing in the configuration pins the tier of
   sub-agents or of the ATRIO arm's other seats.
2. **The arm's set-up.** `arm` is a label. The standardized arm's `CLAUDE.md`, ATRIO's tag and adoption, and Claude
   Code's version have no field; they must come from the task image or a later lane (D3).
3. **The ATRIO arm's session settings.** The run's settings carry only the permission mode and its deny rules, so
   `crossSessionInbound: accept` and the autocompact window (an environment variable) cannot be set.
4. **A wall-clock limit for the whole run.** The chain configuration has a limit per step only.
5. **The equal-cost reading.** Fresh retries of a single arm up to the ATRIO arm's mean tokens have no field.
6. **A dollar value is required.** Both loaders refuse a configuration without a positive `max_budget_usd`, so a
   runnable file must carry a dollar figure that the design does not give.
