# Review B2: the phase B reports (Multi-step SWE, ICAE-Bench, CompactionBench, RigorBench)

- **Reviewed:** branch `issue/b2-reports` at head `ccf5eb7` (`ccf5eb793f695fcfe9f256d37324867aa55d470e`), against `main`.
  One commit, four new files: `research/multi-step-swe.md`, `research/icae-bench.md`,
  `research/compactionbench-method.md`, `research/rigorbench-method.md`.
- **Date:** 2026-12-17.
- **Reviewer:** a fresh AI reviewer agent. It had no part in writing the reports and changed nothing on the branch.
- **Method:** every source was opened again, not taken from the reports or from B0.
  - Repositories fetched at the commits the reports name: Multi-step-SWE `346719b`, harbor `576dc04`, ICAE-EVAL
    `b33fe65`, RigorBench `72f38e6`, OpenClaude `2fb88b8`. Files were read from the commit objects.
  - The 69 `task.toml` files were parsed with Python's `tomllib`; the 69 `environment/Dockerfile` files were read
    for their `FROM` lines.
  - Papers: arXiv HTML of 2611.07166, 2607.21217 (v1) and 2606.22678v2, and their abstract pages. Quotes were
    matched by string comparison after normalising whitespace and curly quotes.
  - CompactionBench: the preprint PDF, hashed and converted with `pdftotext`.
  - Figure 11 of ICAE-Bench: its SVG, whose point coordinates and axis ticks were read from the file.
  - The Zenodo records API (four records); the Microsoft Container Registry manifest of `dotnet/sdk:8.0`; the Agent
    SDK documentation pages the report cites; packages.debian.org for `python3` in bookworm and trixie.
  - No benchmark code was run, and no image was pulled or built.

## Verdict: PASS-WITH-MINORS

The four reports do what the brief asked, and they hold up well under a source check. Every quote checked matches its
source, including all of the Oracle method's quotes, word for word. The 69 `task.toml` counts, the time budgets, the
0.34 GB .NET SDK image, the Zenodo licences and sizes, the CompactionBench Table 3 ranges and the RigorBench metric
definitions are all right. Figure 11's values are marked as read by eye, and the coordinates in the SVG confirm every
one of them within the stated tolerance. Guesses are marked, with reasons. "Not found" says where it was looked for.
The accepted design's facts are not changed.

Three counts are wrong or incomplete, and one guess leaves out evidence against it. None changes a conclusion, but
outsiders will judge the benchmark by these files, so the minors below should be fixed before merge.

## Findings

| # | File and line | Class | Finding |
|---|---|---|---|
| M1 | `research/rigorbench-method.md` 108–110 | MINOR | "In 7 of the 396 result files, the recorded actions name a path in another harness's folder" undercounts. The 7 are only the `agentrigor`/`baseline` pair (2 + 5, which is right). Counted over all four prefixes, with each harness's own folders taken as `repo_agentrigor` and `repo_rigor`, `repo_agentskills`, `repo_baseline`, and `repo_superpowersharness` and `repo_superpowers`, **31 of the 396** files name another harness's folder: `agentrigor` 2, `agentskills` 9, `baseline` 6, `superpowersharness` 14. Example: `superpowersharness_task_001_date_parser.yaml` records a file under `repo_baseline/`. The lesson stands and is stronger. Fix the count, or say that only the `agentrigor`/`baseline` pair was counted. |
| M2 | `research/multi-step-swe.md` 39 | MINOR | "395 files are named `LICENSE*` or `COPYING*`": 395 counts folders as well as files. At `346719b`, `tasks/` holds **322 files** whose names start with LICENSE or COPYING (in any case), and **73 folders** with such names, including the `LICENSES/` folders (322 + 73 = 395). Line 38 says every task folder sampled has `LICENSES/` and `THIRD_PARTY_NOTICES.md`. The full count is 66 of 69. The three tasks without them are `h264-decoder-profile-chain`, `jvm-classfile-version-chain` and `pdf-library-version-chain`. |
| M3 | `research/multi-step-swe.md` 87–94 | MINOR | The list of base images is incomplete. Final-stage `FROM` lines: `debian:bookworm-slim` 44 (right), Debian-based `rust` 10, `node` 3, `golang` 3, Ubuntu 4, `python:3.7-slim-bullseye` 1, and also **`debian:trixie-slim`, `eclipse-temurin:21-jdk`, `gcc:16` and `python:3.11-slim-bookworm`** (1 each), which the list omits. That matters for the GUESS on line 92. Its reason says "none of the other base images is a 3.13 image", but `dwarf-debugger-version-chain` is on trixie and installs `python3`, which is 3.13.5 in Debian 13 (packages.debian.org). So at least 3 task images, not 2, get a Python 3.13 or later. The guess ("most task images need a Python 3.13 added") still holds. |
| M4 | `research/icae-bench.md` 127–128 | MINOR | The GUESS that "the paper's main runs used the base image" gives only the evidence for it. The paper also says "the coding agent works in an ultimate image that preserves the runtime environment but removes golden code…" (§I), and Table II lists "Ultimate image (E): Execution environment" as a task component. The guess may still be right, since the 37.4% figure agrees in §IV-C5 and Table XIV. Add the contrary evidence. The open question on line 261 already says the right thing. |
| M5 | `research/icae-bench.md` 254 | MINOR | "two folders above the agent's working directory": the working directory is `ROOT/results/<append_id>/<alias>` (`config.py` lines 41 and 404–408), so the harness root, where the gated bundle unpacks, is **three** levels up. The risk the paragraph describes is unchanged. |
| m6 | `research/icae-bench.md` 56–57, 218–219 | MINOR (citation) | The facts are right, but the citations are not. The README of `user_agent/` names only the Anthropic Messages API (line 8). The OpenAI-compatible backend is in `user_agent/user_agent.py` (lines 12, 25, 126–127). `fallback_triggered` and `cheating_attempt_detected` are in `user_agent/init.md` (lines 45–46), not in the README. |
| m7 | `research/rigorbench-method.md` 92–96 | MINOR (citation) | The quote "If we don't already have results for this" is at line 87 of `generate_mock_results.py`, outside the cited lines 6–53. |
| m8 | `research/compactionbench-method.md` 39 | MINOR (quote) | The quote reads "retaining multi-line descriptions"; the PDF reads "retaining multiline descriptions". |
| m9 | `research/multi-step-swe.md` 82 | MINOR (quote) | Harbor's page says it "trusts the image to provide the agent and everything it needs to run". The report puts "trust the image …" inside the quotation marks. Quote the source's form, or move the verb outside the quotation marks. |
| m10 | `research/icae-bench.md` 32–37 | MINOR (wording) | The column is headed "Title (as on Zenodo)", but two cells add glosses, "(the golden source)" and "(the authoritative tests)", that are not part of the titles. Move the glosses out of that column. |

No BLOCKING finding.

## Facts checked (62 checked: 57 confirmed; the 5 above, M1–M5, differ)

**Multi-step SWE**

| # | Claim | Source opened | Result |
|---|---|---|---|
| 1 | Commit `346719b…`; 69 task folders | repo at that commit | CONFIRMED |
| 2 | CPUs 4 / 7 / 8 in 34 / 32 / 3 tasks | 69 `task.toml`, `tomllib` | CONFIRMED |
| 3 | Memory 6 / 8 / 12 / 16 / 32 GiB in 2 / 33 / 7 / 26 / 1 | same | CONFIRMED |
| 4 | Storage 10–60 GiB, 20 GiB in 33 tasks; `gpus = 0` in 69 | same | CONFIRMED |
| 5 | Verifier: 4–8 CPUs, 4–32 GiB, 10–60 GiB; `environment_mode = "separate"` in 69 | same | CONFIRMED |
| 6 | Agent network: 20 `no-network`, 36 `allowlist`, 13 unset; `[environment]` network `public` in 69 | same | CONFIRMED |
| 7 | Steps 5–15; `multi_step_reward_strategy = "mean"` in 69; no `docker_image` | same | CONFIRMED |
| 8 | `build_timeout_sec` 900 s (2) to 14,400 s (1), 1,800 s in 33 | same | CONFIRMED |
| 9 | Agent budget per step: 7,200 / 10,800 / 14,400 s in 471 / 56 / 47 steps | same | CONFIRMED |
| 10 | Agent budget per task 10–60 h, median 16 h, total 1,298 h | same | CONFIRMED |
| 11 | Verifier budget per task 3.3–88.7 h, median 8 h | same | CONFIRMED |
| 12 | 44 Dockerfiles on `debian:bookworm-slim`; the rest | final-stage `FROM` | PARTLY (M3) |
| 13 | Two Dockerfiles name Python 3.13+ | `grep` | CONFIRMED as a grep; see M3 |
| 14 | 395 `LICENSE*`/`COPYING*` files | `git ls-tree` | WRONG (M2) |
| 15 | Sample `task.toml` comment, "Public only for image setup…" | `lua-vm-version-chain/task.toml` | CONFIRMED |
| 16 | `lua-vm-version-chain` notice: Lua (MIT), official test suites | `THIRD_PARTY_NOTICES.md` | CONFIRMED |
| 17 | README: install, run line, `--n-attempts 4`, "Harbor's mean reward is not the task solve rate", "Bundled upstream code retains its original license." | README | CONFIRMED |
| 18 | Harbor `multi-step.mdx` line 141: "Each step starts a fresh conversation by default" | harbor `576dc04` | CONFIRMED |
| 19 | Harbor `skills.mdx` lines 13 and 17; "after the environment healthcheck and before agent setup" | same | CONFIRMED |
| 20 | Harbor `configuration.mdx` lines 182–190: "leaves CPU sizing to the selected provider" | same | CONFIRMED |
| 21 | Harbor native config `--ak config=…`; `skip_install`; version reuse quote | `pre-integrated-agents.mdx` | CONFIRMED (wording, m9) |
| 22 | Harbor auto-allowlists the model endpoint | `base-url-management.mdx` | CONFIRMED |
| 23 | Harbor "Simulate a user" quote | `simulate-a-user.mdx` | CONFIRMED |
| 24 | Paper v1 submitted 4 Nov 2026; arXiv licence CC BY 4.0 | arXiv abstract and HTML | CONFIRMED |
| 25 | App. A quote, "When the agent finishes or its budget expires … reward of zero." | arXiv HTML | CONFIRMED |
| 26 | §3.1: "an agent harness provided by Harbor (…) at the highest reasoning effort…"; "Each model is run four times per task" | arXiv HTML | CONFIRMED |
| 27 | §3.3: "Only 12% of failed steps … leaving 77–93 minutes unused" | arXiv HTML | CONFIRMED |
| 28 | App. B: "each in 6.4 to 7.5 hours of agent time" | arXiv HTML | CONFIRMED |
| 29 | ATRIO README at `f56ef36` asks for Claude Code 2.1.340+, Git, Python 3.13+ | public README | CONFIRMED |
| 30 | Debian bookworm `python3` is 3.11.2 | packages.debian.org | CONFIRMED |

**ICAE-Bench**

| # | Claim | Source opened | Result |
|---|---|---|---|
| 31 | Four Zenodo records: titles, files, sizes (563,503,616; 1,436,190,159; 3,983,704; 17,048,514 bytes) | Zenodo API | CONFIRMED |
| 32 | All four `access_right: open`, `license: cc-by-4.0`; golden-source creator "Anonymous"; the gated record's description quote | Zenodo API | CONFIRMED |
| 33 | `dotnet/sdk:8.0` linux/amd64: 11 layers, 341,627,222 bytes (0.34 GB), digest `sha256:4cdea2a9…` | MCR v2 API: the index, then the amd64 manifest, layer sizes summed (compressed sizes) | CONFIRMED (the same digest is served today) |
| 34 | Ten images 3.6 GB + Zenodo 2.0 GB ≈ 5.6 GB | arithmetic | CONFIRMED (3.59 + 2.02) |
| 35 | Orchestrator defaults (`env_mode="base"`, `full`, concurrency 10, query count 16, 200 turns, 7,200 s); Oracle model default and choices at line 776 | `orchestrator.py` | CONFIRMED |
| 36 | `INACTIVITY_TIMEOUT = 900` at `agent_runner.py` line 30; `query()` options at lines 122–135 | `agent_runner.py` | CONFIRMED |
| 37 | `CLI_PATH` from `ICAE_CLAUDE_CLI` (`config.py` 108–111); ultimate images "not shipped" (96–98); `claude-agent-sdk>=0.1.0` | `config.py`, `requirements.txt` | CONFIRMED |
| 38 | Working directory `results/<append_id>/<alias>`; emptied, `start.md` written, bind-mounted at `/workspace`; `sleep infinity`; no `--cpus`/`--memory` | `config.py`, `docker_env.py` | CONFIRMED (public cases are added only with `--scaffold`, off by default) |
| 39 | "host docker access" comment (`docker_env.py` 69–70); the 2026-06-20 hang comment (`orchestrator.py` 352–358) | code | CONFIRMED |
| 40 | Prompt lines: `docker exec`, "You are root inside the container, and it has network access", "NO network guaranteed" (line 35) | `task_docker.md` | CONFIRMED |
| 41 | `zenodo.org` blackholed by `--add-host`; "defense-in-depth … NOT an airtight sandbox" | `config.py` 223–257 | CONFIRMED |
| 42 | Gated bundle unpacks `repo_alias.json`, `fuzzy_prds/`, `user_agent/prd_json/` at the harness root | `download_scaffold.sh` 129–152 | CONFIRMED (the depth is wrong, M5) |
| 43 | SDK: "`allowed_tools` does not constrain `bypassPermissions`. … approves a call to an unlisted tool unless …"; "as a non-root user"; skills "When omitted, discovered skills are enabled and the Skill tool is available"; skill locations | Agent SDK permissions and skills pages | CONFIRMED |
| 44 | Oracle quotes, §III-E (three paragraphs), word for word | arXiv HTML v1 | CONFIRMED |
| 45 | Fuzzy-prompt quotes ("a constraint_id, at least three…"; "Every constraint intentionally omitted…") | arXiv HTML, Appendix C | CONFIRMED |
| 46 | "GPT-5.5 jointly compares…" (§III-C) | arXiv HTML | CONFIRMED |
| 47 | Appendix H INIT rules (four quotes) | arXiv HTML | CONFIRMED |
| 48 | §III-F metrics quote; §IV-C5 budget quote (27.7% → 31.9%, 37.4% → 34.4%); §IV-C4 quote; §IV-C7 "37.4% to 28.4%" | arXiv HTML | CONFIRMED |
| 49 | Table V: User Agent Data tokens average 7,091, maximum 53,887 | arXiv HTML | CONFIRMED |
| 50 | Figure 11 caption and §V-C "input, output, cache-creation, and cache-read tokens" | arXiv HTML | CONFIRMED |
| 51 | Figure 11's twelve values, said to be read by eye | SVG coordinates against its axis ticks | CONFIRMED; all within ±100K and ±30 s. From the coordinates, full / Lite: GPT 1.336M, 879 s / 1.222M, 760 s; Gemini 1.412M, 1,623 s / 1.305M, 1,291 s; Opus 2.745M, 2,096 s / 2.388M, 1,637 s; Sonnet 4.105M, 1,597 s / 3.691M, 1,436 s; MiniMax 5.060M, 1,196 s / 4.121M, 1,097 s; GLM 6.782M, 2,276 s / 5.707M, 1,890 s |
| 52 | Oracle has separate history per task and at most 16 questions; `_internal_log` and `reply` | `user_agent/README.md`, `init.md`, `user_agent.py` | CONFIRMED (citations, m6) |

**CompactionBench and OpenClaude**

| # | Claim | Source opened | Result |
|---|---|---|---|
| 53 | PDF SHA-256 `58a3d5c6…029b5` | the PDF | CONFIRMED (same bytes) |
| 54 | The method quotes from §3.2, §5.1 and Appendix A (12 quotes) | PDF text | CONFIRMED, except "multi-line" (m8) |
| 55 | Table 3 ranges: input 20.9–34.0M, cached 20.4–33.5M, output 47–55K, 25.6–33.2 min, compactions 0.95–3.35 (max 9), accuracy 69.29–77.95% | PDF Table 3 | CONFIRMED |
| 56 | H 90%, L 50%, summary cap 20K | PDF §5.1 | CONFIRMED |
| 57 | OpenClaude LICENSE text quoted; README badge "license-MIT"; README line 696 "not affiliated with, endorsed by, or sponsored by Anthropic" | OpenClaude at `2fb88b8` | CONFIRMED (the LICENSE file opens with a "NOTICE" heading before the quoted text) |

**RigorBench**

| # | Claim | Source opened | Result |
|---|---|---|---|
| 58 | v1 21 June, v2 29 June 2026; the abstract still says "five pillars" and "30 tasks"; the paper's licence is "arXiv.org perpetual non-exclusive license" | arXiv abstract and v2 HTML | CONFIRMED |
| 59 | The RigorScore formula, the pillar formulas (PF, VC, RE with λ = 0.2, ATI, TAD, EE), the AQ, PAC and TCR quotes, the judge, the setup (60 min, 200K, about 410 runs), the 0.56–0.57 quote, the conflict-of-interest quote | v2 HTML | CONFIRMED |
| 60 | Mock script: probabilities 0.95/0.8 against 0.2/0.1; `random.randint(1000, 5000)` | `generate_mock_results.py` | CONFIRMED (citation, m7) |
| 61 | 396 result files (99 tasks × 4 prefixes), all with `total_tokens: 0` and `duration_seconds: 0` | `benchmark/results/` | CONFIRMED |
| 62 | Real runs: `agy --dangerously-skip-permissions --print`, `timeout=1800` (lines 97–98); prompt suffixes (27–29); `repo_<harness>` (line 90); cross-folder count | `orchestrate_real_evals.py`; result files | CONFIRMED, except the count (M1) |

## Rows 118 and 124 of review B0

- **Row 124 (RigorBench, "after each file change"): the worker is right, and B0 is wrong.** B0 read only the ATI
  definition in §IV-A ("intermediate states", "between agent steps") and said that "after each file change" is not the
  paper's wording. The scoring-pipeline paragraph of §IV-C in v2 says: "Build Health (BH) and Test Suite Stability
  (TS) are evaluated by automatically running build and test commands (e.g., pytest, npm run build) in the isolated
  Docker environment after each file modification". That passage sits between the §IV-C heading and §V. The survey's
  paraphrase is supported, and that part of row 124 should read CONFIRMED.
- **Row 118 (OpenClaude, "not affiliated"): the worker is right about where the wording is, and B0's note is still
  accurate.** The OpenClaude `LICENSE` at `2fb88b8` does not contain the word "affiliated", as B0 said. The sentence
  "OpenClaude is an independent community project and is not affiliated with, endorsed by, or sponsored by Anthropic"
  is in its `README.md` (line 696). So B0's PARTLY stands against the survey, which cited the LICENSE. B0 did not
  find the wording elsewhere, and the worker did. The report says it fairly (`compactionbench-method.md` lines 102–104)
  and does not call B0 wrong there.

## Privacy and commit

- The diff and the commit message hold no personal data, machine paths or secrets. The commit's author address is a
  GitHub no-reply address.
- The commit message says what changed and why, for an outside reader.

## What this review could not check

- ATRIO consult `atrio-20261217-2` is not in this repository. Its parts and items, cited in all four files, were not
  opened. The accepted design's facts were checked against `method/preregistration-draft.md` on `main`, and they
  agree. One small point: `rigorbench-method.md` line 76 says the consult's abstention measure "counts only planted
  decisions", but the preregistration draft's Abstention row also reports asking when nothing was planted.
- The multistepswe.com leaderboard needs JavaScript and was not read (as the report says).
- The Docker Hub sizes of the nine images were taken from B0 and not measured again.
- ICAE's `structural.py` and Harbor's code (whether the agent and verifier containers run at once) were not read,
  as the report says too.
- The CompactionBench preprint's licence on Preprints.org was not read (the report says so too).
- Whether CC BY 4.0 lets results be published with task text is a reading of the licence. Neither the report nor this
  review is legal advice.

## Minors folded (the bench TL, 2026-12-17)

All ten findings (M1 to M5, m6 to m10) were folded at `ad9e93f` by a fresh agent; the TL read the diff
`ccf5eb7..ad9e93f`, which touches only the four reports. This review's finding on row 124 of review B0 led to a
correction note in that record and to branch `issue/fix-row-124`. Merged on this verdict.
