# Benchmark research for the ATRIO benchmark

Date: 2026-12-17. This is research to choose what the ATRIO benchmark will run on.

**No ATRIO benchmark has been run yet, and nothing in this file is an ATRIO result.** All scores, costs and timings below are numbers reported by the benchmarks' own authors.

## How to read this file

- Every fact has a link to its source. Where a source is quoted, the quote is copied as written.
- **GUESS:** marks my own inference, with the reason.
- "Not found" means I looked and could not find it; where I looked is stated.
- Where a source could not be read during this research, the file says so.
- Models are named by tier, not by product name, except inside quotes and citations.

## The ATRIO benchmark design this research serves (draft)

These are the planned design rules, still a draft. Each benchmark below is judged against them.

- **Paired runs:** plain Claude Code against Claude Code + ATRIO, with the same model tier, tasks, budget and machine image.
  - Draft addition: ATRIO arms at an Autonomous level and a Delegate level. Both levels are a design request in ATRIO and are not built yet.
- **Focus:** long, multi-step software work, where each step builds on the last.
- **Stop rules:**
  - Both arms get the same token cap.
  - The cap can be any number at or above 10M tokens, or No limit / "until the queue is merged". 10M is the lowest cap that may be set, not the cap itself.
- **Platform:** ATRIO is proven only on Windows 11. On Linux (WSL), its installer and tests pass, but no role has run yet. So the pilot first has to prove ATRIO runs in each benchmark's container.
- **Cost:** tokens per solved task, and wall-clock time.
- **Baseline:** we run our own plain Claude Code baseline. Published scores only check that our baseline lands near them.

---

## 1. Summary

| Benchmark | Long multi-step work? | Runs Claude Code? | Ready to run? | Suggested role |
|---|---|---|---|---|
| **Multi-step SWE** | Yes: 5–15 steps per task, each on the agent's own code | Yes: built-in Harbor agent `claude-code` | Yes: public repo, MIT | Main |
| **SWE-Chain** (not the same as ChainSWE) | Yes: up to 17 release steps, hours per chain | Yes: evaluated in the paper | No: code URL not found | Main, once the code is found |
| **ChainSWE** | Partly: 3–5 bugs in sequence | Not evaluated; fixed SWE-Edit scaffold | Data yes (MIT); harness repo not read | Cheap pilot and smoke test |
| **SWE-EVO** | No: one release jump per task | No: OpenHands and SWE-agent only | Repo yes (MIT) | Weak fit; it is the base CompactionBench builds on |
| **ICAE-Bench** | A different skill: build from a fuzzy spec and ask questions | Yes: the default runner | Repo yes; no LICENSE file found | Optional; tests asking and escalation |
| **CompactionBench** (method) | Yes: multi-turn sessions on SWE-EVO | Not directly; it uses OpenClaude, a fork derived from Claude Code | No code or data published | Method only: rebuild the protocol |
| **RigorBench** (method) | No: short process tasks | Not tested | Repo yes, no licence found | Method only: borrow the process metrics |

### What follows for the design

1. **CompactionBench can't be downloaded.** Its publication page lists no code or data ([MSR page](https://microsoft.com/en-us/research/publication/benchmarking-long-horizon-agent-context-compaction-with-compactionbench)). A compaction test would have to rebuild its protocol.
2. **Multi-step SWE is the closest match to long multi-step work.**
   - Claude Code is a built-in agent.
   - "Step k starts from the workspace that the agent left after step k-1".
   - "Most tasks ask the agent to maintain a handoff note in the workspace".
   - Source: [paper](https://arxiv.org/pdf/2611.07166).
3. **The token cap has to be set per benchmark, well above the 10M minimum.**
   - SWE-Chain reports average tokens per chain of 61.1M–350.7M across its 9 agent-and-model setups ([paper](https://arxiv.org/pdf/2605.14415), Table 5: "Average … token usage … per chain").
   - Single chains are not reported and can be higher.
   - **GUESS:** an SWE-Chain arm needs a per-chain cap of at least ~400M tokens, the same on both arms, or No limit until the chain ends. Reason: the highest average plus a margin. ATRIO's own overhead is unmeasured, so pilot runs should set the final number.
4. **Every benchmark here runs in Linux containers, and none offers Windows.** So proving ATRIO installs and runs in a Linux container comes first.
5. **Headless runs need ATRIO to run without a person at the keyboard.**
   - SWE-Chain says "we invoke all agents in headless mode" ([paper](https://arxiv.org/html/2605.14415)). Harbor also runs agents unattended.
   - ATRIO today starts with the person running `/atrio`, which asks questions.
   - **GUESS:** the planned Autonomous level, or ATRIO preconfigured in the image, is needed before any paired run.
6. **ATRIO has to be built into the task image.**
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
- Paper: <https://arxiv.org/abs/2611.07166>, v1 dated 2026-11-06. The PDF title page lists Klavis AI ([PDF](https://arxiv.org/pdf/2611.07166)).
- Site and leaderboard: <https://multistepswe.com>. It says "9 models" and "2,483 runs". The table needs JavaScript and was not read.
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
- The paper's two best results, 18.5% and 17.8% of tasks solved, both came from Claude Code with Claude models (PDF, Table 9).
- **GUESS:** the ATRIO arm would be Claude Code with ATRIO pre-installed in the task image, or a custom Harbor agent. Neither is documented for ATRIO.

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
- Harbor's defaults when a task sets nothing are 1 CPU, 2 GB RAM and 10 GB storage ([task config](https://www.mintlify.com/harbor-framework/harbor/api/task-config)). The sample task overrides them.
- **GUESS:** the images are Linux. The tasks are Docker toolchains, and nothing mentions Windows.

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
| Rule | Fit |
|---|---|
| Paired runs | Same Harbor command with a different agent setup |
| Long multi-step work | Best fit of the six |
| Stop rules | Per-step time limits exist. **GUESS:** the token cap must come from pilot measurements and is likely far above 10M. |
| Linux | Yes (**GUESS**, see above) |
| Cost | Long wall time. A pilot should use the shortest tasks. |

---

## 4. SWE-Chain (arXiv 2605.14415)

### Where it is
- Paper: <https://arxiv.org/abs/2605.14415>, v1 dated 2026-05-14.
- NeurIPS 2026 poster: <https://neurips.cc/virtual/2026/poster/139028>.
- Project page: <https://cuhk-arise.github.io/SWE-Chain/>. It needs JavaScript, and no content was read.
- Dataset: <https://huggingface.co/datasets/mhlam/SWE-Chain>. 155 rows, one per version step. The card's README is empty.
- Code: the paper says "We implement and open-source a lightweight yet scalable pipeline". It shows a "GitHub Code" label, but no URL could be read from the [HTML](https://arxiv.org/html/2605.14415), the [PDF](https://arxiv.org/pdf/2605.14415) or the [slides](https://neurips.cc/media/neurips-2026/Slides/139028.pdf). **Not found.**

### Licence
- Dataset: Apache-2.0 ([HF card](https://huggingface.co/datasets/mhlam/SWE-Chain)).
- Code: not found.
- The source packages' licences are MIT, BSD-3-Clause and Apache-2.0 ([PDF](https://arxiv.org/pdf/2605.14415), Table 7).

### Runner ([HTML](https://arxiv.org/html/2605.14415))
- "We invoke all agents in headless mode through a unified harness", following Terminal-Bench.
- One persistent container per chain. The agent works as a non-root user in `/app`.
- Grading runs in a separate container.

### Does it take Claude Code? Yes, it was evaluated.
- Agents tested: Claude Code 2.1.113–2.1.126, Codex CLI 0.121.0–0.128.0 and OpenCode 1.14.18–1.14.32 ([HTML](https://arxiv.org/html/2605.14415)).
- Best result: Claude Code with a strong-tier Claude model in the Build+Fix regime, 60.8% resolving and 68.5% F1 ([abstract](https://arxiv.org/abs/2605.14415)).
- The exact Claude Code flags and permission mode are not stated.

### Task images
- "Each Dockerfile pins the Python interpreter and cross-version dependencies" ([HTML](https://arxiv.org/html/2605.14415)). Each chain has its own environment.
- Image hosting and size: not stated.
- **GUESS:** Linux, since the setup follows Terminal-Bench.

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
| Rule | Fit |
|---|---|
| Paired runs | Straightforward once the harness code is found |
| Long multi-step work | Strong |
| Stop rules | **GUESS:** at least ~400M tokens per chain on both arms, or "until the chain ends" (see section 1, item 3) |
| Linux | Yes (**GUESS**) |
| Cost | The most expensive per unit of the six. **GUESS:** a 2–3 chain subset is the realistic scope for paired runs. |

---

## 5. ChainSWE (arXiv 2607.02606)

### Where it is
- Paper: <https://arxiv.org/abs/2607.02606>, v2 dated 2026-09-01. EMNLP 2026: <https://aclanthology.org/2026.emnlp-main.371/>.
- The paper says "Our data and code are available at C-lister/ChainSWE" and names no host ([PDF](https://arxiv.org/pdf/2607.02606)).
- Hugging Face: <https://huggingface.co/datasets/C-lister/ChainSWE>. 19.8 MB, data files only.
- Harness:
  - The HF card says "Evaluation is run with the SWE-Edit" and links github.com/C-lister/SWE-Edit, which was not read during this research.
  - The upstream SWE-Edit is <https://github.com/microsoft/SWE-Edit> (MIT), from the [SWE-Edit paper](https://www.alphaxiv.org/abs/2604.26102.md).
- Leaderboard: not found.

### Licence
- Dataset: MIT ([HF card](https://huggingface.co/datasets/C-lister/ChainSWE)).
- Paper: CC BY 4.0 (ACL Anthology).
- C-lister's harness repo: not read.

### Runner
- A fixed scaffold, "SWE-EDIT … a variant of SWE-AGENT", run in three context modes: BASELINE, SUMMARIZE and SUB-AGENT ([paper text](https://www.alphaxiv.org/abs/2607.02606.md)).

### Does it take Claude Code? It was not evaluated, and no adapter is documented.
- Claude Code appears only in the related work section.
- **GUESS:** grading replays each bug's FAIL_TO_PASS and PASS_TO_PASS tests in the chain's container, so a Claude Code wrapper is feasible. It would have to be written.

### Task images
- The source benchmarks "ship pre-built Docker images". One environment per chain is reset to the chain's base commit ([paper text](https://www.alphaxiv.org/abs/2607.02606.md)).
- An image named on the HF card: `swerebench/sweb.eval.x86_64.jackdewinter_1776_pymarkdown-1246`.
- **GUESS:** Linux x86_64. The paper's server was x86_64, and some image tags say so.
- Size: not stated. **GUESS:** several GB each, like other SWE-bench-style images.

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
- Chains are short (3–5 bugs). **GUESS:** too short on their own to show a benefit from persistent roles.
- It is the cheapest of the six, so it suits a pilot and harness smoke test.
- SEQ versus SEQ+MEM mirrors "carry state forward or not", which suits a handover check.

---

## 6. SWE-EVO (arXiv 2512.18470)

### Where it is
- Paper: <https://arxiv.org/abs/2512.18470>, latest v6 dated 2026-05-22.
- Code: <https://github.com/SWE-EVO/SWE-EVO>.
  - v2 of the paper gave github.com/bdqnghi/SWE-EVO. **GUESS:** the repo moved.
- Hugging Face dataset: none found (searched Hugging Face and the repo). The repo has a `make_hf_dataset.py` script and a local `hf_out/` folder.

### Licence
- Code: MIT (repo).
- Data: no separate licence found. **GUESS:** covered by the repo's MIT licence.

### Runner
- OpenHands (CodeActAgent) or SWE-agent.
- Scored with `python SWE-bench/evaluate_instance.py --scaffold <OpenHands|SWE-agent>` (repo README).

### Does it take Claude Code? No.
- The README says it "Supports evaluation via OpenHands and SWE-agent". Claude Code is not mentioned.
- **GUESS:** Claude Code's output would need converting into a trajectory format the scorer accepts.

### Task images
- Each instance has an "Instance-level Docker image that provides an execution environment".
- Environments are inherited from SWE-bench ([v6](https://arxiv.org/html/2512.18470v6)).
- Hosting, size and OS: not stated. **GUESS:** Linux, like SWE-bench.
- **GUESS:** disk needs on SWE-bench's scale. SWE-bench's guide asks for "at least 120GB free" and "16GB+ RAM", and 8 CPUs for Docker Desktop on macOS/Windows ([SWE-bench Docker guide](https://www.swebench.com/SWE-bench/guides/docker_setup/)). Those are SWE-bench's figures, not SWE-EVO's.

### One run ([v6](https://arxiv.org/html/2512.18470v6))
- Limits: 100 iterations (OpenHands) or 100 LLM calls (SWE-agent).
- Network: "we block internet access".
- Tokens, time and cost: not reported.

### Tasks and scoring
- 48 tasks from 7 Python repos, 26 of them from dvc.
- Each task is one release-to-release jump. There is no chain, and the agent does not build on its own earlier code. A PR-by-PR variant is future work.
- Metrics: Resolved Rate, Patch Apply Rate and Fix Rate. The best v6 result is 25%.

### Fit with the design
- Each task is a large single change, so it tests planning one big change, not persistence across steps.
- **GUESS:** its main use here is as the base CompactionBench builds on (section 8).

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
- The other Zenodo records' terms, including the gated bundle's, were not read.

### Runner
- `./run.sh` or `python -m harness.orchestrator run`, with `--eval-mode full|lite` ([repo](https://github.com/ALEX-nlp/ICAE-EVAL)).

### Does it take Claude Code? Yes, it is the default runner.
- Claude Code runs through the Claude Agent SDK. OpenHands is the alternative.
- Setup is in `~/.claude/settings.json`, with permission prompts skipped. The README warns: "Use it only on a dedicated benchmark machine or in a properly isolated environment." ([README](https://raw.githubusercontent.com/ALEX-nlp/ICAE-EVAL/main/README.md))
- Not found: whether Claude Code runs on the host or inside the task container. That decides where ATRIO would be installed.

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
- Timeouts and hardware: not stated.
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
- This is not long multi-step work. It tests asking the right questions under a vague spec, which relates to the design's escalation and abstention measures.
- **GUESS:** its simulated user could act as the stand-in person who answers the ATRIO org's questions. It only knows requirement facts, not design preferences.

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
  - OpenClaude is a community fork derived from Claude Code, not affiliated with Anthropic.
  - Its LICENSE says only the contributors' changes are MIT, and "The underlying derived code remains subject to Anthropic's copyright" ([LICENSE](https://raw.githubusercontent.com/Gitlawb/openclaude/main/LICENSE)).
- **Trials:** 5 per configuration.

**Cost** (PDF Table 3, "Avg. across tasks & trials")

| Config | Input tokens | Time |
|---|---|---|
| Sync-H | 34.0M | 29.25 min |
| Sync-L | 22.9M | 30.77 min |
| APEC | 22.6M | 27.82 min |

### Fit with the design
- It can't be downloaded, so it can only be rebuilt.
- **GUESS:** the method transfers to plain Claude Code with its own compaction, against ATRIO with role state files. It needs only a resumable session, a threshold and final tests.
- To see what was lost, not only the final score, a rebuild would add per-turn tests on the saved checkpoints.
- **GUESS:** a rebuilt version needs a token cap of at least ~40M per task. Reason: the highest Table 3 average for these three setups (34.0M), plus a margin.

### A different benchmark with a similar name: CompAct-Bench ([arXiv 2611.25673](https://arxiv.org/abs/2611.25673))
- It inserts compaction points into successful agent runs, then lets the same agent continue. Domains are BrowseComp, SWE-bench and an internal set.
- No code was found.

---

## 9. RigorBench (method)

### Where it is
- Paper: <https://arxiv.org/abs/2606.22678>. Cite v2:
  - v1 had 30 tasks and 5 pillars.
  - v2 has 100 tasks and 7 pillars ([v2 HTML](https://arxiv.org/html/2606.22678v2)).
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
  - Atomic Transition Integrity (ATI), which runs build and tests after each file change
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
- The repo's `scripts/` folder was not read.
- The README's Quick Start shows `agent-rigor wrap claude-code`, a wrapper from the authors' own product ([README](https://raw.githubusercontent.com/MeherBhaskar/RigorBench/master/README.md)).

### Does it take Claude Code?
- Claude Code was not tested as a harness in the paper.

### Fit with the design
- **GUESS:** EE, RE, PF and TAD can be computed from Claude Code transcripts and the final repo of our own long runs. That would give a process measure without running RigorBench's short tasks.
- ATI needs builds replayed after each change, which is extra work.
- Use it as a measurement method, not a scoreboard.

---

## 10. Suggested pilot (a proposal)

1. **Step 0:** prove ATRIO installs, and one role runs, inside one Linux task image (Harbor or ChainSWE), with no network after the build.
2. **ChainSWE:** about 10 chains, both arms, 3 runs each. Needs a Claude Code wrapper first.
3. **Multi-step SWE:** 2–3 of the shortest tasks, both arms, 1 run each, to measure tokens and time.
4. **Set each benchmark's token cap from the pilot's measured tokens.** The cap must be at or above the 10M minimum and the same on both arms. For SWE-Chain that means at least ~400M per chain (**GUESS**, section 1 item 3).

## 11. Still open

- SWE-Chain's harness code URL: the project page needs a JavaScript browser.
- ChainSWE's harness repo (github.com/C-lister/SWE-Edit): licence and how to plug in another agent.
- Multi-step SWE: `task.toml` values for tasks other than the one sample.
- Image sizes for every benchmark: none states them. Measure after a pull or build.
- ICAE-Bench: whether Claude Code runs on the host or in the container; terms of the gated Zenodo bundle.
- RigorBench: licence; contents of `scripts/`.

## Sources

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
- https://www.mintlify.com/harbor-framework/harbor/api/task-config

**SWE-Chain**
- https://arxiv.org/abs/2605.14415
- https://arxiv.org/html/2605.14415
- https://arxiv.org/pdf/2605.14415
- https://neurips.cc/virtual/2026/poster/139028
- https://neurips.cc/media/neurips-2026/Slides/139028.pdf
- https://cuhk-arise.github.io/SWE-Chain/
- https://huggingface.co/datasets/mhlam/SWE-Chain

**ChainSWE**
- https://arxiv.org/abs/2607.02606
- https://arxiv.org/pdf/2607.02606
- https://www.alphaxiv.org/abs/2607.02606.md
- https://aclanthology.org/2026.emnlp-main.371/
- https://huggingface.co/datasets/C-lister/ChainSWE
- https://github.com/microsoft/SWE-Edit
- https://www.alphaxiv.org/abs/2604.26102.md

**SWE-EVO**
- https://arxiv.org/abs/2512.18470
- https://arxiv.org/html/2512.18470v6
- https://github.com/SWE-EVO/SWE-EVO
- https://www.swebench.com/SWE-bench/guides/docker_setup/

**ICAE-Bench**
- https://arxiv.org/abs/2607.21217
- https://arxiv.org/pdf/2607.21217
- https://huggingface.co/papers/2607.21217
- https://github.com/ALEX-nlp/ICAE-EVAL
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
- https://github.com/MeherBhaskar/RigorBench
- https://raw.githubusercontent.com/MeherBhaskar/RigorBench/master/run_eval.py
- https://raw.githubusercontent.com/MeherBhaskar/RigorBench/master/README.md
