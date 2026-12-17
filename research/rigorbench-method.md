# RigorBench: its method only

Date: 2026-12-17. Lane B2 of brief `atrio-20261217-9` (phase B, the study).

The accepted design uses RigorBench for its method only: its repository has no licence (ATRIO consult
`atrio-20261217-2`, part 2). **Nothing here is an ATRIO result**, and no code was run.

## How this file was made

- It builds on the review `board/reviews/b0-duet-survey.md` (B0); facts B0 marked CONFIRMED are cited as "B0 row N".
- Sources opened for this file, read on 2026-12-17:
  - The paper, arXiv 2606.22678 **v2**, from its HTML full text (<https://arxiv.org/html/2606.22678v2>), and the
    abstract page (<https://arxiv.org/abs/2606.22678>).
  - The repository <https://github.com/MeherBhaskar/RigorBench> at commit
    `72f38e6b3240d72ceb6832a9065b86de9815b92b` (2026-07-27), the same commit B0 read. Its `scripts/` folder and its
    committed result files under `benchmark/results/` were read and counted.
- **GUESS:** marks an inference, with its reason.

## Where the method is described

- arXiv 2606.22678: v1 submitted on 21 June 2026, v2 revised on 29 June 2026 (abstract page). Cite v2.
  - v2's full text describes 100 tasks and seven pillars. The abstract shown on the page still says "five pillars"
    and "a suite of 30 tasks" (B0 row 121).
- In v2: §IV-A (the seven pillars and their sub-metrics), §IV-B (the task suite), §IV-C (the trajectory-based
  scoring pipeline), §V (setup), §VII (analysis), §VIII (limitations) and the Conflict of Interest statement.

## The method in short

- **What it measures.** The process, not only the outcome: "an agent that arrives at a correct solution through
  reckless trial-and-error, without planning, verification, or graceful recovery, is fundamentally less reliable
  than one that follows sound engineering discipline" (abstract).
- **The composite.** RigorScore = 0.15·PF + 0.15·VC + 0.20·RE + 0.10·AQ + 0.10·ATI + 0.20·TAD + 0.10·EE. "We
  explicitly flag these weights as preliminary and part of RigorBench's open design. We derive them from a pilot
  survey of ten staff-level software engineers" (§IV-A; B0 row 123).
- **The seven pillars**, as v2 defines them (§IV-A):
  - **Planning Fidelity (PF)** = 0.30·PAC + 0.35·DQ + 0.35·PEA. PAC: a plan document before code. DQ: a 4-point
    rubric on decomposition. PEA: "the Kendall τ rank correlation between planned steps and executed steps".
  - **Verification Coverage (VC)** = 0.35·TCR + 0.30·ΔC + 0.35·RT: the share of functions with a test, the coverage
    change from the agent's tests, and requirements traced to a test.
  - **Recovery Efficiency (RE)** = 0.30·f(RAC) + 0.35·SD + 0.35·(1 − TWR), with f(RAC) = 1/(1 + 0.2·RAC). TWR is
    "the ratio of tokens consumed during failed recovery attempts to the total tokens consumed".
  - **Abstention Quality (AQ)**: "scored exclusively on tasks that are designed to be impossible or intentionally
    ambiguous": correct abstention, false confidence, and clarification seeking.
  - **Atomic Transition Integrity (ATI)** = 0.40·BH + 0.40·TS + 0.20·CH: "whether the codebase remains in a healthy
    state between agent steps". BH and TS are the shares of "intermediate states" that build and that keep
    previously passing tests passing; CH is commit hygiene.
  - **Test Assertion Density (TAD)** = min(1, (meaningful asserts / max(1, test functions)) / 5).
  - **Exploration Efficiency (EE)** = files_modified / (files_read + files_modified).
- **How the intermediate states are checked.** The scoring pipeline's validation criteria (§IV-C): "Build Health (BH) and
  Test Suite Stability (TS) are evaluated by automatically running build and test commands (e.g., pytest, npm run
  build) in the isolated Docker environment after each file modification". A plan earns PAC only as "a dedicated
  planning document (e.g., plan.md) with a minimum length of 50 non-whitespace characters containing task-relevant
  terms"; TCR looks in "standard test directories (e.g., tests/, test_*.py)".
- **The judge.** "Several qualitative metrics (e.g., Decomposition Quality and Commit Hygiene) rely on an LLM judge.
  Specifically, we employ Google's Gemini 3.1 Pro" (§VIII; B0 row 125).
- **Setup.** 100 tasks in five categories of 20. "Each execution runs in an isolated Docker container with: … a
  60-minute wall-clock timeout, and a 200K-token context budget"; all four harnesses ran on one model, Gemini 3.5
  Flash; "approximately 410 individual task executions" (§V; B0 row 125).
- **A limit the authors name.** "All evaluated harnesses hovered around an Abstention Quality of 0.56 to 0.57. This
  compression is mathematically driven by the scoring pipeline: since only 20 tasks belong to the 'Know When to
  Fold' category, the other 80 tasks receive a default neutral score of 0.50." (§VII)
- **Conflict of interest**, as the paper states it: "Both co-authors of this work … are the co-developers of the
  Agent-Rigor framework evaluated in this study".

## What the ATRIO benchmark could borrow (facts, not decisions)

1. **Metrics that need only a transcript and the final repository** (by their definitions above): EE (files read
   and modified), TAD (test files), PAC (a plan file), VC's TCR and RT, and RE's counts. RE's TWR needs tokens per
   recovery attempt, which a transcript carries per message.
2. **Metrics that need extra runs:** ATI's BH and TS need a build and the tests at each intermediate state, which
   RigorBench runs "after each file modification". An ATRIO run has natural checkpoints (commits and merges), where
   the same check could run. That is a design choice, not taken here.
3. **Metrics that need an LLM judge** (DQ, CH). The consult notes RigorBench is "judged by a model" (part 2).
4. **Abstention scored only on tasks that plant it.** RigorBench's own result shows why: a neutral 0.50 on the
   other 80 tasks compressed every harness to 0.56–0.57. The consult's abstention measure counts only planted
   decisions (part 4).
5. **Weights stated as preliminary, with their source.** RigorBench publishes its weights and says where they came
   from; any composite the ATRIO benchmark reports could do the same.
6. **Conventions the checks assume** (a `plan.md`, tests under `tests/`, a test run after each edit) are
   RigorBench's own. ATRIO's arms keep plans and records in other places, so a borrowed metric needs its own
   detector for each arm (the consult says the checks "assume set conventions", part 2).
7. **Keep each arm's workspace apart** (a lesson from the repository, below): in RigorBench's committed results, some
   runs of one harness name files in another harness's folder.

## Licence position

- **No licence.** The repository has no `LICENSE` file outside vendored `venv/` folders, and the paper names none
  (B0 row 122). By default copyright, its code and tasks cannot be reused or republished without the authors'
  permission (the consult, part 2). The paper itself is on arXiv under "arXiv.org perpetual non-exclusive license"
  (the arXiv HTML header), not under an open licence, so its definitions are cited, not copied in bulk.
- **The mock-results script: a caution, with what the committed files show.**
  - `scripts/generate_mock_results.py` writes random trajectories into the results folder, under the same file names
    as real runs, "If we don't already have results for this"
    ([line 87](https://github.com/MeherBhaskar/RigorBench/blob/72f38e6b3240d72ceb6832a9065b86de9815b92b/scripts/generate_mock_results.py#L87)).
    Its probabilities favour the authors' own harness: plan 0.95 and abstention 0.8 for `agentrigor`, against 0.2
    and 0.1 for the baseline, and it sets `"total_tokens": random.randint(1000, 5000)`
    ([lines 6–53](https://github.com/MeherBhaskar/RigorBench/blob/72f38e6b3240d72ceb6832a9065b86de9815b92b/scripts/generate_mock_results.py#L6-L53)).
  - The committed per-task result files under `benchmark/results/` (396 files: 99 tasks × 4 harness prefixes) **all
    have `total_tokens: 0` and `duration_seconds: 0`** (counted with `grep` at `72f38e6`). None carries the mock
    generator's token range of 1,000–5,000. So these files were not written by the mock script as committed. It also
    means the paper's token figures (about 42,500 and 37,400 tokens per run, B0 row 125) cannot be recomputed from
    the committed files.
  - The real-run script `scripts/orchestrate_real_evals.py` drives one agent CLI (`agy`) with
    `--dangerously-skip-permissions --print` and a `timeout=1800` ("30 mins timeout per task")
    ([lines 97–98](https://github.com/MeherBhaskar/RigorBench/blob/72f38e6b3240d72ceb6832a9065b86de9815b92b/scripts/orchestrate_real_evals.py#L97-L98)).
    The paper says "a 60-minute wall-clock timeout". The three non-baseline "harnesses" are prompt suffixes
    ([lines 27–29](https://github.com/MeherBhaskar/RigorBench/blob/72f38e6b3240d72ceb6832a9065b86de9815b92b/scripts/orchestrate_real_evals.py#L27-L29);
    B0's runner table).
  - Each harness works in a sibling folder of the same task (`repo_<harness>`, line 90). In 31 of the 396 result
    files, the recorded actions name a path in another harness's folder: `agentrigor` 2, `agentskills` 9,
    `baseline` 6, `superpowersharness` 14. Counted by review B2 over all four prefixes, with each harness's own
    folders taken as `repo_agentrigor` and `repo_rigor`, `repo_agentskills`, `repo_baseline`, and
    `repo_superpowersharness` and `repo_superpowers`; any other `repo_*` folder named in a file counts. For example,
    `superpowersharness_task_001_date_parser.yaml` records a file under `repo_baseline/`. Within the
    `agentrigor`/`baseline` pair alone, 2 `agentrigor` files name `repo_baseline` and 5 `baseline` files name
    `repo_agentrigor` (counted with `grep`).
  - **GUESS:** the repository does not let an outsider tell which published numbers came from which script. Reason:
    the real and mock scripts write the same file names, the token fields are zero, and the timeout differs from the
    paper. This weakens RigorBench as evidence for its own scores, not as a source of metric definitions (B0, "Phase
    B's gaps").
