# Review B0: the benchmark survey

- **Reviewed:** `research/benchmarks.md` at commit `d6ce6f1`. The file has not changed since then: `git diff d6ce6f1 HEAD` touches only `board/state/tl.md`.
- **Date:** 2026-12-17.
- **Reviewer:** a fresh AI reviewer agent. It had no part in writing the survey and changed nothing in it.
- **Method:**
  - Each arXiv paper was read from its abstract page and its HTML full text. Quotes were matched against the HTML text.
  - CompactionBench was read from its PDF (converted to text) and its Microsoft Research page.
  - Each GitHub repository was shallow-cloned and read at the commit noted below. LICENSE files and README files were read from the commit, not from a summary.
  - Hugging Face facts come from the Hub API and the datasets-server API. Zenodo facts come from the Zenodo records API.
  - Image sizes come from the Docker Hub API (`full_size`, the compressed size of the image's amd64 layers). They are not the size on disk after a pull, which is usually larger.
  - No benchmark code was run.

Repository commits read: Multi-step-SWE `346719b`; harbor `576dc04`; CUHK-ARISE/SWE-Chain `1cd84f0`; C-lister/SWE-Edit `cdf4907`; microsoft/SWE-Edit (LICENSE only); SWE-EVO/SWE-EVO `9b83d5a` (bdqnghi/SWE-EVO resolves to the same commit); ALEX-nlp/ICAE-EVAL `b33fe65`; MeherBhaskar/RigorBench `72f38e6`.

## Verdict: FAIL as it stands. Phase B can start from it once the corrections below are made.

Most of the survey's sourced facts hold. Of the 126 rows in the table below, 102 are CONFIRMED. The quotes match their sources, and the numbers taken from tables are right. The verdict is FAIL for three reasons:

1. **Several "not found" statements are false, and one of them drives a recommendation.**
   - SWE-Chain's code is linked from the very HTML page the survey says it read. It is public, licensed Apache-2.0, and runs Claude Code natively.
   - SWE-EVO has a Hugging Face dataset, with a licence tag the survey says does not exist.
   - Harbor's resource defaults are stated wrongly.
   - ICAE-Bench's "host or container" question is answered by the paper and by the runner's code.
   - In a public file that outsiders will use to judge the benchmark's honesty, each of these reads as a false statement.
2. **The design section and the "Suggested role" column describe a design the CEO did not accept.** They conflict with the design decided on 2026-12-17 on the arms, the stop rule, the cost reading and the benchmark order (see "Design differences" below). An outsider reading the public file would take the draft to be the plan.
3. **The runner facts phase B needs are missing for every benchmark.** They are listed per benchmark under "Phase B's gaps" below, filled in where this review found them.

## Claims checked

Results: CONFIRMED · PARTLY · NOT SUPPORTED · WRONG · COULD NOT OPEN.

| # | Section | Claim (short) | Source opened | Result | Note |
|---|---|---|---|---|---|
| 1 | Draft design, "Platform" | ATRIO is proven only on Windows 11. On Linux, the installer and tests pass, but no role has run | ATRIO public README | PARTLY | Unsourced in the survey. The README says the installer "and an early test suite passed once, in December 2026; no role has run there yet". "Tests pass" overstates "passed once". |
| 2 | §1 item 1 | The CompactionBench page lists no code or data | MSR publication page | CONFIRMED | No GitHub, dataset or download link for the paper. The site menu only. |
| 3 | §1 item 2, §3 | Quote: "Step k starts from the workspace that the agent left after step k-1" | arXiv HTML 2611.07166 | CONFIRMED | The letters k and k-1 are mathematical symbols in the source. |
| 4 | §1 item 2, §3 | Quote: "Most tasks ask the agent to maintain a handoff note in the workspace" | arXiv HTML 2611.07166, App. A | CONFIRMED | |
| 5 | §1 item 3, §4 | SWE-Chain averages 61.1M–350.7M tokens per chain across 9 setups (Table 5) | arXiv HTML 2605.14415, Table 5 | CONFIRMED | Lowest 61.1M (OpenCode, GPT-5.4); highest 350.7M (Claude Code, Claude-Opus-4.7). The caption reads "Average efficiency, cost, token usage and tool-use statistics per chain". |
| 6 | §1 item 3 | Token use of single chains is not reported | same | CONFIRMED | Table 5 gives averages only. App. K gives the cost of a single chain, in currency, not in tokens. |
| 7 | §1 item 4 | Every benchmark runs in Linux containers, and none offers Windows | Harbor docs (`tasks/windows-tasks.mdx`, `tasks/configuration.mdx`); each runner | PARTLY | Every benchmark's tasks are Linux. But Harbor itself supports Windows task containers (`environment.os = "windows"`). |
| 8 | §1 item 5, §4 | Quote: "we invoke all agents in headless mode" | arXiv HTML 2605.14415 §3 | CONFIRMED | |
| 9 | §1 item 6 | ATRIO installs with `git clone` and `install.py`, and needs Python 3.13+ | ATRIO public README | CONFIRMED | |
| 10 | §1 item 6, §6 | SWE-EVO: "we block internet access" | arXiv HTML 2512.18470v6 | CONFIRMED | |
| 11 | §1 item 6, §4 | SWE-Chain blocks some hosts and forbids network tools | arXiv HTML 2605.14415 §3, App. D | CONFIRMED | |
| 12 | §1 item 6, §3 | The Multi-step SWE sample task sets the agent's network to `"no-network"` | `tasks/lua-vm-version-chain/task.toml` | CONFIRMED | The `[environment]` network is `"public"` while the image is set up. Only the agent phase is offline. |
| 13 | §1 item 6, §7 | ICAE-Bench uses `python:3.11` | `download_scaffold.sh` | CONFIRMED | |
| 14 | §1 table, §4 | SWE-Chain is "Not ready: code URL not found" | arXiv HTML 2605.14415 | **WRONG** | The HTML's "GitHub Code" link is `https://github.com/CUHK-ARISE/SWE-Chain`: Apache-2.0, with the runner, the scorer and per-package Dockerfiles. |
| 15 | §1 table, §6 | SWE-EVO cannot run Claude Code: OpenHands and SWE-agent only | SWE-EVO README, `SWE-bench/evaluate_instance.py` | PARTLY | True of the trajectory generators. The scorer, however, reads only a patch per instance (`preds.json` with `model_patch`, SWE-agent style), so an outside agent's patches can be scored. |
| 16 | §2 | ChainSWE is arXiv 2607.02606, EMNLP 2026 | arXiv abstract; ACL Anthology | CONFIRMED | |
| 17 | §2 | SWE-Chain is arXiv 2605.14415, a NeurIPS 2026 poster, and evaluated Claude Code | arXiv abstract; NeurIPS page | CONFIRMED | |
| 18 | §3 | Multi-step SWE v1 is dated 2026-11-06 | arXiv abstract page | **WRONG** | v1 was submitted on Wed, 4 Nov 2026, 21:49 UTC. |
| 19 | §3 | The title page lists Klavis AI | arXiv HTML 2611.07166 | CONFIRMED | Checked in the HTML of the same v1, not in the PDF. |
| 20 | §3 | The site says "9 models" and "2,483 runs"; its table needs JavaScript | multistepswe.com | PARTLY | "69 tasks · 2,483 runs" is there, and the table did not load. No "9 models" was found on the page; its "9" is "9 languages". The paper does say nine models. |
| 21 | §3 | Code and tasks are on GitHub under `tasks/` | repo | CONFIRMED | 69 task folders. |
| 22 | §3 | No Hugging Face dataset | HF Hub search | CONFIRMED | None found. |
| 23 | §3 | Repo MIT; "Bundled upstream code retains its original license." | repo LICENSE and README | CONFIRMED | LICENSE: MIT, © 2026 Klavis AI. |
| 24 | §3 | Harbor is Apache-2.0 | harbor LICENSE | CONFIRMED | |
| 25 | §3 | Install command and run commands | Multi-step SWE README | CONFIRMED | The README's run line names a specific model where the survey has `<model>`. |
| 26 | §3 | Harbor quotes on reusing or installing the agent's version | `docs-mintlify/agents/pre-integrated-agents.mdx` | CONFIRMED | |
| 27 | §3 | Quote: "Every harness is used as provided by Harbor, without custom tools or prompts." | arXiv HTML, App. D | CONFIRMED | |
| 28 | §3 | The two best results, 18.5% and 17.8%, came from Claude Code with Claude models (PDF, Table 9) | arXiv HTML, Tables 5 and 9 | PARTLY | Right, but the solve rates are in Table 5. Table 9 gives the harness. |
| 29 | §3 | Each task has an environment Dockerfile and a separate verifier container; images are built locally; no registry or sizes are given | repo; paper App. A | CONFIRMED | No `task.toml` names a `docker_image`. |
| 30 | §3 | Quote: "Resource requirements and time budgets are specified in each `task.toml`" | README | CONFIRMED | |
| 31 | §3 | The Lua sample's values (5 steps, 7 CPUs, 8192/20480 MB, verifier 12288 MB, separate verifier, no-network, 7200/5400 s, mean) | `task.toml` | CONFIRMED | Every value matches. |
| 32 | §3 | Harbor's defaults are 1 CPU, 2 GB RAM and 10 GB storage | mintlify.com page (cited) | **WRONG** | The cited page returns HTTP 410 Gone. Harbor's own docs (`docs-mintlify/tasks/configuration.mdx`) say these fields default to `null`: "When omitted, Harbor leaves CPU sizing to the selected provider" (the same for memory and storage). The 1/2048/10240 values appear only in an example `task.toml`. |
| 33 | §3 | GUESS: the images are Linux | the 69 environment Dockerfiles | CONFIRMED (now a fact) | Base images are Debian bookworm (44), Ubuntu, and Debian-based rust, node and golang images. |
| 34 | §3 | Agent budget per step 2 h (471), 3 h (56), 4 h (47); per task "10–60 h (median 16 h)" | arXiv HTML, Table 4 | CONFIRMED | |
| 35 | §3 | On later steps, "agents spent a median of 45 minutes on each of them." | arXiv HTML §2.7 | CONFIRMED | |
| 36 | §3 | 56 tasks may reach the model API only; the 13 migration tasks have public network | arXiv HTML, Table 4, App. A | CONFIRMED | The repo agrees: 20 tasks `no-network`, 36 `allowlist`, 13 with no agent network set (public). |
| 37 | §3 | Tokens per task are not reported | arXiv HTML | CONFIRMED | No token figures found. |
| 38 | §3 | 69 tasks, 574 steps, 5–15 steps (median 8), 9 languages, C/C++ in 38 tasks | arXiv HTML, Table 4 | CONFIRMED | |
| 39 | §3 | Families: 18/18/20/13 | same | CONFIRMED | |
| 40 | §3 | Solved only if every step passes; Pass@4 and steps passed are also reported | arXiv HTML §3.1 | CONFIRMED | |
| 41 | §3 | Harbor's `"mean"` reward differs from "solved" | README | CONFIRMED | The README: "Harbor's mean reward is not the task solve rate". |
| 42 | §3 | `WORKSPACE_HANDOFF.md` is an example of the handoff note | arXiv HTML, Fig. 5 | CONFIRMED | |
| 43 | §3 | Harbor: "Each step starts a fresh conversation" by default | `docs-mintlify/tasks/multi-step.mdx` | CONFIRMED | `--resume-trajectory` continues the session instead. |
| 44 | §4 | SWE-Chain v1 is dated 2026-05-14 | arXiv abstract | CONFIRMED | |
| 45 | §4 | The project page needs JavaScript; no content was read | project page | CONFIRMED | The static HTML is 725 bytes, with no links. |
| 46 | §4 | HF dataset: 155 rows, one per version step; the card's README is empty | HF API and datasets-server | CONFIRMED | The README holds front matter only. |
| 47 | §4 | Quote: "We implement and open-source a lightweight yet scalable pipeline"; the GitHub Code URL cannot be read from the HTML | arXiv HTML | PARTLY | The quote matches. The URL claim is wrong: see row 14. |
| 48 | §4 | Dataset licence Apache-2.0 | HF card | CONFIRMED | |
| 49 | §4 | Code licence: not found | CUHK-ARISE/SWE-Chain LICENSE | **WRONG** | Apache License 2.0. |
| 50 | §4 | The source packages' licences are MIT, BSD-3-Clause and Apache-2.0 (Table 7) | arXiv HTML, Table 7 | CONFIRMED | Six MIT, two BSD-3-Clause, one Apache-2.0. |
| 51 | §4 | "a unified harness", following Terminal-Bench | arXiv HTML §3 | CONFIRMED | |
| 52 | §4 | One persistent container per chain; the agent is a non-root user in `/app` | same | CONFIRMED | |
| 53 | §4 | Grading runs in a separate container | same | CONFIRMED | The paper: "an isolated container built from the target package version". |
| 54 | §4 | Agent versions: Claude Code 2.1.113–2.1.126, Codex CLI, OpenCode | same | CONFIRMED | |
| 55 | §4 | Best result 60.8% resolving and 68.5% F1 | arXiv abstract | CONFIRMED | |
| 56 | §4 | The exact Claude Code flags and permission mode are not stated | paper; `agent/claudecode.py` in the code repo | PARTLY | True of the paper. The code states them: see the runner facts below. |
| 57 | §4 | Quote: "Each Dockerfile pins the Python interpreter and cross-version dependencies" | arXiv HTML | CONFIRMED | |
| 58 | §4 | Image hosting and size: not stated | code repo | PARTLY | Images are built locally by `build.py` from the repo's `dockerfiles/`, on `python:3.9/3.10/3.11-slim` bases. Their sizes are not stated anywhere. |
| 59 | §4 | Per-chain wall time 2.12–4.13 h (Build) and 2.28–4.84 h (Build+Fix); tool calls 1,057–2,008 | arXiv HTML, Table 5 | CONFIRMED | |
| 60 | §4 | Blacklist quote (§3.1); App. D "Forbidden Tools" | arXiv HTML | CONFIRMED | The repo's `agent/claudecode-settings.json` deny list matches App. D. |
| 61 | §4 | CPU, RAM and disk: not stated | arXiv HTML | CONFIRMED | |
| 62 | §4 | No repeats "because long-horizon evaluation is costly" (App. K) | arXiv HTML | CONFIRMED | |
| 63 | §4 | 12 chains, 9 packages, 155 transitions | arXiv abstract | CONFIRMED | |
| 64 | §4 | 1,660 requirements (abstract) and 1,659 (NeurIPS page) | both | CONFIRMED | |
| 65 | §4 | Up to 17 steps (`step_id` 0–16) | datasets-server statistics | CONFIRMED | Flask's chain has 17 rows. |
| 66 | §4 | Metrics: Resolving, Precision, F1, Final Passing | arXiv HTML §4 | CONFIRMED | |
| 67 | §4 | A new agent session each step, "to avoid distractions from history compactions" | arXiv HTML §3 | CONFIRMED | |
| 68 | §5 | ChainSWE v2 is dated 2026-09-01; ACL Anthology URL | arXiv abstract; ACL page | CONFIRMED | |
| 69 | §5 | Quote: "Our data and code are available at C-lister/ChainSWE", with no host named | arXiv HTML | CONFIRMED | `github.com/C-lister/ChainSWE` does not exist. The name matches the HF dataset. |
| 70 | §5 | HF dataset: 19.8 MB, data files only | HF API | CONFIRMED | 19,754,926 bytes: a README and four parquet files. |
| 71 | §5 | The HF card says "Evaluation is run with the SWE-Edit", linking C-lister/SWE-Edit | HF card | CONFIRMED | That repo is a fork of microsoft/SWE-Edit with `evaluation/chainswe/` added (commit "Support for ChainSWE"). |
| 72 | §5 | Upstream microsoft/SWE-Edit is MIT; SWE-Edit paper | LICENSE; arXiv 2604.26102 | CONFIRMED | Checked on arXiv, not on alphaxiv. |
| 73 | §5 | Dataset MIT; paper CC BY 4.0 | HF card; ACL page | CONFIRMED | |
| 74 | §5 | Quote: "SWE-EDIT … a variant of SWE-AGENT"; modes BASELINE, SUMMARIZE, SUB-AGENT | arXiv HTML §4 | CONFIRMED | Same words. The arXiv HTML writes them in ordinary case (small capitals in the PDF). |
| 75 | §5 | Claude Code appears only in related work | arXiv HTML | CONFIRMED | One mention, in §2. |
| 76 | §5 | The source benchmarks "ship pre-built Docker images"; one environment per chain, reset to the base commit | arXiv HTML §3 | CONFIRMED | |
| 77 | §5 | The image `swerebench/...pymarkdown-1246` is named on the HF card | HF card; datasets-server rows | PARTLY | The name is in the dataset's rows (`docker_image`), not in the card's text. |
| 78 | §5 | GUESS: Linux x86_64 | Docker Hub API, three sample images | CONFIRMED (now a fact) | linux/amd64. 93 of the 213 image names also say `x86_64`. |
| 79 | §5 | GUESS: several GB per image | Docker Hub API, all 213 images of the `unique` split | PARTLY | Compressed sizes run from 0.45 to 8.6 GB, about 335 GB in total. "Several GB" holds for many images, not all. |
| 80 | §5 | Quote: "CPU-only Linux server (x86_64) with 32 cores and 64 GB of RAM", 4 runs in parallel | arXiv HTML §4 | CONFIRMED | |
| 81 | §5 | Quote: 100 turns and a 30-minute timeout per instance; an "instance" is likely one bug | arXiv HTML §4; runner `main.py` | CONFIRMED | The runner's `--timeout` defaults to 1800 s per agent run, that is, per bug. |
| 82 | §5 | Cost per chain is reported in currency only (Table 2), across the stated range | arXiv HTML, Table 2 and §5 | CONFIRMED | |
| 83 | §5 | Total tokens are not reported, only peak context | arXiv HTML §5, App. | CONFIRMED | Cost is "computed from the input and output tokens", but the totals are not given. |
| 84 | §5 | 100 chains, 304 bugs, 54 repos, average length 3.04 | arXiv HTML §3 | CONFIRMED | |
| 85 | §5 | HF splits 142/92/142 = 376 sequences and 1,504 fixes; `unique` 213/956 is "not additional data" | HF card | CONFIRMED | |
| 86 | §5 | Modes ORACLE, SEQ and SEQ+MEM as described | arXiv HTML §4.3 | CONFIRMED | |
| 87 | §5 | A chain succeeds only if every bug is resolved | arXiv HTML | CONFIRMED | |
| 88 | §5 | Per-bug accuracy 58.9% (ORACLE) and 36.5% (SEQ); drops "by up to 70%" at deeper positions | arXiv HTML §1, §5 | CONFIRMED | The 70% is measured against the single-issue (Oracle) setting. |
| 89 | §6 | SWE-EVO v6 is dated 2026-05-22 | arXiv abstract | CONFIRMED | |
| 90 | §6 | Code at SWE-EVO/SWE-EVO; v2 gave bdqnghi/SWE-EVO; GUESS: it moved | arXiv HTML v2, v5, v6; both repos | CONFIRMED | Both URLs serve the same commit `9b83d5a`. |
| 91 | §6 | No Hugging Face dataset | HF Hub API | **WRONG** | `Fsoft-AIC/SWE-EVO` exists: 48 rows, cites arXiv 2512.18470, and names each instance's Docker image. |
| 92 | §6 | `make_hf_dataset.py` and `hf_out/` are in the repo | repo tree | CONFIRMED | `hf_out/hf_dataset/test/` holds an arrow file. |
| 93 | §6 | Code: MIT | repo LICENSE | PARTLY | MIT, but its copyright line is "Copyright (c) 2023 Carlos E Jimenez, John Yang, …": the SWE-bench licence, carried over. |
| 94 | §6 | Data: no separate licence; GUESS: the repo's MIT | HF dataset card | **WRONG** | The HF card's metadata says `license: apache-2.0`, while its text says "released under the MIT License". The two conflict, and the conflict needs resolving before the data is used. |
| 95 | §6 | Runners: OpenHands (CodeActAgent) or SWE-agent; scored with `evaluate_instance.py --scaffold` | README | CONFIRMED | |
| 96 | §6 | Quote: "Supports evaluation via OpenHands and SWE-agent" | README | CONFIRMED | Links in the source. |
| 97 | §6 | Quote: "Instance-level Docker image that provides an execution environment"; environments inherited from SWE-bench | arXiv HTML v6 | CONFIRMED | |
| 98 | §6 | Image hosting, size and OS: not stated | HF dataset rows; Docker Hub API | PARTLY | True of the paper. The dataset names 42 images on Docker Hub (`xingyaoww/sweb.eval.x86_64.*`, 1.05–3.0 GB compressed, about 71 GB in total) and 6 on `ghcr.io/epoch-research` (size not checked). |
| 99 | §6 | SWE-bench's guide: "at least 120GB free", "16GB+ RAM", 8 CPUs for Docker Desktop | swebench.com guide | CONFIRMED | |
| 100 | §6 | Limits of 100 iterations or 100 LLM calls; tokens, time and cost not reported | arXiv HTML v6 §4 | CONFIRMED | |
| 101 | §6 | 48 tasks, 7 repos, 26 from dvc | arXiv abstract; Table 5 | CONFIRMED | |
| 102 | §6 | A PR-by-PR variant is future work | arXiv HTML v2, v5, v6 | **NOT SUPPORTED** | Not found in any of the three versions. v6's future work is multilingual and downstream-application evolution. |
| 103 | §6 | Metrics; the best v6 result is 25% | arXiv abstract | CONFIRMED | |
| 104 | §7 | ICAE: repo; quote "Our benchmark, dataset, and evaluation code are available at"; HF paper page | arXiv HTML; HF | CONFIRMED | |
| 105 | §7 | `download_scaffold.sh` pulls images and downloads the Zenodo items, including the "Gated PRD / oracle / alias bundle" | script | CONFIRMED | |
| 106 | §7 | An Apache 2.0 badge, but no LICENSE file | repo tree; README | CONFIRMED | The badge links to an empty address. No licence file anywhere in the tree. |
| 107 | §7 | Kotlin image record: CC BY 4.0, 563.5 MB | Zenodo API, record 21058690 | CONFIRMED | 563,503,616 bytes. |
| 108 | §7 | Runner commands; Claude Code through the Agent SDK by default, OpenHands as the alternative; the settings and the README warning | README; `harness/agent_runner.py` | CONFIRMED | |
| 109 | §7 | Not found: whether Claude Code runs on the host or in the container | arXiv HTML §III; `harness/agent_runner.py`; `harness/prompt_templates/task_docker.md` | **WRONG** (it is findable) | Claude Code runs on the host as an SDK subprocess, with its working directory on the host. It works inside the task container through `docker exec`, and the container's work directory is mounted from the host. The paper: the agent implements "entirely inside that container". |
| 110 | §7 | "Eleven images cover the twelve benchmark languages"; 10 official images plus a Kotlin tar | script | CONFIRMED | The ten include `mcr.microsoft.com/dotnet/sdk:8.0` and `eclipse-temurin:17`. |
| 111 | §7 | Three model endpoints; "answers come from hidden ground truth"; "a budget of 16 queries"; `--query-count`; Figure 11 caption; the 50-task warning; 480 tasks (12 × 40), Lite 50; L1–L3; the scores | README; arXiv HTML | CONFIRMED | |
| 112 | §7 | Timeouts and hardware: not stated | arXiv HTML; `harness/agent_runner.py`, `orchestrator.py` | PARTLY | Not in the paper. The runner defaults are a 7200 s timeout per task, 200 turns at most, and a 900 s inactivity watchdog. No CPU or memory limit is set on the containers. |
| 113 | §8 | CompactionBench is a Preprints.org preprint, November 2026, DOI 10.20944/preprints202611.0780.v1, from Microsoft and UIUC; no code, data or repo | MSR page; PDF | CONFIRMED | |
| 114 | §8 | Built from SWE-EVO; changelog items become turns; 8 transitions, 4 repos, 315 items; Git history and tags stripped | PDF, App. A | CONFIRMED | |
| 115 | §8 | Trigger (400K−128K)×ρ; Sync-H 90%, Sync-L 50%, APEC soft 50% and hard 90%; summary cap 20K; a 1M sensitivity run | PDF §4–5 | CONFIRMED | |
| 116 | §8 | Quote: "We evaluate the final cumulative source patch using repository tests", weighted by test count; checkpoints after each request; no per-turn probes | PDF, App. A | CONFIRMED | |
| 117 | §8 | OpenClaude plus a custom adapter, with Pier managing the containers; Claude Code not evaluated; 5 trials | PDF §5.1, App. A | CONFIRMED | The main model is GPT-5.6 Sol (the survey does not say). |
| 118 | §8 | OpenClaude: only the contributors' changes are MIT; quote "The underlying derived code remains subject to Anthropic's copyright"; "not affiliated with Anthropic" | OpenClaude LICENSE | PARTLY | The quote matches. The LICENSE says the project "does not have Anthropic's authorization to distribute their proprietary source". It does not use the word "affiliated". |
| 119 | §8 | Table 3: 34.0M/22.9M/22.6M input tokens; 29.25/30.77/27.82 min | PDF, Table 3 | CONFIRMED | 34.008, 22.864, 22.627. |
| 120 | §8 | CompAct-Bench (2611.25673): method and domains; no code found | arXiv abstract | CONFIRMED | The method matches. "No code" was checked on the abstract page only. |
| 121 | §9 | RigorBench: v1 has 30 tasks and 5 pillars, v2 has 100 tasks and 7 pillars | arXiv abstract; v2 HTML | PARTLY | The v2 full text says 100 and 7. The arXiv abstract shown for v2 still says 30 tasks and five pillars. v1's text was not opened. |
| 122 | §9 | The paper names no licence; the repo has no LICENSE | repo tree; raw URLs | CONFIRMED | The only LICENSE files are inside vendored `venv/` folders. |
| 123 | §9 | The RigorScore formula; the weights are preliminary, from a survey of 10 engineers | v2 HTML | CONFIRMED | "a pilot survey of ten staff-level software engineers". |
| 124 | §9 | The pillars; Kendall τ; ATI "runs build and tests after each file change" | v2 HTML | PARTLY | ATI scores the share of "intermediate states" that build and keep tests passing "between agent steps". "After each file change" is not the paper's wording. |
| 125 | §9 | LLM-judge quote; 5 × 20 tasks; Docker, 60 min and 200K context; about 410 runs; 42,500 and 37,400 tokens; the conflict of interest | v2 HTML | CONFIRMED | |
| 126 | §9 | `run_eval.py` scores precomputed YAML and launches no agents; README shows `agent-rigor wrap claude-code`; Claude Code was not tested | repo; v2 HTML | CONFIRMED | All harnesses ran on one Gemini model. |

Counts (126 rows; rows 33 and 78, guesses that turned out true, count as CONFIRMED): **CONFIRMED 102, PARTLY 16, NOT SUPPORTED 1, WRONG 7, COULD NOT OPEN 0.** The one cited source that would not open, the mintlify page, is counted under row 32 as WRONG, because Harbor's own documentation contradicts it.

## Licence and runner facts, per benchmark

| Benchmark | LICENSE file as read | Runner | Takes an outside agent? How |
|---|---|---|---|
| **ChainSWE** | Data (HF `C-lister/ChainSWE`): MIT, in the card's metadata. Harness `C-lister/SWE-Edit`: MIT, "Copyright (c) Microsoft Corporation" (a fork). Paper: CC BY 4.0. No `C-lister/ChainSWE` code repo exists. | `evaluation/chainswe/main.py` pulls each sequence's `docker_image`, starts it as **root**, installs `uv`, and runs the SWE-Edit agent inside it through `docker exec`. Modes: sequential, sequential-memory, interleaved. `evaluate.py` replays `model_patch` per bug in fresh containers (`--mode sequential|interleaved`, `--test-timeout 900`). There is no README in `evaluation/chainswe/`, and the docstring refers to a parent repo and an OpenHands runner that are not public. | **Not natively.** But scoring is agent-agnostic: the scorer reads predictions JSONL with a `model_patch` per bug. An outside agent needs a small wrapper that replaces `run_sweedit_in_container` and writes the same output shape. |
| **SWE-EVO** | Repo: MIT (the SWE-bench copyright line). Data (HF `Fsoft-AIC/SWE-EVO`): metadata Apache-2.0, text MIT, which conflict. | Generation: OpenHands `run_infer.sh` or `sweagent run-batch`. Scoring: `SWE-bench/evaluate_instance.py --scaffold OpenHands|SWE-agent`, which pulls and retags each instance's image. | **Not natively.** The scorer takes only a patch: SWE-agent's `preds.json` (`{instance_id: {model_patch}}`) or OpenHands' `output.jsonl`. An outside agent can be scored by writing `preds.json`. Its single task per release jump stays as it is. |
| **Multi-step SWE** | MIT (© 2026 Klavis AI). Harbor: Apache-2.0. | Harbor: `harbor run --path tasks/<task> --agent claude-code …`. | **Yes, natively.** Harbor's `claude-code` is an "installed agent", installed and run inside the task container. Harbor also offers custom installed agents (`BaseInstalledAgent`), and `--skill <dir>` uploads skill folders into Claude Code's skills directory (`$CLAUDE_CONFIG_DIR/skills`). That is a documented way to put ATRIO's skills into the container. |
| **ICAE-Bench** | No LICENSE file (the README badge only). Zenodo data: all four records open access, CC BY 4.0. | `./run.sh` or `python -m harness.orchestrator run`. It also needs a User Agent server (the Oracle) and a Critic model. | **Yes, Claude Code is the default.** It runs on the host through `claude_agent_sdk.query`, with `permission_mode="bypassPermissions"`, `allowed_tools=[Bash, Read, Write, Edit, Glob, Grep]`, `setting_sources=["user","project"]`, `max_turns=200` and a 7200 s timeout. It reaches the container with `docker exec`. **Untested:** whether ATRIO's Agent and Skill tools work under that `allowed_tools` list. It is a permission list, so with `bypassPermissions` they are probably usable (GUESS). |
| **SWE-Chain** (not in the accepted design) | Code: Apache-2.0. Data: Apache-2.0. | `bash run.sh <data> claudecode anthropic <model> [effort]`, then `bash eval.sh`. | **Yes, natively.** Claude Code is installed in the container and run as user `agent` with `-p … --output-format stream-json --permission-mode bypassPermissions` and a settings deny list. It signs in with `CLAUDE_CODE_OAUTH_TOKEN`. |
| **CompactionBench** (method) | No code; no licence. The harness it used, OpenClaude, is derived from Claude Code's proprietary source without authorisation (its own LICENSE). | OpenClaude, a custom multi-turn adapter, and Pier. | Not applicable. Rebuild the method only, and do not reuse OpenClaude. |
| **RigorBench** (method) | No LICENSE (default copyright). | `run_eval.py` scores precomputed YAML. `scripts/orchestrate_real_evals.py` drives a Gemini CLI agent, and represents three of the four "harnesses" as one-line prompt suffixes. `scripts/generate_mock_results.py` writes random trajectories. | Not applicable. Borrow the metric definitions only. The repo does not show that its published numbers came from real runs rather than the mock generator; treat its results with care. |

## Phase B's gaps, per benchmark

What the study must give (where, licence, runner, outside agent, task images and size, and what one task's run needs: CPU, memory, disk, network, time), against what the survey has.

**ChainSWE**
- Has (sourced): where; data and paper licence; the paper's scaffold; the paper's hardware (32 cores and 64 GB for 4 parallel runs); 100 turns and 30 minutes per bug.
- Missing:
  - The harness repo's licence and runner. Found here: MIT, the runner and scorer described above.
  - How an outside agent plugs in. Found here: replace the agent call and keep the scorer.
  - Image sizes. Found here: 213 images, 0.45–8.6 GB compressed, about 335 GB in total for the `unique` split, all linux/amd64.
  - Which split is canonical (still open).
  - Network during the run. Found here: the runner's container needs network to install `uv`, and no limit is set.
  - Disk per run, and tokens per chain (still open).
  - Per-run memory. GUESS: about 16 GB, from 64 GB shared by 4 parallel runs.

**SWE-EVO**
- Has: where (repo only); the repo licence (partly); the runners; "block internet"; the iteration limits; SWE-bench's machine figures.
- Missing:
  - The HF dataset and its conflicting licence (found here).
  - The image names and sizes. Found here: 42 Docker Hub images of 1.05–3.0 GB compressed (about 71 GB), plus 6 on ghcr.io.
  - How an outside agent is scored. Found here: through `preds.json`.
  - CPU and memory per run, time per task, and tokens (still open).

**Multi-step SWE**
- Has: where, licence, runner, native Claude Code, and one task's `task.toml`.
- Missing:
  - The range over all tasks. Found here across the 69 `task.toml` files: 4–8 CPUs, 6–32 GB memory, 10–60 GB storage; agent network 20 `no-network`, 36 `allowlist` (model host only), 13 public; 5–15 steps.
  - Built image sizes (none stated; measure after a build).
  - Tokens per task (not reported).
  - How ATRIO goes into the image. Found here: Harbor's `--skill` or a custom installed agent.
  - That Harbor's defaults are not as stated.

**ICAE-Bench**
- Has: where; the code's missing licence; the Kotlin licence and size; the runner; the default Claude Code agent.
- Missing:
  - Host or container (found here: host plus `docker exec`).
  - The terms of the other Zenodo records (found here: all CC BY 4.0).
  - Image sizes. Found here, compressed amd64 on Docker Hub: gcc:12 0.49 GB, dart:3.5 0.30, golang:1.22 0.30, eclipse-temurin:17 0.21, node:20 0.40, php:8.2 0.19, python:3.11 0.42, ruby:3.2 0.41, rust:1.81 0.53. The .NET SDK image was not measured. Kotlin tar 0.56 GB, repos 1.44 GB, tests 4 MB, PRD bundle 17 MB.
  - The per-task timeout and turns (found here: 7200 s and 200 turns).
  - CPU and memory (none set).
  - Network: on during development (with a DNS blocklist), not guaranteed at evaluation.
  - Tokens per repository: Figure 11's values were not read.
  - The cost of the User Agent and Critic model calls.

**CompactionBench (method only)**
- Has: the method, the thresholds, the scoring, the trials and the cost table.
- Missing: nothing more is needed for a method, except an explicit note that OpenClaude must not be used (its licence).

**RigorBench (method only)**
- Has: the metric definitions and weights, the setup, and the licence status.
- Missing: the contents of `scripts/`. Found here: the competing harnesses were prompt suffixes, and a mock-results generator is in the repo. This weakens RigorBench as evidence for its own numbers, but not as a source of metric definitions.

## Design differences and suggested changes

The accepted design (2026-12-17) against the survey's draft. "Held up" means whether the survey's evidence survived this check.

| # | Where | The survey says | The accepted design | Evidence and whether it held up |
|---|---|---|---|---|
| D1 | Draft design, "Paired runs" | Two arms: plain Claude Code against Claude Code + ATRIO | Three arms: plain; a standardized single agent (plain Claude Code with one CLAUDE.md carrying the standard's working rules); ATRIO | None given. The third arm is missing throughout, including §10's pilot ("both arms"). |
| D2 | Draft design, "Draft addition" | ATRIO arms at Autonomous and Delegate levels | Not in the design | None given. The survey itself says neither level is built. |
| D3 | §1 item 5 and §1 item 5's GUESS | The Autonomous level, or ATRIO preconfigured in the image, is needed before any paired run | A scripted CEO following ICAE-Bench's method answers ATRIO's questions | The evidence that runs are headless held up (SWE-Chain's quote; Harbor; ICAE's bypass mode). The conclusion does not follow: the accepted scripted CEO covers it. |
| D4 | Draft design, "Stop rules"; §1 item 3; §4 and §8 "Fit"; §10 item 4 | The same token cap on both arms, at least 10M; per-benchmark caps (at least ~400M per SWE-Chain chain, ~40M for a CompactionBench rebuild) | No tight token cap inside a run, the same rule for every arm; a safety stop set far above normal use, after a smoke run | The token figures behind the guesses held up (Table 5: 350.7M; Table 3: 34.0M). Their use as caps conflicts with the design. They are useful only to size the safety stop and the token grant. |
| D5 | Draft design, "Cost" | Tokens per solved task, and wall-clock time | Tokens reported; the main reading is equal-cost (single arms retry fresh up to the ATRIO arm's mean tokens) | Missing: the equal-cost reading and its fresh retries. |
| D6 | Draft design, "Paired runs" | "the same model tier" | One model tier for every seat and arm | Consistent, but it should say every seat (all of ATRIO's roles and sub-agents). |
| D7 | Draft design, "Platform"; §10 step 0 | Prove ATRIO runs in each benchmark's container | Linux runs in containers on a Windows 11 host, reported as Linux runs; ATRIO frozen at the first release tag that runs on Linux and holds v2.7 | Not a conflict, but the reporting rule and the freeze are missing. ICAE-Bench changes "in each container": its agent runs on the host, so ATRIO would be installed in the Linux distribution, not in the task image (found in this review). |
| D8 | §1 table, "Suggested role"; §10 | Multi-step SWE is "Main"; ChainSWE is "Cheap pilot and smoke test" | ChainSWE is the main benchmark; Multi-step SWE is added | The evidence held up: Multi-step SWE runs Claude Code natively, has the longest chains, and keeps a handoff note; ChainSWE's chains are 3–5 bugs and it has no Claude Code adapter. But the survey misses that ChainSWE's scorer takes any agent's patches, so the adapter is small. **Worth sending to the CTO** as a question of order, not as a change made in the survey. |
| D9 | §1 table and §4 | SWE-Chain is "Main, once the code is found" | SWE-Chain is not in the design | The survey's blocker is false: the code is public, Apache-2.0, and runs Claude Code natively. Its cost held up: a mean of 61–351M tokens and 2–5 h per chain, with no repeats in the paper. **Worth sending to the CTO**: a candidate to add, or to rule out on cost. Not the survey's call. |
| D10 | §1 table, §6 "Fit" | SWE-EVO is a "Weak fit; it is the base CompactionBench builds on" | ChainSWE "with SWE-EVO if its runner takes another agent" | The single-jump fact held up. On the design's own test, the answer is: the generators do not take another agent, but the scorer takes any patch. **Worth sending to the CTO** so the condition is decided on that fact. |
| D11 | §1 table and §7 "Fit" | ICAE-Bench is "Optional"; its simulated user "could act as the stand-in person … It only knows requirement facts, not design preferences" | ICAE-Bench is added; the scripted CEO follows its method (answers only from records written before the run, with one fixed fallback) | The method held up exactly: "the router may return only responses associated with matched records or the fallback", with "a fixed fallback response" stored per task (paper §III-E). The survey calls the benchmark optional, which the design does not. |
| D12 | §1 table, CompactionBench and RigorBench | Method only | Method only | Agrees. Add the OpenClaude licence warning and RigorBench's mock-results caution. |
| D13 | Draft design, "Baseline" | Our own plain Claude Code baseline; published scores only as a sanity check | (not contradicted) | No difference. |

## What this review could not check

- PDFs of the arXiv papers. The HTML of the same versions was used. CompactionBench's PDF was read.
- multistepswe.com's leaderboard rows: the table did not load.
- SWE-Chain's project page: a JavaScript application.
- The cited Harbor page on mintlify.com: HTTP 410 Gone.
- The alphaxiv pages, which were not opened; arXiv was used instead.
- RigorBench v1's full text.
- The SWE-EVO ghcr.io image sizes, and the .NET SDK image size.
- Built sizes of the Multi-step SWE and SWE-Chain images. These are built locally, so they can only be measured by building.
- Uncompressed (on-disk) sizes of any image.
- ICAE-Bench's Figure 11 values; whether its tool allow-list blocks the Agent and Skill tools.
- Whether ChainSWE's scorer runs offline; per-run memory and disk for ChainSWE and SWE-EVO.
- CompAct-Bench beyond its abstract page.
- Nothing was run. Every runner fact comes from reading code and documentation, not from execution.

## Correction (the bench TL, 2026-12-17)

**Row 124 was wrong.** This review marked the survey's RigorBench claim, that build and tests run "after each file
change", as PARTLY: it read only ATI's definition in section IV-A and said the wording was not the paper's. A later
review (`board/reviews/b2-reports.md`, "Rows 118 and 124 of review B0") found that the paper's scoring pipeline,
section IV-C of v2, says the build and test commands run "after each file modification". That part of row 124 should
read CONFIRMED. The survey was corrected on the strength of this row; that correction is withdrawn on branch
`issue/fix-row-124`. Row 118 stands: the "not affiliated" wording is in OpenClaude's README, not its LICENSE, as the
later review also found.
