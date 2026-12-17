# Review B1: the survey's corrections, and the ChainSWE and SWE-EVO studies

- **Branch:** `issue/b1-survey-chainswe-sweevo`, head read `5e7586b` (two commits: `1425dad` the corrections, `5e7586b` the studies), against `main` at `bd97e7e` (merge base `fce48c1`).
- **Files:** `research/benchmarks.md`, `research/chainswe.md`, `research/swe-evo.md`.
- **Date:** 2026-12-17.
- **Reviewer:** a fresh AI reviewer agent. It had no part in the lane and changed nothing on the branch.
- **Method:** the diff and both commit messages read in full; review B0 and the proposals file read on `main`; the consult read on GitHub at `f56ef36` and `bb4a124`; the two harness repositories cloned without blobs and read at the commits the reports name; the dataset rows fetched from the Hugging Face datasets-server API; every image size re-measured from the registries' APIs. No benchmark code was run and no image was pulled.

## Verdict: FAIL

The work is good and nearly all of it holds. Every WRONG, NOT SUPPORTED and PARTLY row of review B0 is handled, and handled correctly. Every number I re-measured matches, to the decimal. The summary of the accepted design is faithful to the consult. One finding blocks: the branch was cut before the CTO's answers to the four proposals landed on `main` (`bd97e7e`). So the survey and the SWE-EVO report still say those questions are open, while `main`'s own proposals file records the answers. Merged as it is, the public tree would contradict itself. The fix is small: rebase, then state the answers.

## Findings

| # | File and line | Class | Finding |
|---|---|---|---|
| 1 | `research/benchmarks.md` lines 68, 70, 75, 240, 303, 346; `research/swe-evo.md` lines 3, 82 | **BLOCKING** | These lines say the questions to the CTO are open: "(a question to the CTO, P2)", "(… P3)", "until the CTO answers, the design stands as accepted", "went to the CTO as a question", and in the SWE-EVO report "the CTO's call". On `main`, `board/proposals/b0-design-proposals.md` already records the CTO's answers (`atrio-20261217-9/cto/4`). P1: ChainSWE stays main. P2: SWE-Chain is not added and goes on the later list. P3: SWE-EVO's condition is met through a scorer adapter, and it stays secondary. P4: phase D plans both launch shapes. The brief asked for the role column to give each benchmark's role, with the suggestions marked as sent to the CTO. After the answers, SWE-EVO's role is decided ("secondary, through a scorer adapter") and SWE-Chain's is "not added". **Fix:** rebase on `main`, then state each answer with its source: the survey's summary table, the paragraph under it, and the three "Fit" sections; the SWE-EVO report's header and last open question. `chainswe.md` lines 46 and 83 could also note P4's answer (both shapes planned). Their "which shape per benchmark is open" stays true. |
| 2 | `research/benchmarks.md` line 89 | MINOR | The source cited for `environment.os = "windows"` is `docs-mintlify/tasks/windows-tasks.mdx` at `576dc04`, but that page is a placeholder ("Documentation is coming soon") and does not contain the setting. The fact is in `docs-mintlify/tasks/configuration.mdx` at `576dc04`, lines 177–178 (`environment.os`, `"linux" \| "windows"`). Cite that page. |
| 3 | `research/swe-evo.md` line 8 | MINOR | "read at `9b83d5a` (the only commit; …)" is not true. `9b83d5a` is the head of `main`, and its message is "first commit". It has 632 ancestors (633 commits reachable from it, back to 2023), and the repository has other branches (`dev`, `dev2`, `dev3`, `swe-evo`, `gh-pages`). A shallow clone would show one commit. Say "the head of `main`" instead. |
| 4 | `research/chainswe.md` line 44 | MINOR | "the runner's model credentials, which map a local `.env` to an Azure-hosted endpoint scheme" overstates. `utils.py` at `cdf4907` (lines 48–90, 486–550) maps the `.env` to four API types: `OPENAI`, `AZURE_OPENAI`, `ANTHROPIC` and `CLOUDGPT`. Only `CLOUDGPT` is an Azure-hosted endpoint, and it alone needs the non-public helper `cloudgpt_aoai.py`. Say that. |
| 5 | `research/chainswe.md` line 71 | MINOR | "The scorer has no install or download step" is not quite right: `evaluate.py`'s `pull_and_start_container` (lines 95–100 at `cdf4907`) pulls the image when it is absent, so scoring needs the registry. `swe-evo.md` line 70 says this correctly for its own scorer. Say "no install step inside the container". |
| 6 | `research/swe-evo.md` line 68 | MINOR | "no `mem_limit`, `nano_cpus` or network setting in `SWE-bench/swebench/harness/`" is literally untrue: `constants/python.py` line 678 sets `nano_cpus` for a pylint spec. The substance holds, because nothing passes it to the container: `docker_build.py` lines 479–487 create the container with no limit. Say "none is applied to the containers (`docker_build.py`, `containers.create`)". |

## Review B0's rows, against the corrected survey

All 24 rows are handled, and each was checked against the survey's text at `5e7586b`.

- **WRONG (7):**
  - row 14, line 12 and line 192;
  - row 18, lines 14 and 119; I confirmed the arXiv submission history: "[v1] Wed, 4 Nov 2026 21:49:40 UTC";
  - row 32, lines 15 and 151; I confirmed the quote in `configuration.mdx` at `576dc04`, lines 182, 186 and 190;
  - row 49, lines 13 and 196; I confirmed the LICENSE at `1cd84f0` is Apache 2.0;
  - row 91, lines 16 and 315;
  - row 94, lines 17 and 319;
  - row 109, lines 18 and 372; I confirmed `agent_runner.py` at `b33fe65`: `bypassPermissions`, the six `allowed_tools`, `max_turns` 200, 7200 s, and the 900 s watchdog.
- **NOT SUPPORTED (1):** row 102, lines 21 and 342.
- **PARTLY (16):** rows 1, 7, 15, 20, 28, 47, 56, 58, 77, 79, 93, 98, 112, 118, 121 and 124. All are listed on lines 12 and 24–38 and adjusted in the body. For row 56, I confirmed `agent/claudecode.py` at `1cd84f0`: user `agent`, `-p`, `stream-json`, `bypassPermissions` and `CLAUDE_CODE_OAUTH_TOKEN`. Row 7's source link is finding 2.
- **The draft design section:** replaced by a pointer and summary (lines 51–59). The old pilot section is now a pointer (line 501). The "Suggested role" column is now "Role in the accepted design" (line 65), apart from finding 1.
- **The two cautions:** OpenClaude's licence (line 430) and RigorBench's mock-results script (line 485). I confirmed `scripts/generate_mock_results.py` and `orchestrate_real_evals.py` at `72f38e6`.
- **The corrections commit:** `1425dad` touches only the survey. Its message says what was wrong, item by item.
- **The survey's correct facts:** kept. The removed lines are only the draft design, the wrong or now-answered statements, and guesses replaced by facts.

## The design summary, against the consult

Read on GitHub at `f56ef36` (the answer) and `bb4a124` (its forward lines). The commit `bb4a124` exists in the public ATRIO repository. Its message records "the CEO's acceptance, his 'no limit' ruling and the three probes", and its forward lines say what the survey says they say.

- **Arms** (line 54): three arms, with one model tier for every seat and arm. Matches part 1 and decisions 1 and 2.
- **Stop and cost** (line 55): matches the forward line of 08:36 and 08:37. It says there is no tight token cap inside a run, and the same rule for every arm. The equal-cost reading becomes the main one, with fresh retries up to the ATRIO arm's mean tokens. A safety stop is set far above measured normal use, after the smoke run.
- **Benchmarks** (line 56): matches decision 3 word for word in substance. The scripted CEO follows ICAE-Bench's method (decision 7).
- **Platform** (line 57): matches decisions 4 and 6, and part 7.
- **Other citations of the consult:**
  - parts 3 and 5 (line 93);
  - the quote "the closest to 'persistent roles carry context across steps'", part 2 (line 302);
  - "records written before the run, with one fixed fallback", part 5 (line 402);
  - the phases, part 6 (line 501);
  - peak context of 42k–64k per chain, Table 8 (`chainswe.md` line 73). The paper's Table 8 gives 41.8k–63.6k, as an average of each chain's maximum;
  - 20.9 files, 610 lines and 874 tests (`swe-evo.md` line 64). The v1 paper's Table 1 gives 20.9, 610.5 and 874.0.

  All are correct.

## Facts checked (36), with results

| # | File, line | Fact | Source opened | Result |
|---|---|---|---|---|
| 1 | chainswe 9 | Card revision `dcaa484`; four splits | HF Hub API; datasets-server `/splits` | CONFIRMED |
| 2 | chainswe 23 | Data licence `license: mit`, no copyright line | Card README at `dcaa484` | CONFIRMED |
| 3 | chainswe 24 | Harness LICENSE MIT, "Copyright (c) Microsoft Corporation" | `LICENSE` at `cdf4907` | CONFIRMED |
| 4 | chainswe 26 | Distinct images per `source`: 112/43/34/27/23/10/1, one image under two values | Dataset rows, all splits | CONFIRMED (sum 250 against 249 distinct) |
| 5 | chainswe 31 | Agent container runs as root, with no CPU, memory or network limit | `utils.py` `create_kwargs` at `cdf4907` | CONFIRMED |
| 6 | chainswe 32 | `uv` installed with `curl -LsSf https://astral.sh/uv/install.sh \| sh` | `utils.py` line 443 | CONFIRMED |
| 7 | chainswe 33 | `uv run --python 3.12 --with <wheel> /agent/run_agent.py` through exec | `main.py` line 127 | CONFIRMED |
| 8 | chainswe 36 | `--mode` required (three choices), `--timeout 1800`, `--max_workers 8`, `--dataset continuous-swe/data/data.jsonl` | `main.py` lines 412–471 | CONFIRMED |
| 9 | chainswe 36 | `max_iterations=100` | `src/sweedit/core/agenthub/swebench_agent.py` | CONFIRMED |
| 10 | chainswe 38 | Scorer: mode default `interleaved`, `--test-timeout 900`, `--workers 8`; 6 GB memory, 2 CPUs, 1 GB shm, 1,024 processes | `evaluate.py` lines 95–111, 735–738 | CONFIRMED |
| 11 | chainswe 40 | Row fields the runner reads | Dataset rows | CONFIRMED (all present) |
| 12 | chainswe 17 | Docstrings name a parent "SWE-Chain" repository holding `continuous-swe/`, a credentials helper and an OpenHands runner | `main.py` lines 1–14; `utils.py` lines 493–500 | CONFIRMED |
| 13 | chainswe 44 | Credentials map `.env` to "an Azure-hosted endpoint scheme" | `utils.py` | PARTLY (finding 4) |
| 14 | chainswe 56 | `unique`: 213 sequences, 956 fixes, 213 images, 0.45 / 1.04 / 8.63 GB, 334.9 GB | Rows; Docker Hub tag API, linux/amd64 `size`, all 213 | CONFIRMED (exact) |
| 15 | chainswe 57 | Length splits: 376 sequences, 1,504 fixes, 249 images, 0.45 / 1.04 / 8.63 GB, 397.8 GB | Same, all 249 | CONFIRMED (exact) |
| 16 | chainswe 59 | 36 images, 62.9 GB, used only by sequences outside `unique` | Same | CONFIRMED (exact); none the other way |
| 17 | chainswe 59 | Card quote "a non-overlapping sequence union … not additional data" | Card README | CONFIRMED |
| 18 | chainswe 60 | Namespaces: 112/43/34/27/23/10 | Rows | CONFIRMED |
| 19 | chainswe 61, swe-evo 58 | Sizes are compressed and the reports say so | Both reports; Docker Hub `size` equals `full_size` for these images | CONFIRMED |
| 20 | chainswe 69, 72 | Paper's machine and limits: "32 cores and 64 GB of RAM", 4 in parallel; 100 turns and 30 minutes per instance; 1.5–2.5 h arithmetic | arXiv HTML 2607.02606 §4.4 | CONFIRMED |
| 21 | chainswe 71 | "The scorer has no install or download step" | `evaluate.py` | PARTLY (finding 5) |
| 22 | swe-evo 8 | `9b83d5a` is "the only commit" | Clone of SWE-EVO/SWE-EVO | WRONG (finding 3) |
| 23 | swe-evo 9, 16 | Revision `77310c7`, last modified 2025-12-24; one split `test`, 48 rows | HF Hub API; datasets-server | CONFIRMED |
| 24 | swe-evo 15 | Vendors `OpenHands/`, `SWE-agent/`, `SWE-bench/` | Tree at `9b83d5a` | CONFIRMED |
| 25 | swe-evo 22–25 | LICENSE files: root and `SWE-bench/` MIT (2023 SWE-bench line); `SWE-agent/` MIT (2024 line); `OpenHands/` MIT outside `enterprise/`, with that folder present | The four files at `9b83d5a` | CONFIRMED |
| 26 | swe-evo 26 | Card metadata `apache-2.0`; text and badge MIT | Card README at `77310c7` | CONFIRMED |
| 27 | swe-evo 34 | README's OpenHands `run_infer.sh` path; no `OpenHands/evaluation/` at `9b83d5a` | README lines 113–135; tree | CONFIRMED |
| 28 | swe-evo 35–38 | Scorer: `--max_workers` default 4; reads `output.jsonl` or `preds.json`; `output_final/`; pull and retag; `build_env_images`; timeout 1800 | `evaluate_instance.py` lines 18–20, 52–74, 79–92, 170–189 | CONFIRMED |
| 29 | swe-evo 37 | `output_final/` not in the repo; `SRC_DIR = "output_final"` | Tree; `make_hf_dataset.py` line 13 | CONFIRMED |
| 30 | swe-evo 44 | Row fields the scorer reads | Dataset rows | CONFIRMED |
| 31 | swe-evo 54 | Docker Hub: 42 images, 1.05 / 1.37 / 3.01 GB, 70.9 GB | Docker Hub tag API, all 42 | CONFIRMED (exact) |
| 32 | swe-evo 55 | ghcr.io: 6 images (4 requests, 2 scikit-learn), 0.81 / 0.82 / 1.41 GB, 6.1 GB, sum of manifest layer sizes; linux/amd64 from config; first layer shared | ghcr.io token, manifest and config API, all 6 | CONFIRMED (6.06 GB; one shared first layer) |
| 33 | swe-evo 56 | All 48: 0.81 / 1.36 / 3.01 GB, 76.9 GB | Computed from 31 and 32 | CONFIRMED |
| 34 | swe-evo 60 | By repository: dvc 26, dask 8, requests 4, modin 3, pydantic 3, conan 2, scikit-learn 2 | Dataset rows | CONFIRMED |
| 35 | swe-evo 71 | SWE-agent: 30 s per command, 1800 s total ("will stop the agent for the next step"); not overridden in `config/default.yaml` | `SWE-agent/sweagent/tools/tools.py` lines 139–150; `default.yaml`; README's run line passes that config | CONFIRMED |
| 36 | swe-evo 68 | No CPU, memory or network limit in the harness | `SWE-bench/swebench/harness/` | PARTLY (finding 6) |

In the survey, I also confirmed the lines cited above under "Review B0's rows":
- line 119: the arXiv v1 time;
- line 151: the Harbor null defaults;
- line 196: SWE-Chain's Apache-2.0 LICENSE;
- line 208: SWE-Chain's Claude Code flags;
- line 372: ICAE-Bench's runner;
- line 484: RigorBench's scripts;
- line 332: the six ghcr.io image sizes (item 32).

## Guesses, "not found", privacy and commits

- **Guesses** are marked: the stand-in data file (chainswe 40), root and Claude Code (chainswe 46, "not checked here"), the pull size (chainswe 61, swe-evo 58), `output_final/` (swe-evo 44), and 16 GB per run (the review's).
- **"Not found"** statements say where the lane looked.
- **Open questions** each say what would answer them.
- **Privacy:** none found. The added lines hold no personal data, machine paths or secrets, and neither do the commit messages. Both commits are by the repository owner's public GitHub identity with its noreply address. Both messages are written for an outside reader.

## What I could not check

- Uncompressed (on-disk) image sizes, and how much the shared layers save on a pull. The reports leave both open, as they should.
- Whether Claude Code refuses `--dangerously-skip-permissions` as root. The report marks it as a guess, not checked.
- Whether a JSONL export or an `output_final/` folder built from the dataset rows really works with either harness. Nothing was run.
- The ChainSWE task images' upstream terms. The reports list them as not read.
- The Multi-step SWE `task.toml` ranges, the ICAE-Bench Zenodo records and the other rows the survey takes from review B0 were not checked again here, beyond the spot-checks named above.
- arXiv PDFs. The HTML of the same versions was used.
