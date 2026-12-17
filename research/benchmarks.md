# Benchmark research for the ATRIO benchmark

Date: 2026-12-17. This is research to choose what the ATRIO benchmark will run on.

**No ATRIO benchmark has been run yet, and nothing in this file is an ATRIO result.** All scores, costs and timings below are numbers reported by the benchmarks' own authors.

## Corrections (2026-12-17)

This survey was written by an AI assistant and pushed without review (commit `d6ce6f1`). A fresh reviewer then checked it claim by claim ([review B0](../board/reviews/b0-duet-survey.md)) and found errors: 7 claims wrong, 1 not supported by its source, 16 partly right, and a design section that was not the design. They are corrected below, in place. "Row N" is the row of the review's claims table that holds the evidence.

Wrong, now corrected:
- **SWE-Chain's code (row 14, 47).** Was: "code URL not found", so not ready. Right: the paper's HTML links <https://github.com/CUHK-ARISE/SWE-Chain>, with the runner, the scorer and per-package Dockerfiles.
- **SWE-Chain's code licence (row 49).** Was: not found. Right: Apache-2.0 (LICENSE at `1cd84f0`).
- **Multi-step SWE's v1 date (row 18).** Was: 2026-11-06. Right: submitted 4 Nov 2026, 21:49 UTC (arXiv abstract page).
- **Harbor's resource defaults (row 32).** Was: 1 CPU, 2 GB RAM and 10 GB storage, from a mintlify.com page. Right: that page returns HTTP 410 Gone, and Harbor's own docs say the fields default to `null`, leaving sizing to the provider.
- **SWE-EVO on Hugging Face (row 91).** Was: no dataset. Right: `Fsoft-AIC/SWE-EVO` exists, 48 rows, naming each instance's Docker image.
- **SWE-EVO's data licence (row 94).** Was: no separate licence, guessed MIT. Right: the dataset card's metadata says `apache-2.0` and its text says MIT; the two conflict.
- **ICAE-Bench, host or container (row 109).** Was: not found. Right: Claude Code runs on the host through the Agent SDK and works in the task container through `docker exec`.

Not supported, now removed:
- **SWE-EVO's "PR-by-PR variant is future work" (row 102).** Not found in v2, v5 or v6; v6's future work is multilingual and downstream-application evolution.

Partly right, now adjusted:
- Linux only (row 7): every benchmark's tasks are Linux, but Harbor itself supports Windows task containers.
- SWE-EVO and outside agents (row 15): its trajectory generators are OpenHands and SWE-agent only, but its scorer reads only a patch per instance, so an outside agent's patches can be scored.
- multistepswe.com (row 20): the page shows "69 tasks · 2,483 runs"; no "9 models" is on it (its "9" is 9 languages). The paper says nine models.
- Multi-step SWE's best results (row 28): the solve rates are in Table 5; Table 9 gives the harness.
- SWE-Chain's Claude Code flags (row 56): the paper does not state them, but its code does (section 4).
- SWE-Chain's images (row 58): built locally by `build.py` from the repo's `dockerfiles/`; sizes not stated anywhere.
- ChainSWE's sample image (row 77): named in the dataset's rows (`docker_image`), not in the card's text.
- ChainSWE's image size (row 79): measured, 0.45–8.6 GB compressed, not "several GB" for all.
- SWE-EVO's code licence (row 93): MIT, but with SWE-bench's copyright line carried over.
- SWE-EVO's images (row 98): the dataset names them; sizes measured (section 6).
- ICAE-Bench's limits (row 112): not in the paper, but the runner sets 7200 s and 200 turns per task.
- OpenClaude (row 118): its LICENSE does not say "not affiliated"; it says the project "does not have Anthropic's authorization to distribute their proprietary source".
- RigorBench's task counts (row 121): the v2 full text says 100 tasks and 7 pillars, but the abstract shown for v2 still says 30 and five; v1's text was not opened.
- RigorBench's ATI (row 124): the survey's wording was right, and an earlier version of this list wrongly corrected it. ATI scores the share of intermediate states between agent steps that build and keep tests passing, together with commit hygiene (§IV-A), and the paper's scoring pipeline runs the build and test commands "after each file modification" (§IV-C, v2). The earlier correction followed review B0's row 124, which a later review found wrong (`board/reviews/b2-reports.md`, "Rows 118 and 124 of review B0").
- The draft design's platform line (row 1): ATRIO's README says the Linux installer and tests "passed once"; the line is gone with the draft (next item).
- **The design section and the "Suggested role" column** described a draft that was not the design. They now state the accepted design (next section) and each benchmark's role in it.

Two cautions the review added are in sections 8 and 9: OpenClaude's licence (CompactionBench's harness) and RigorBench's mock-results script.

## How to read this file

- Every fact has a link to its source. Where a source is quoted, the quote is copied as written.
- **GUESS:** marks my own inference, with the reason.
- "Not found" means I looked and could not find it; where I looked is stated.
- Where a source could not be read during this research, the file says so.
- Models are named by tier, not by product name, except inside quotes and citations.

## The ATRIO benchmark design this research serves

The design is ATRIO's consult `atrio-20261217-2` ([as answered, `f56ef36`](https://github.com/ori-atary/atrio/blob/f56ef36/docs/consults/atrio-20261217-2.md)), accepted by the CEO on 2026-12-17; his acceptance and his "no limit" ruling are in its forward lines ([`bb4a124`](https://github.com/ori-atary/atrio/blob/bb4a124/docs/consults/atrio-20261217-2.md)). What this file uses from it:
- **Arms:** three, on one model tier for every seat and arm: plain Claude Code; a standardized single agent (plain Claude Code with one CLAUDE.md carrying the standard's working rules); ATRIO.
- **Stop and cost:** no tight token cap inside a run, the same rule for every arm. Tokens are reported, and the main reading is equal cost: the single arms retry, fresh, up to the ATRIO arm's mean tokens. A safety stop is set far above measured normal use, after a smoke run.
- **Benchmarks:** ChainSWE is the main one, with SWE-EVO if its runner takes another agent; Multi-step SWE and ICAE-Bench are added; CompactionBench and RigorBench are used for their methods only. A scripted CEO answers the arms' questions by ICAE-Bench's method.
- **Platform:** the runs are Linux runs, in containers on a Windows 11 host, reported as Linux runs; ATRIO is frozen at the first release tag that runs on Linux and holds v2.7.

The survey's earlier version of this section, written by the AI assistant, described a draft (two arms, Autonomous and Delegate levels, an equal token cap of at least 10M). It was not the design. It is in the git history at `d6ce6f1`.

---

## 1. Summary

| Benchmark | Long multi-step work? | Runs Claude Code? | Ready to run? | Role in the accepted design |
|---|---|---|---|---|
| **Multi-step SWE** | Yes: 5–15 steps per task, each on the agent's own code | Yes: built-in Harbor agent `claude-code` | Yes: public repo, MIT | Added, for chains |
| **SWE-Chain** (not the same as ChainSWE) | Yes: up to 17 release steps, hours per chain | Yes, natively: installed and run in the container ([code](https://github.com/CUHK-ARISE/SWE-Chain)) | Yes: public repo, Apache-2.0 | Not added: its per-chain cost is beyond this epic; on the later list (the CTO's answer to P2) |
| **ChainSWE** | Partly: 3–5 bugs in sequence | Not natively (fixed SWE-Edit scaffold); its scorer takes any agent's patches | Data yes (MIT); harness `C-lister/SWE-Edit`, MIT | Main benchmark |
| **SWE-EVO** | No: one release jump per task | Not natively (OpenHands and SWE-agent); its scorer takes a patch per instance | Repo yes (MIT); HF data with conflicting licence tags | Secondary, with ChainSWE: the design's condition is met through a scorer adapter (the CTO's answer to P3) |
| **ICAE-Bench** | A different skill: build from a fuzzy spec and ask questions | Yes: the default runner, on the host | Repo yes; no LICENSE file found | Added: the scripted CEO's method, and abstention |
| **CompactionBench** (method) | Yes: multi-turn sessions on SWE-EVO | Not directly; it uses OpenClaude, a fork derived from Claude Code | No code or data published | Method only |
| **RigorBench** (method) | No: short process tasks | Not tested | Repo yes, no licence found | Method only |

The roles are the accepted design's ([consult `atrio-20261217-2`](https://github.com/ori-atary/atrio/blob/f56ef36/docs/consults/atrio-20261217-2.md), part 2 and decision 3). This survey first suggested other roles: Multi-step SWE as the main benchmark, ChainSWE as a cheap pilot, and SWE-Chain added as a main one. Those suggestions went to the CTO as questions, and the CTO has answered them ([proposals file](../board/proposals/b0-design-proposals.md), "The CTO's answers", `atrio-20261217-9/cto/4`): ChainSWE stays the main benchmark, and its wrapper for an outside agent is the driver's work in phase D (P1); SWE-Chain is not added, because its per-chain cost is beyond this epic, and it goes on the later list (P2); SWE-EVO's condition is met through a scorer adapter, and it stays secondary (P3). The design stands as accepted. Phase B studies, one per benchmark: [ChainSWE](chainswe.md), [SWE-EVO](swe-evo.md).

### What follows for the design

1. **CompactionBench can't be downloaded.** Its publication page lists no code or data ([MSR page](https://microsoft.com/en-us/research/publication/benchmarking-long-horizon-agent-context-compaction-with-compactionbench)). A compaction test would have to rebuild its protocol, without reusing its harness, OpenClaude (see section 8, its licence).
2. **Multi-step SWE is the closest match to long multi-step work.**
   - Claude Code is a built-in agent.
   - "Step k starts from the workspace that the agent left after step k-1".
   - "Most tasks ask the agent to maintain a handoff note in the workspace".
   - Source: [paper](https://arxiv.org/pdf/2611.07166).
3. **Token use per run is large; it sizes the safety stop and the token grant, not a cap.**
   - SWE-Chain reports average tokens per chain of 61.1M–350.7M across its 9 agent-and-model setups ([paper](https://arxiv.org/pdf/2605.14415), Table 5: "Average … token usage … per chain").
   - Single chains are not reported and can be higher.
   - The accepted design sets no tight token cap inside a run; figures like these help size the safety stop, which is set after the smoke run, and the token grant.
4. **Every benchmark's tasks here are Linux containers.** Harbor itself supports Windows task containers (`environment.os`, `"linux" | "windows"`, default `"linux"`: "Target operating system for the task container", [Harbor's task configuration docs at `576dc04`](https://github.com/harbor-framework/harbor/blob/576dc04/docs-mintlify/tasks/configuration.mdx), lines 177–178), but no task here uses them (review row 7). The accepted design reports the runs as Linux runs, in containers on a Windows 11 host.
5. **Headless runs need ATRIO to run without a person at the keyboard.**
   - SWE-Chain says "we invoke all agents in headless mode" ([paper](https://arxiv.org/html/2605.14415)). Harbor also runs agents unattended.
   - ATRIO today starts with the person running `/atrio`, which asks questions.
   - In the accepted design, a driver outside ATRIO starts the role sessions headless, and a scripted CEO answers their questions (consult, parts 3 and 5).
6. **Where ATRIO is installed differs by benchmark** (review, "Licence and runner facts"; [proposal P4](../board/proposals/b0-design-proposals.md): the CTO's answer is that phase D's driver plans both launch shapes, in the container and on the host).
   - Harbor (Multi-step SWE) and SWE-Chain install Claude Code inside the task container. ICAE-Bench runs it on the host and works in the container with `docker exec`. ChainSWE's and SWE-EVO's scorers need only patches.
   - ATRIO installs with `git clone` plus `install.py` and needs Python 3.13+ ([ATRIO README](https://github.com/ori-atary/atrio)).
   - Several benchmarks cut network access during the agent's run:
     - SWE-EVO says "we block internet access".
     - SWE-Chain blocks some hosts and forbids network tools.
     - Multi-step SWE's sample task sets the agent's network to `"no-network"`.
   - **GUESS:** images that pin an older Python (ICAE-Bench uses `python:3.11`) need a second Python beside it.

---

## 2. Name check: ChainSWE and SWE-Chain are different benchmarks

- **ChainSWE** (arXiv 2607.02606, EMNLP 2026): fixing several bugs in sequence in one codebase.
  - [arXiv](https://arxiv.org/abs/2607.02606), [ACL Anthology](https://aclanthology.org/2026.emnlp-main.371/)
- **SWE-Chain** (arXiv 2605.14415, NeurIPS 2026 poster): chained release-level package upgrades. It evaluated Claude Code.
  - [arXiv](https://arxiv.org/abs/2605.14415), [NeurIPS poster](https://neurips.cc/virtual/2026/poster/139028)

Both are covered below, separately.

---

## 3. Multi-step SWE (arXiv 2611.07166)

### Where it is
- Paper: <https://arxiv.org/abs/2611.07166>, v1 submitted 4 Nov 2026, 21:49 UTC (arXiv abstract page; corrected, review row 18). The title page lists Klavis AI ([PDF](https://arxiv.org/pdf/2611.07166)).
- Site and leaderboard: <https://multistepswe.com>. It says "69 tasks · 2,483 runs"; its "9" is 9 languages, and no "9 models" is on the page (review row 20). The paper says nine models. The table needs JavaScript and was not read.
- Code and tasks: <https://github.com/Klavis-AI/Multi-step-SWE>, in `tasks/`.
- Hugging Face dataset: none found (searched Hugging Face and the repo README).

### Licence
- Repo: MIT. "Bundled upstream code retains its original license." ([repo](https://github.com/Klavis-AI/Multi-step-SWE))
- Runner (Harbor): Apache-2.0 ([harbor](https://github.com/harbor-framework/harbor)).

### Runner
Harbor's multi-step task format ([README](https://github.com/Klavis-AI/Multi-step-SWE)):
- Install: `uv tool install harbor`
- One task: `harbor run --path tasks/lua-vm-version-chain --agent claude-code --model <model> --effort max --allow-agent-host api.anthropic.com`
- Full evaluation: `--path tasks --n-attempts 4`

### Does it take Claude Code? Yes, natively.
- `claude-code` is one of Harbor's built-in agents. Harbor reuses an installed agent "if it matches the requested `version`, or if no version is specified". Otherwise it installs "the requested version (latest if unspecified)". ([Harbor agents](https://docs.harborframework.com/agents/pre-integrated-agents))
- "Every harness is used as provided by Harbor, without custom tools or prompts." ([PDF](https://arxiv.org/pdf/2611.07166))
- The paper's two best results, 18.5% and 17.8% of tasks solved, both came from Claude Code with Claude models (solve rates in Table 5; Table 9 gives the harness; review row 28).
- Harbor's `claude-code` is an "installed agent", installed and run inside the task container. Harbor's `--skill <dir>` uploads skill folders into Claude Code's skills directory, and Harbor also supports custom installed agents (`BaseInstalledAgent`). Either is a documented way to put ATRIO's skills into the container (review, "Licence and runner facts", harbor at `576dc04`). Neither has been tried with ATRIO.

### Task images and resources
- Each task has an `environment/` Dockerfile, and each step's checks run in a separate verifier container. Images are built locally. No registry or image sizes are given. ([PDF](https://arxiv.org/pdf/2611.07166), [repo](https://github.com/Klavis-AI/Multi-step-SWE))
- "Resource requirements and time budgets are specified in each `task.toml`" ([README](https://github.com/Klavis-AI/Multi-step-SWE)).
- One sample, `lua-vm-version-chain` ([task.toml](https://raw.githubusercontent.com/Klavis-AI/Multi-step-SWE/main/tasks/lua-vm-version-chain/task.toml)):
  - 5 steps
  - `cpus = 7`, `memory_mb = 8192`, `storage_mb = 20480`
  - verifier `memory_mb = 12288`, `environment_mode = "separate"`
  - agent network `"no-network"`
  - agent `timeout_sec = 7200` and verifier `timeout_sec = 5400` per step
  - `multi_step_reward_strategy = "mean"`
- Across all 69 `task.toml` files: 4–8 CPUs, 6–32 GB memory, 10–60 GB storage; agent network `no-network` in 20 tasks, `allowlist` (model host only) in 36, public in 13; 5–15 steps (review, "Phase B's gaps", repo at `346719b`).
- When a task sets no CPU, memory or storage, Harbor's fields default to `null`: "When omitted, Harbor leaves CPU sizing to the selected provider", and the same for memory and storage ([Harbor docs at `576dc04`](https://github.com/harbor-framework/harbor/blob/576dc04/docs-mintlify/tasks/configuration.mdx)). The 1 CPU / 2 GB / 10 GB values this survey first gave appear only in an example `task.toml`, and the mintlify.com page it cited returns HTTP 410 Gone (corrected, review row 32).
- The images are Linux: the 69 environment Dockerfiles use Debian bookworm (44), Ubuntu, and Debian-based rust, node and golang base images (review row 33).
- Built image sizes: not stated; the images are built locally, so only a build can measure them.

### One task's run ([PDF](https://arxiv.org/pdf/2611.07166))
- Agent budget per step: 2 h (471 steps), 3 h (56 steps) or 4 h (47 steps). Per task: "10–60 h (median 16 h)".
- On later steps, "agents spent a median of 45 minutes on each of them."
- Network: 56 tasks allow model-API access only; the 13 migration tasks have public network.
- Tokens per task: not reported.

### Tasks and scoring ([PDF](https://arxiv.org/pdf/2611.07166))
- 69 tasks, 574 steps, 5–15 steps per task (median 8), 9 languages. C/C++ is used in 38 tasks.
- Families: Optimization 18, Feature 18, Version upgrade 20, Migration 13.
- "Step k starts from the workspace that the agent left after step k-1."
- Each step is pass or fail. A task counts as solved only when every step passes. Pass@4 and the fraction of steps passed are also reported.
- Harbor's trial reward in the sample task is the mean of the step rewards (`"mean"`). That differs from the paper's all-steps-pass "solved", so a run must state which one it scores.

### Context and handover
- "Most tasks ask the agent to maintain a handoff note in the workspace", for example `WORKSPACE_HANDOFF.md` ([PDF](https://arxiv.org/pdf/2611.07166)).
- Harbor: "Each step starts a fresh conversation" by default ([Harbor multi-step](https://docs.harborframework.com/tasks/multi-step)).

### Fit with the design
Its role in the accepted design: added, for chains.

| Rule | Fit |
|---|---|
| Three arms | Same Harbor command with a different agent setup per arm |
| Long multi-step work | Best fit of the six |
| Stop and cost | Per-step time limits exist. No token cap inside a run; the safety stop comes from the smoke run's measurements. |
| Linux | Yes (Debian and Ubuntu base images) |
| Cost | Long wall time. A first run should use the shortest tasks. |

---

## 4. SWE-Chain (arXiv 2605.14415)

### Where it is
- Paper: <https://arxiv.org/abs/2605.14415>, v1 dated 2026-05-14.
- NeurIPS 2026 poster: <https://neurips.cc/virtual/2026/poster/139028>.
- Project page: <https://cuhk-arise.github.io/SWE-Chain/>. It needs JavaScript, and no content was read.
- Dataset: <https://huggingface.co/datasets/mhlam/SWE-Chain>. 155 rows, one per version step. The card's README is empty.
- Code: the paper says "We implement and open-source a lightweight yet scalable pipeline", and its HTML's "GitHub Code" link is <https://github.com/CUHK-ARISE/SWE-Chain>, with the runner, the scorer and per-package Dockerfiles (read at `1cd84f0`; corrected, review rows 14 and 47).

### Licence
- Dataset: Apache-2.0 ([HF card](https://huggingface.co/datasets/mhlam/SWE-Chain)).
- Code: Apache-2.0 ([LICENSE at `1cd84f0`](https://github.com/CUHK-ARISE/SWE-Chain/blob/1cd84f0/LICENSE); corrected, review row 49).
- The source packages' licences are MIT, BSD-3-Clause and Apache-2.0 ([PDF](https://arxiv.org/pdf/2605.14415), Table 7).

### Runner ([HTML](https://arxiv.org/html/2605.14415))
- "We invoke all agents in headless mode through a unified harness", following Terminal-Bench.
- One persistent container per chain. The agent works as a non-root user in `/app`.
- Grading runs in a separate container.
- Commands: `bash run.sh <data> claudecode anthropic <model> [effort]`, then `bash eval.sh` (code repo; review, "Licence and runner facts").

### Does it take Claude Code? Yes, natively.
- Agents tested: Claude Code 2.1.113–2.1.126, Codex CLI 0.121.0–0.128.0 and OpenCode 1.14.18–1.14.32 ([HTML](https://arxiv.org/html/2605.14415)).
- Best result: Claude Code with a strong-tier Claude model in the Build+Fix regime, 60.8% resolving and 68.5% F1 ([abstract](https://arxiv.org/abs/2605.14415)).
- The paper does not state the Claude Code flags, but the code does: Claude Code is installed in the container and run as user `agent` with `-p … --output-format stream-json --permission-mode bypassPermissions`, a settings deny list (`agent/claudecode-settings.json`, matching App. D), and `CLAUDE_CODE_OAUTH_TOKEN` to sign in ([`agent/claudecode.py` at `1cd84f0`](https://github.com/CUHK-ARISE/SWE-Chain/blob/1cd84f0/agent/claudecode.py); review row 56).

### Task images
- "Each Dockerfile pins the Python interpreter and cross-version dependencies" ([HTML](https://arxiv.org/html/2605.14415)). Each chain has its own environment.
- The images are built locally by `build.py` from the repo's `dockerfiles/`, on `python:3.9/3.10/3.11-slim` bases (review row 58). So they are Linux images. No registry hosts them, and their sizes are not stated anywhere; only a build can measure them.

### One run
Averages per chain from [PDF](https://arxiv.org/pdf/2605.14415) Table 5, "Average … per chain". Each range runs from the lowest to the highest of the 9 setups' averages.

| Measure | Range of per-chain averages |
|---|---|
| Wall time | 2.12–4.13 h (Build), 2.28–4.84 h (Build+Fix) |
| Tokens | 61.1M–350.7M |
| Tool calls | 1,057–2,008 |

- Network: "we blacklist some code-hosting and package-registry domains, such as githubusercontent.com and pypi.org" (§3.1).
- Appendix D, "Forbidden Tools", also bans web fetch and search, curl/wget, remote git, ssh/scp/rsync and package installers.
- CPU, RAM and disk: not stated.
- The paper ran no repeats "because long-horizon evaluation is costly" (App. K).

### Tasks and scoring
- 12 chains over 9 Python packages, with 155 version transitions.
- Upgrade requirements: 1,660 "grounded upgrade requirements" per the [abstract](https://arxiv.org/abs/2605.14415). The [NeurIPS page](https://neurips.cc/virtual/2026/poster/139028) says 1,659, so the two sources differ by one.
- Up to 17 steps in a chain (`step_id` 0–16 in the dataset).
- Each step builds on the agent's own previous codebase.
- Metrics: Resolving, Precision and F1 on upgrade tests, plus Final Passing.

### Context
- Each step starts "a new agent session to avoid distractions from history compactions". The container and workspace persist across steps ([HTML](https://arxiv.org/html/2605.14415)).
- **GUESS:** state carries over only through the repo, which makes this a clean test of whether ATRIO's state files help across sessions.

### Fit with the design
Its role in the accepted design: none; it is not added. Whether to add it went to the CTO as a question, and the CTO's answer is no: its per-chain cost is beyond this epic, and it goes on the later list ([proposal P2](../board/proposals/b0-design-proposals.md), "The CTO's answers").

| Rule | Fit |
|---|---|
| Three arms | Runs Claude Code natively, so each arm is a different agent setup in the same harness |
| Long multi-step work | Strong |
| Stop and cost | No token cap inside a run in the design. Its reported averages (61.1M–350.7M tokens per chain) would size a safety stop. |
| Linux | Yes (`python:*-slim` bases) |
| Cost | The most expensive per unit of the six. **GUESS:** a 2–3 chain subset is the realistic scope for runs on three arms. |

---

## 5. ChainSWE (arXiv 2607.02606)

### Where it is
- Paper: <https://arxiv.org/abs/2607.02606>, v2 dated 2026-09-01. EMNLP 2026: <https://aclanthology.org/2026.emnlp-main.371/>.
- The paper says "Our data and code are available at C-lister/ChainSWE" and names no host ([PDF](https://arxiv.org/pdf/2607.02606)).
- Hugging Face: <https://huggingface.co/datasets/C-lister/ChainSWE>. 19.8 MB, data files only.
- Harness:
  - The HF card says "Evaluation is run with the SWE-Edit" and links <https://github.com/C-lister/SWE-Edit>: a fork of microsoft/SWE-Edit with `evaluation/chainswe/` added (read at `cdf4907` by the review, row 71).
  - The upstream SWE-Edit is <https://github.com/microsoft/SWE-Edit> (MIT), from the [SWE-Edit paper](https://www.alphaxiv.org/abs/2604.26102.md).
- Leaderboard: not found.

### Licence
- Dataset: MIT ([HF card](https://huggingface.co/datasets/C-lister/ChainSWE)).
- Paper: CC BY 4.0 (ACL Anthology).
- C-lister's harness repo: MIT, "Copyright (c) Microsoft Corporation", the fork's inherited licence ([LICENSE at `cdf4907`](https://github.com/C-lister/SWE-Edit/blob/cdf4907/LICENSE)).

### Runner
- A fixed scaffold, "SWE-EDIT … a variant of SWE-AGENT", run in three context modes: BASELINE, SUMMARIZE and SUB-AGENT ([paper text](https://www.alphaxiv.org/abs/2607.02606.md)).
- In code: `evaluation/chainswe/main.py` runs the agent in each sequence's `docker_image` through `docker exec`; `evaluate.py` replays each bug's `model_patch` in fresh containers ([at `cdf4907`](https://github.com/C-lister/SWE-Edit/tree/cdf4907/evaluation/chainswe)).

### Does it take Claude Code? Not natively, but its scorer takes any agent's patches.
- Claude Code appears only in the related work section.
- The scorer reads predictions JSONL with a `model_patch` per bug, so an outside agent needs a small wrapper that replaces the runner's agent call and writes the same output shape (review, "Licence and runner facts").

### Task images
- The source benchmarks "ship pre-built Docker images". One environment per chain is reset to the chain's base commit ([paper text](https://www.alphaxiv.org/abs/2607.02606.md)).
- Image names are in the dataset's rows (`docker_image`), not in the card's text (review row 77). An example: `swerebench/sweb.eval.x86_64.jackdewinter_1776_pymarkdown-1246`.
- The images are linux/amd64 (Docker Hub API; review row 78).
- Size, measured as compressed amd64 size from the Docker Hub API: 0.45–8.6 GB per image; about 335 GB for the 213 images of the `unique` split (review row 79). The three length splits use 249 distinct images, about 398 GB ([chainswe.md](chainswe.md)). Size on disk after a pull is not measured and is usually larger.

### One run ([PDF](https://arxiv.org/pdf/2607.02606))
- Hardware: "CPU-only Linux server (x86_64) with 32 cores and 64 GB of RAM", running 4 evaluations in parallel.
- Limits: "a per-instance limit of 100 turns and a per-instance timeout of 30 minutes". The paper's "instance" is most likely one bug.
- Estimated average cost per chain: $0.2–$6.8 USD, depending on the model (Table 2; the paper reports USD only).
- Total tokens: not reported, only peak context. Network and wall time: not stated.

### Tasks and scoring
- Paper: 100 chains, 304 bugs, 54 Python repos; average chain length 3.04.
- The HF release differs from the paper:
  - Splits are `len_3` 142, `len_4` 92 and `len_5` 142 sequences: 376 sequences and 1,504 bug fixes in total.
  - `unique` (213 sequences / 956 bug fixes) is their non-overlapping union, "not additional data" ([HF card](https://huggingface.co/datasets/C-lister/ChainSWE)).
  - Which set is canonical is unclear.
- Modes:
  - ORACLE: gold patches applied for the earlier bugs.
  - SEQ: the agent's own patches carry forward, with a fresh agent for each bug.
  - SEQ+MEM: history carries over too.
- A chain succeeds only if every bug is resolved.
- Results: per-bug accuracy averages 58.9% (ORACLE) and 36.5% (SEQ). Resolution drops "by up to 70%" at deeper positions in the chain.

### Fit with the design
- Its role in the accepted design: the main benchmark. The consult calls it "the closest to 'persistent roles carry context across steps'" (part 2).
- Chains are short (3–5 bugs). **GUESS:** too short on their own to show a benefit from persistent roles. This survey therefore first suggested it only as a cheap pilot; that suggestion went to the CTO as a question, and the CTO's answer is that ChainSWE stays the main benchmark, with its wrapper for an outside agent as the driver's work in phase D ([proposal P1](../board/proposals/b0-design-proposals.md), "The CTO's answers").
- It is the cheapest of the six per chain.
- SEQ versus SEQ+MEM mirrors "carry state forward or not", which suits a handover check.

---

## 6. SWE-EVO (arXiv 2512.18470)

### Where it is
- Paper: <https://arxiv.org/abs/2512.18470>, latest v6 dated 2026-05-22.
- Code: <https://github.com/SWE-EVO/SWE-EVO>.
  - v2 of the paper gave github.com/bdqnghi/SWE-EVO. **GUESS:** the repo moved. Both URLs serve the same commit, `9b83d5a` (review row 90).
- Hugging Face dataset: <https://huggingface.co/datasets/Fsoft-AIC/SWE-EVO>, 48 rows, citing arXiv 2512.18470 and naming each instance's Docker image (corrected, review row 91). The repo also has a `make_hf_dataset.py` script and a local `hf_out/` folder.

### Licence
- Code: MIT, but its copyright line is SWE-bench's ("Copyright (c) 2023 Carlos E Jimenez, John Yang, …"), carried over ([LICENSE at `9b83d5a`](https://github.com/SWE-EVO/SWE-EVO/blob/9b83d5a/LICENSE); review row 93).
- Data: the HF card's metadata says `license: apache-2.0`, while its text says "This project is released under the MIT License". The two conflict, and the conflict needs resolving before the data is used ([HF card](https://huggingface.co/datasets/Fsoft-AIC/SWE-EVO); corrected, review row 94).

### Runner
- OpenHands (CodeActAgent) or SWE-agent.
- Scored with `python SWE-bench/evaluate_instance.py --scaffold <OpenHands|SWE-agent>` (repo README).

### Does it take Claude Code? Not natively; its scorer takes any agent's patch.
- The README says it "Supports evaluation via OpenHands and SWE-agent". Claude Code is not mentioned.
- The scorer reads only a patch per instance: SWE-agent's `preds.json` (`{instance_id: {model_patch}}`) or OpenHands' `output.jsonl`. So an outside agent can be scored by writing `preds.json` (review row 15).

### Task images
- Each instance has an "Instance-level Docker image that provides an execution environment".
- Environments are inherited from SWE-bench ([v6](https://arxiv.org/html/2512.18470v6)).
- The paper states no hosting, size or OS, but the HF dataset names the images: 42 on Docker Hub (`xingyaoww/sweb.eval.x86_64.*`, 1.05–3.0 GB compressed, about 71 GB in total; review row 98) and 6 on `ghcr.io/epoch-research` (0.81–1.41 GB compressed, about 6.1 GB in total: the sum of layer sizes in each image's registry manifest, read 2026-12-17). All are linux/amd64. Size on disk after a pull is not measured and is usually larger.
- **GUESS:** disk needs on SWE-bench's scale. SWE-bench's guide asks for "at least 120GB free" and "16GB+ RAM", and 8 CPUs for Docker Desktop on macOS/Windows ([SWE-bench Docker guide](https://www.swebench.com/SWE-bench/guides/docker_setup/)). Those are SWE-bench's figures, not SWE-EVO's.

### One run ([v6](https://arxiv.org/html/2512.18470v6))
- Limits: 100 iterations (OpenHands) or 100 LLM calls (SWE-agent).
- Network: "we block internet access".
- Tokens, time and cost: not reported.

### Tasks and scoring
- 48 tasks from 7 Python repos, 26 of them from dvc.
- Each task is one release-to-release jump. There is no chain, and the agent does not build on its own earlier code. (This survey first said a PR-by-PR variant was future work; no version of the paper says so. v6's future work is multilingual and downstream-application evolution; review row 102.)
- Metrics: Resolved Rate, Patch Apply Rate and Fix Rate. The best v6 result is 25%.

### Fit with the design
- Its role in the accepted design: with ChainSWE, "if its runner takes another agent". Its generators do not; its scorer takes any patch. Whether that meets the condition went to the CTO as a question, and the CTO's answer is yes, through a scorer adapter; it stays secondary ([proposal P3](../board/proposals/b0-design-proposals.md), "The CTO's answers").
- Each task is a large single change, so it tests planning one big change, not persistence across steps.
- It is also the base CompactionBench builds on (section 8).

---

## 7. ICAE-Bench (arXiv 2607.21217)

### Where it is
- Paper: <https://arxiv.org/abs/2607.21217> ([HF page](https://huggingface.co/papers/2607.21217)).
- Code, harness and data: <https://github.com/ALEX-nlp/ICAE-EVAL>. The paper says "Our benchmark, dataset, and evaluation code are available at" this repo.
- `download_scaffold.sh` ([script](https://raw.githubusercontent.com/ALEX-nlp/ICAE-EVAL/main/download_scaffold.sh)) does two things:
  - Pulls the language images with `docker pull`.
  - Downloads from Zenodo a Kotlin image tar, the repos, the tests and a "Gated PRD / oracle / alias bundle".

### Licence
- Code: the README shows an Apache 2.0 badge, but no LICENSE file was found in the repo root. **GUESS:** Apache-2.0 is intended but not formally stated.
- Data: the Kotlin image record is CC BY 4.0 ([Zenodo 21058690](https://zenodo.org/records/21058690)).
- The other Zenodo records, including the gated bundle's: all four records are open access, CC BY 4.0 (Zenodo records API; review, "Licence and runner facts").

### Runner
- `./run.sh` or `python -m harness.orchestrator run`, with `--eval-mode full|lite` ([repo](https://github.com/ALEX-nlp/ICAE-EVAL)).

### Does it take Claude Code? Yes, it is the default runner.
- Claude Code runs through the Claude Agent SDK. OpenHands is the alternative.
- Setup is in `~/.claude/settings.json`, with permission prompts skipped. The README warns: "Use it only on a dedicated benchmark machine or in a properly isolated environment." ([README](https://raw.githubusercontent.com/ALEX-nlp/ICAE-EVAL/main/README.md))
- Claude Code runs **on the host**, as an Agent SDK subprocess (`claude_agent_sdk.query`, `permission_mode="bypassPermissions"`, `allowed_tools=[Bash, Read, Write, Edit, Glob, Grep]`), with its working directory on the host. It works inside the task container through `docker exec`, and the container's work directory is mounted from the host. The paper: the agent implements "entirely inside that container" ([`harness/agent_runner.py` at `b33fe65`](https://github.com/ALEX-nlp/ICAE-EVAL/blob/b33fe65/harness/agent_runner.py); corrected, review row 109). So ATRIO would be installed in the host's Linux distribution, not in the task image.
- Untested: whether ATRIO's Agent and Skill tools work under that `allowed_tools` list. **GUESS** (the review's): probably usable, since it is a permission list and the mode bypasses permissions.

### Task images
- 10 official language images, for example `python:3.11`, `node:20`, `gcc:12` and `rust:1.81`, plus a pre-exported Kotlin tar.
- In the script's words: "Eleven images cover the twelve benchmark languages" (JS and TS share `node:20`) ([script](https://raw.githubusercontent.com/ALEX-nlp/ICAE-EVAL/main/download_scaffold.sh)).
- The Kotlin tar is 563.5 MB ([Zenodo 21058690](https://zenodo.org/records/21058690)). Other sizes are not stated.
- **GUESS:** a Linux Docker host, since all the images are Linux images.

### One run
- The run needs three model endpoints: the agent under test, a Critic model, and a simulated "User Agent" (Oracle) ([README](https://raw.githubusercontent.com/ALEX-nlp/ICAE-EVAL/main/README.md)).
- The Oracle answers questions:
  - README: "answers come from hidden ground truth".
  - Paper: "a budget of 16 queries" by default; the `--query-count` flag changes it.
- Tokens appear only in Figure 11 ("mean thousands of recorded tokens per repository"), and the values were not read.
- Timeouts and hardware: not stated in the paper. The runner's defaults are a 7200 s timeout and at most 200 turns per task, with a 900 s inactivity watchdog; no CPU or memory limit is set on the containers (`harness/agent_runner.py`, `orchestrator.py`; review row 112).
- The README warns that a 50-task run "can make many model calls and take a long time".

### Tasks and scoring ([PDF](https://arxiv.org/pdf/2607.21217))
- 480 tasks (12 languages × 40). The Lite set has 50.
- Each task starts from a fuzzy requirements document at level L1–L3.
- Scores:
  - black-box test pass rates
  - structural similarity
  - Critic scores
  - interaction metrics: constraint coverage, fallback rate and budget use

### Fit with the design
- Its role in the accepted design: added, for the scripted CEO and abstention.
- This is not long multi-step work. It tests asking the right questions under a vague spec, which relates to the design's escalation and abstention measures.
- The accepted design's scripted CEO follows its method: it answers only from records written before the run, with one fixed fallback (consult, part 5). The paper: "the router may return only responses associated with matched records or the fallback" (§III-E; review, row D11). Its user agent knows only requirement facts, not design preferences.

---

## 8. CompactionBench (method)

### Where it is
- A preprint on Preprints.org, Nov 2026, DOI 10.20944/preprints202611.0780.v1. The authors are from Microsoft and UIUC.
  - [MSR page](https://microsoft.com/en-us/research/publication/benchmarking-long-horizon-agent-context-compaction-with-compactionbench), [PDF](https://www.microsoft.com/en-us/research/wp-content/uploads/2026/10/CompactionBench_preprint.pdf)
- No code, data or repo is listed on the MSR page or in the PDF.
- Licence: not found.

### Method (all from the [PDF](https://www.microsoft.com/en-us/research/wp-content/uploads/2026/10/CompactionBench_preprint.pdf))
- **Tasks:** built from SWE-EVO release histories.
  - Changelog items become successive turns in one persistent session, and later turns must not break earlier ones.
  - 8 release transitions across 4 repos, 315 items in total.
  - Git history and tags are stripped, because agents had used them to copy the target code.
- **Trigger:** compaction fires at a context-fill threshold, (400K−128K) × ρ.
  - Sync-H: ρ = 90%
  - Sync-L: ρ = 50%
  - APEC: soft 50%, hard 90%
  - Summary cap: 20K. A 1M-context sensitivity run is included.
- **Quality:** "We evaluate the final cumulative source patch using repository tests", weighted by test count.
  - Source changes are checkpointed after each request.
  - The paper describes no per-turn probes of what the agent still knows after compaction.
- **Harness:** OpenClaude plus a custom multi-turn adapter, with Pier managing containers. Claude Code itself is not evaluated.
  - OpenClaude is a community fork derived from Claude Code.
  - Its LICENSE says only the contributors' changes are MIT, and "The underlying derived code remains subject to Anthropic's copyright". It also says the project "does not have Anthropic's authorization to distribute their proprietary source" ([LICENSE](https://raw.githubusercontent.com/Gitlawb/openclaude/main/LICENSE); review row 118). This survey first called it "not affiliated with Anthropic"; the LICENSE does not use that word.
  - **Caution:** a rebuild of this method must not reuse OpenClaude. By its own LICENSE it is derived from proprietary source without authorization to distribute it (review, rows 118 and D12).
- **Trials:** 5 per configuration.

**Cost** (PDF Table 3, "Avg. across tasks & trials")

| Config | Input tokens | Time |
|---|---|---|
| Sync-H | 34.0M | 29.25 min |
| Sync-L | 22.9M | 30.77 min |
| APEC | 22.6M | 27.82 min |

### Fit with the design
- Its role in the accepted design: method only.
- It can't be downloaded, so it can only be rebuilt, without OpenClaude.
- **GUESS:** the method transfers to plain Claude Code with its own compaction, against ATRIO with role state files. It needs only a resumable session, a threshold and final tests.
- To see what was lost, not only the final score, a rebuild would add per-turn tests on the saved checkpoints.
- Table 3's averages (up to 34.0M input tokens per task) would help size a rebuild's safety stop; the design sets no tight token cap inside a run.

### A different benchmark with a similar name: CompAct-Bench ([arXiv 2611.25673](https://arxiv.org/abs/2611.25673))
- It inserts compaction points into successful agent runs, then lets the same agent continue. Domains are BrowseComp, SWE-bench and an internal set.
- No code was found.

---

## 9. RigorBench (method)

### Where it is
- Paper: <https://arxiv.org/abs/2606.22678>. Cite v2:
  - v2's full text has 100 tasks and 7 pillars ([v2 HTML](https://arxiv.org/html/2606.22678v2)).
  - The arXiv abstract shown for v2 still says 30 tasks and five pillars. v1's full text was not opened (review row 121).
- Repo: <https://github.com/MeherBhaskar/RigorBench>.
- Licence: the paper says the work is released as open-source artifacts but names no licence, and no LICENSE file was found in the repo. **GUESS:** without one, default copyright applies. Borrow ideas, not code.

### Method (v2, [PDF](https://arxiv.org/pdf/2606.22678v2))
- RigorScore = 0.15·PF + 0.15·VC + 0.20·RE + 0.10·AQ + 0.10·ATI + 0.20·TAD + 0.10·EE.
  - The weights are preliminary, from a survey of 10 engineers.
- The seven pillars:
  - Planning Fidelity (PF), including Kendall τ between planned and executed steps
  - Verification Coverage (VC)
  - Recovery Efficiency (RE)
  - Abstention Quality (AQ), on impossible or ambiguous tasks
  - Atomic Transition Integrity (ATI), the share of "intermediate states" between agent steps that build and keep tests passing, together with commit hygiene; the build and test commands run "after each file modification" (§IV-C, v2; see the corrections list)
  - Test Assertion Density (TAD)
  - Exploration Efficiency (EE)
- Most metrics are deterministic or computed from the agent's trajectory. "Several qualitative metrics (e.g., Decomposition Quality and Commit Hygiene) rely on an LLM judge."
- Tasks and runs:
  - 5 categories × 20 tasks.
  - Each run gets a Docker container, a 60-minute timeout and a 200K-token context budget.
  - About 410 runs in total.
  - Mean tokens per run: about 42,500 (baseline) and 37,400 (planning-enforced).
- The authors co-developed the harness that scored best, a conflict of interest the paper reports.

### Runner
- `run_eval.py` scores precomputed YAML results. It launches no agents ([run_eval.py](https://raw.githubusercontent.com/MeherBhaskar/RigorBench/master/run_eval.py)).
- The repo's `scripts/` folder (read at `72f38e6` by the review): `scripts/orchestrate_real_evals.py` drives a Gemini CLI agent and represents three of the four "harnesses" as one-line prompt suffixes, and `scripts/generate_mock_results.py` writes random trajectories ([scripts at `72f38e6`](https://github.com/MeherBhaskar/RigorBench/tree/72f38e6/scripts)).
- **Caution:** the repo does not show that the paper's published numbers came from real runs rather than the mock generator. Treat its results with care; borrow its metric definitions only (review, "Licence and runner facts").
- The README's Quick Start shows `agent-rigor wrap claude-code`, a wrapper from the authors' own product ([README](https://raw.githubusercontent.com/MeherBhaskar/RigorBench/master/README.md)).

### Does it take Claude Code?
- Claude Code was not tested as a harness in the paper.

### Fit with the design
- Its role in the accepted design: method only.
- **GUESS:** EE, RE, PF and TAD can be computed from Claude Code transcripts and the final repo of our own long runs. That would give a process measure without running RigorBench's short tasks.
- ATI needs builds replayed after each change, which is extra work.
- Use it as a measurement method, not a scoreboard.

---

## 10. Pilot and phases

The phases, from probes and a smoke run through the pilot to the main run, are the accepted design's (consult `atrio-20261217-2`, part 6), not this survey's. The survey's earlier pilot proposal (two arms, token caps) assumed the draft design and is in the git history at `d6ce6f1`.

## 11. Still open

Answered since the first version: SWE-Chain's code; ChainSWE's harness licence and how an outside agent plugs in; Multi-step SWE's `task.toml` range; ICAE-Bench's host-or-container question and its Zenodo terms; RigorBench's `scripts/`.

- Built image sizes for Multi-step SWE and SWE-Chain: built locally, so only a build measures them.
- Size on disk (uncompressed) of any image.
- ChainSWE: which split is canonical; disk per run; tokens per chain (the paper gives peak context and cost in currency only).
- SWE-EVO: the data licence conflict (Apache-2.0 tag against MIT text); CPU and memory per run; time per task; tokens.
- ICAE-Bench: Figure 11's token values; whether its `allowed_tools` list blocks ATRIO's Agent and Skill tools; the .NET SDK image's size.
- RigorBench: licence.

## Sources

**Review and design**
- [Review B0](../board/reviews/b0-duet-survey.md) (this repository)
- [Proposals to the CTO](../board/proposals/b0-design-proposals.md) (this repository)
- https://github.com/ori-atary/atrio/blob/f56ef36/docs/consults/atrio-20261217-2.md
- https://github.com/ori-atary/atrio/blob/bb4a124/docs/consults/atrio-20261217-2.md

**Multi-step SWE**
- https://arxiv.org/abs/2611.07166
- https://arxiv.org/pdf/2611.07166
- https://multistepswe.com
- https://github.com/Klavis-AI/Multi-step-SWE
- https://raw.githubusercontent.com/Klavis-AI/Multi-step-SWE/main/tasks/lua-vm-version-chain/task.toml

**Harbor**
- https://github.com/harbor-framework/harbor
- https://docs.harborframework.com/agents/pre-integrated-agents
- https://docs.harborframework.com/tasks/multi-step
- https://github.com/harbor-framework/harbor/blob/576dc04/docs-mintlify/tasks/configuration.mdx
- https://github.com/harbor-framework/harbor/blob/576dc04/docs-mintlify/tasks/windows-tasks.mdx
- https://www.mintlify.com/harbor-framework/harbor/api/task-config (cited by the first version; returns HTTP 410 Gone)

**SWE-Chain**
- https://arxiv.org/abs/2605.14415
- https://arxiv.org/html/2605.14415
- https://arxiv.org/pdf/2605.14415
- https://neurips.cc/virtual/2026/poster/139028
- https://neurips.cc/media/neurips-2026/Slides/139028.pdf
- https://cuhk-arise.github.io/SWE-Chain/
- https://huggingface.co/datasets/mhlam/SWE-Chain
- https://github.com/CUHK-ARISE/SWE-Chain (read at `1cd84f0`)

**ChainSWE**
- https://arxiv.org/abs/2607.02606
- https://arxiv.org/pdf/2607.02606
- https://www.alphaxiv.org/abs/2607.02606.md
- https://aclanthology.org/2026.emnlp-main.371/
- https://huggingface.co/datasets/C-lister/ChainSWE
- https://github.com/C-lister/SWE-Edit (read at `cdf4907`)
- https://github.com/microsoft/SWE-Edit
- https://www.alphaxiv.org/abs/2604.26102.md

**SWE-EVO**
- https://arxiv.org/abs/2512.18470
- https://arxiv.org/html/2512.18470v6
- https://github.com/SWE-EVO/SWE-EVO (read at `9b83d5a`)
- https://huggingface.co/datasets/Fsoft-AIC/SWE-EVO
- https://www.swebench.com/SWE-bench/guides/docker_setup/

**ICAE-Bench**
- https://arxiv.org/abs/2607.21217
- https://arxiv.org/pdf/2607.21217
- https://huggingface.co/papers/2607.21217
- https://github.com/ALEX-nlp/ICAE-EVAL (read at `b33fe65`)
- https://github.com/ALEX-nlp/ICAE-EVAL/blob/b33fe65/harness/agent_runner.py
- https://raw.githubusercontent.com/ALEX-nlp/ICAE-EVAL/main/README.md
- https://raw.githubusercontent.com/ALEX-nlp/ICAE-EVAL/main/download_scaffold.sh
- https://zenodo.org/records/21058690

**CompactionBench and CompAct-Bench**
- https://microsoft.com/en-us/research/publication/benchmarking-long-horizon-agent-context-compaction-with-compactionbench
- https://www.microsoft.com/en-us/research/wp-content/uploads/2026/10/CompactionBench_preprint.pdf
- https://raw.githubusercontent.com/Gitlawb/openclaude/main/LICENSE
- https://arxiv.org/abs/2611.25673

**RigorBench**
- https://arxiv.org/abs/2606.22678
- https://arxiv.org/html/2606.22678v2
- https://arxiv.org/pdf/2606.22678v2
- https://github.com/MeherBhaskar/RigorBench (read at `72f38e6`)
- https://github.com/MeherBhaskar/RigorBench/tree/72f38e6/scripts
- https://raw.githubusercontent.com/MeherBhaskar/RigorBench/master/run_eval.py
- https://raw.githubusercontent.com/MeherBhaskar/RigorBench/master/README.md
