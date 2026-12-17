# ICAE-Bench: the phase B study

Date: 2026-12-17. Lane B2 of brief `atrio-20261217-9` (phase B, the study).

**Nothing here is an ATRIO result.** No benchmark code was run for this file. Every runner fact comes from reading
code and documentation. Every number is the benchmark authors' own, or was read from a registry or records API as
stated.

## How this file was made

- It builds on the review `board/reviews/b0-duet-survey.md` (B0). Facts that B0 marked CONFIRMED were not checked
  again; they are cited as "B0 row N". Nothing that B0 marked WRONG or NOT SUPPORTED is carried over.
- Sources opened for this file, all read on 2026-12-17:
  - The repository `ALEX-nlp/ICAE-EVAL` at commit `b33fe657bc813b0744def61d1fca9f5f3f9a1e9d` (2026-08-04), the same
    commit B0 read. Links below point at that commit.
  - The paper, arXiv 2607.21217 **v1** (23 July 2026), from its HTML full text: <https://arxiv.org/html/2607.21217>.
    Figure 11 was read from its SVG (`runtime_token_scatter.svg`), rendered to an image.
  - The Zenodo records API for the four data records (`https://zenodo.org/api/records/<id>`).
  - The Microsoft Container Registry API, for the .NET SDK image's manifest.
  - Claude Code's Agent SDK documentation: [permissions](https://code.claude.com/docs/en/agent-sdk/permissions) and
    [skills](https://code.claude.com/docs/en/agent-sdk/skills), as served on 2026-12-17.
- **GUESS:** marks an inference, with its reason. "Not found" says where it was looked for.

## Where it is

- **Paper:** arXiv 2607.21217 v1, "ICAE-Bench: Evaluating Coding Agents as Interactive Project Builders"
  (<https://arxiv.org/abs/2607.21217>). Its arXiv licence is CC BY 4.0 (the arXiv HTML header).
- **Code, harness and task metadata:** <https://github.com/ALEX-nlp/ICAE-EVAL>. The paper: "Our benchmark, dataset,
  and evaluation code are available at" this repository (B0 row 104).
- **Data:** four Zenodo records, which `download_scaffold.sh` fetches:

| Record | Title (as on Zenodo) | What it holds | File | Size (bytes, Zenodo API) |
|---|---|---|---|---|
| [21058690](https://zenodo.org/records/21058690) | Kotlin 1.9.25 Docker Image | | `kotlin_1.9.25.tar` | 563,503,616 |
| [21071802](https://zenodo.org/records/21071802) | RealCode Repositories Dataset | the golden source | `realcode_repos.tar.lz4` | 1,436,190,159 |
| [21076652](https://zenodo.org/records/21076652) | RCB Test Repositories | the authoritative tests | `rcb_tests_repos.tar.gz` | 3,983,704 |
| [21639512](https://zenodo.org/records/21639512) | ICAE-Bench gated PRD & oracle data (do not expose to agents-under-test) | | `icae_prd_bundle.tar.gz` | 17,048,514 |

## Licence

- **Code: no licence file.** No `LICENSE` file is in the tree; the README shows an "Apache 2.0" badge whose link is
  empty (B0 row 106). Without a licence file, default copyright applies to the code.
- **Data:** all four Zenodo records are `"access_right": "open"` with `"license": {"id": "cc-by-4.0"}` (Zenodo
  records API, read 2026-12-17). The golden-source record lists its creator as "Anonymous".
- **Paper:** CC BY 4.0 on arXiv.

## Runner

- `./run.sh` (a one-task smoke test by default; `RUN_LIMIT=50` for the Lite set), or
  `python -m harness.orchestrator run --model-name <key> --eval-mode lite|full …` (README; B0 row 108).
- **Three model endpoints** (B0 row 111): the tested agent (`model_list.json`), a Critic model for the "agentic"
  scores (orchestrator default `Deepseek-V4-Flash`), and the User Agent, also called the Oracle
  (`user_agent/user_model.json`; default `DeepSeek-V3.2`, with `Qwen3.5-4B` and `Gemini-3.1-Flash-Lite` as the
  other choices, [`orchestrator.py` line 776](https://github.com/ALEX-nlp/ICAE-EVAL/blob/b33fe657bc813b0744def61d1fca9f5f3f9a1e9d/harness/orchestrator.py#L776)).
- **The Oracle is a local service** on three ports in one process: 50001 (init), 50002 (questions), 50003 (stats)
  (README, "Run the Oracle manually"). It calls its model through the Anthropic Messages API
  (`user_agent/README.md` line 8) or an OpenAI-compatible API (`user_agent/user_agent.py` lines 12, 25 and
  126–127), not through the Agent SDK.
- **Defaults in the orchestrator**
  ([lines 722–763](https://github.com/ALEX-nlp/ICAE-EVAL/blob/b33fe657bc813b0744def61d1fca9f5f3f9a1e9d/harness/orchestrator.py#L722-L763)):
  `env_mode = "base"`, `--eval-mode full`, `--concurrency 10`, `--query-count 16`, `--max-turns 200`,
  `--timeout 7200` (seconds). The agent runner also abandons a run after 900 s with no message
  ([`agent_runner.py` line 30](https://github.com/ALEX-nlp/ICAE-EVAL/blob/b33fe657bc813b0744def61d1fca9f5f3f9a1e9d/harness/agent_runner.py#L30)).
- **Scoring** runs host-side after generation: black-box tests replayed "in a fresh container from the same image",
  structural similarity, Critic scores, and the Oracle's interaction metrics (paper §III; README, "Evaluation").
  A finished run can be re-scored with `python -m harness.orchestrator eval --append-id <id>`.

## Does it take an outside agent, and how

**Yes. Claude Code is the default agent. It runs on the host, through the Agent SDK, and reaches the task container
with `docker exec`.** (B0 row 109 found this; the facts below are from the code at `b33fe65`.)

- **The agent process.** `run_agent` calls `claude_agent_sdk.query()` with
  `permission_mode="bypassPermissions"`, `cwd=<host code path>`, `cli_path=C.CLI_PATH`, `max_turns`,
  `allowed_tools=["Bash", "Read", "Write", "Edit", "Glob", "Grep"]` and `setting_sources=["user", "project"]`
  ([`agent_runner.py` lines 122–135](https://github.com/ALEX-nlp/ICAE-EVAL/blob/b33fe657bc813b0744def61d1fca9f5f3f9a1e9d/harness/agent_runner.py#L122-L135)).
  `CLI_PATH` is the `claude` command on the host's `PATH` unless `ICAE_CLAUDE_CLI` names another
  ([`config.py` lines 108–111](https://github.com/ALEX-nlp/ICAE-EVAL/blob/b33fe657bc813b0744def61d1fca9f5f3f9a1e9d/harness/config.py#L108-L111)).
  Neither the Claude Code version nor the SDK version is pinned: `requirements.txt` asks for
  `claude-agent-sdk>=0.1.0`.
- **The working directory** is on the host: `<harness root>/results/<append_id>/<alias>`
  ([`config.py` lines 404–408](https://github.com/ALEX-nlp/ICAE-EVAL/blob/b33fe657bc813b0744def61d1fca9f5f3f9a1e9d/harness/config.py#L404-L408)).
  Before a fresh run it is emptied and given only the task's `start.md`. It is then bind-mounted into the container
  at `/workspace`
  ([`docker_env.py` lines 139–199](https://github.com/ALEX-nlp/ICAE-EVAL/blob/b33fe657bc813b0744def61d1fca9f5f3f9a1e9d/harness/docker_env.py#L139-L199)).
- **The container** runs `sleep infinity`. The task prompt tells the agent: "Use `docker exec` to run commands", and
  "You are root inside the container, and it has network access"
  ([`task_docker.md` lines 11–31](https://github.com/ALEX-nlp/ICAE-EVAL/blob/b33fe657bc813b0744def61d1fca9f5f3f9a1e9d/harness/prompt_templates/task_docker.md#L11-L31)).
  The paper: the harness "asks the coding agent to implement the repository entirely inside that container" (§III).
- **The agent has the host's Docker.** The code's own comment: "The agent-under-test has host docker access, so
  `docker images` / `docker inspect` must never show the real repo name"
  ([`docker_env.py` lines 69–70](https://github.com/ALEX-nlp/ICAE-EVAL/blob/b33fe657bc813b0744def61d1fca9f5f3f9a1e9d/harness/docker_env.py#L69-L70)).
- **What `allowed_tools` does here.** The Agent SDK documentation: "`allowed_tools` does not constrain
  `bypassPermissions`. … In `bypassPermissions` mode, Claude Code approves a call to an unlisted tool unless it's one of the
  actions no mode auto-approves", and the
  skills page: "When omitted, discovered skills are enabled and the Skill tool is available". So, by the
  documentation, the Agent and Skill tools are not blocked by ICAE's six-tool list. This was read in the current
  documentation, not tested, and ICAE does not pin the version it ran.
- **What this means for where ATRIO would be installed (a fact about the runner, not a design decision).**
  - Claude Code runs as the host account that starts the harness, so ATRIO's user-level install
    (`~/.claude/skills/`, `~/.claude/atrio/`) belongs to that host account, not to the task image. With
    `setting_sources=["user", "project"]`, the SDK loads "skills in `~/.claude/skills/`, `<cwd>/.claude/skills/`,
    and `.claude/skills/` in any parent directory of `<cwd>` up to the repository root" (SDK skills page).
  - The language images need nothing from ATRIO. ATRIO's Python 3.13 requirement
    ([README at `f56ef36`](https://github.com/ori-atary/atrio/blob/f56ef36/README.md)) applies to the host, not to
    `python:3.11`. The survey's §1 item 6 guess about a second Python in the image does not apply to this runner.
  - Anything that ATRIO writes into its project lands in the working directory, which is the `/workspace` the
    evaluation copies. **GUESS:** ATRIO's own project files would be counted in the structural metrics (file count,
    lines of code) unless they are removed before scoring. Reason: the structural assessment compares the delivered
    tree with the golden one (README, "Evaluation"). Not checked in `structural.py`.
  - The working directory is emptied before each fresh run, so a per-project ATRIO setup (what `/atrio` creates)
    would have to happen inside each task's run, or be copied in after provisioning.
  - The SDK documentation says to use this mode "as a non-root user" "to avoid a startup failure on Linux and macOS"
    (permissions page, "Bypass permissions mode").

## Task images and their size

- **The public release ships the base language images only.** `download_scaffold.sh` pulls ten official images
  and downloads the Kotlin tar; "Eleven images cover the twelve benchmark languages" (B0 row 110).
- **The paper's per-task "ultimate" images are not shipped.** The paper builds, per task, an ultimate image that
  installs the repository's dependencies and then removes "the golden code, original tests, and hidden construction
  artifacts" (§III-B). The harness: "Per-repo 'ultimate' sandbox images (optional; not shipped with the base-only
  release). Override with ICAE_SANDBOX_IMGS_DIR if you build them yourself"
  ([`config.py` lines 96–98](https://github.com/ALEX-nlp/ICAE-EVAL/blob/b33fe657bc813b0744def61d1fca9f5f3f9a1e9d/harness/config.py#L96-L98)).
  The default is `env_mode = "base"`.
  - The paper's §IV-C7 compares the two on ICAE-Bench-Lite with GLM-5.1 think-8k: "The richer ultimate image lowers
    Overall from 37.4% to 28.4%".
  - **GUESS:** the paper's main runs used the base image. Reason: 37.4% is also the figure the paper reports for
    GLM-5.1 think-8k at the default budget of 16 (§IV-C5), and it is the base-image figure in §IV-C7. Against it:
    the paper also says "the coding agent works in an ultimate image that preserves the runtime environment but
    removes golden code…" (§I), and Table II lists "Ultimate image (E): Execution environment" as a task component.
    So the guess is open (see "Open questions").
- **Sizes**, compressed linux/amd64 layers as the registries report them (not the size on disk after a pull, which
  is larger):
  - Nine Docker Hub images, from B0's "Phase B's gaps": gcc:12 0.49 GB, dart:3.5 0.30, golang:1.22 0.30,
    eclipse-temurin:17 0.21, node:20 0.40, php:8.2 0.19, python:3.11 0.42, ruby:3.2 0.41, rust:1.81 0.53.
  - `mcr.microsoft.com/dotnet/sdk:8.0`, measured for this file: **0.34 GB** (341,627,222 bytes, the sum of the 11
    layer sizes in the linux/amd64 manifest, digest `sha256:4cdea2a9…`, read from
    `https://mcr.microsoft.com/v2/dotnet/sdk/manifests/` on 2026-12-17; the `8.0` tag moves, so a later read may
    differ).
  - The Kotlin tar: 0.56 GB, a `docker save` archive (table above).
  - Data: golden source 1.44 GB compressed (lz4), tests 4 MB, the gated bundle 17 MB (table above).
- **Sum, computed here from the figures above:** about 5.6 GB to download in all (the ten images' compressed
  sizes, 3.6 GB, plus the four Zenodo files, 2.0 GB). The script also `docker save`s each pulled image to a tar, which takes
  further disk. The on-disk total is measured only by running the download in the benchmark's machine.

## What one task's run needs

- **CPU and memory: not set.** No `--cpus` or `--memory` is passed to `docker run`
  ([`docker_env.py` lines 187–199](https://github.com/ALEX-nlp/ICAE-EVAL/blob/b33fe657bc813b0744def61d1fca9f5f3f9a1e9d/harness/docker_env.py#L187-L199);
  B0 row 112). The paper states no hardware (searched its HTML for hardware, CPU, GPU and memory terms). The
  orchestrator's comment records that leftover containers can "pile up past the concurrency cap and exhaust host
  memory (the failure mode behind the 2026-06-20 hang)"
  ([`orchestrator.py` lines 352–358](https://github.com/ALEX-nlp/ICAE-EVAL/blob/b33fe657bc813b0744def61d1fca9f5f3f9a1e9d/harness/orchestrator.py#L352-L358)).
- **Disk per task:** not stated. The working directory holds only what the agent writes.
- **Network.** During development the container has network ("it has network access"). Only `zenodo.org` is
  blocked by default, with `--add-host zenodo.org:0.0.0.0`; the code calls this "defense-in-depth at the name-resolution
  layer, NOT an airtight sandbox", and says strict isolation needs "an allowlist egress proxy (package registries
  only) or a locked-down `--network`"
  ([`config.py` lines 223–257](https://github.com/ALEX-nlp/ICAE-EVAL/blob/b33fe657bc813b0744def61d1fca9f5f3f9a1e9d/harness/config.py#L223-L257)).
  At evaluation, "NO network guaranteed" (`task_docker.md` line 35). The agent process itself, on the host, also
  needs the model endpoint and the Oracle's port.
- **Wall-clock time.** Limits: 7,200 s per task, 200 turns, and 900 s of silence (runner defaults above). Measured
  by the authors: Figure 11, read below.
- **Tokens, as the authors report them.** Figure 11's caption: "Runtime and token usage for main Claude Code runs on
  ICAE-Bench and ICAE-Bench-Lite. Token counts are mean thousands of recorded tokens per repository". The text
  (§V-C): the counts sum "input, output, cache-creation, and cache-read tokens". The values below were **read by eye
  from the plotted points**, so each is about ±100K tokens and ±30 s:

| Model (as the paper names it) | Full: tokens per task | Full: time per task | Lite: tokens per task | Lite: time per task |
|---|---|---|---|---|
| GPT-5.5 | about 1.33M | about 880 s | about 1.22M | about 760 s |
| Gemini-3.1-Pro | about 1.42M | about 1,620 s | about 1.31M | about 1,290 s |
| Claude-Opus-4.8 | about 2.75M | about 2,090 s | about 2.40M | about 1,640 s |
| Claude-Sonnet-4.6 | about 4.10M | about 1,600 s | about 3.70M | about 1,440 s |
| MiniMax-M2.5 | about 5.05M | about 1,195 s | about 4.12M | about 1,100 s |
| GLM-5.1 | about 6.78M | about 2,280 s | about 5.70M | about 1,890 s |

  So a task took about 1.2M to 6.8M tokens (cache reads included) and about 13 to 38 minutes, by model, as means.
- **The Oracle's and the Critic's model calls: not reported.** The paper gives the size of the Oracle's data, not
  its calls: User Agent Data averages 7,091 tokens per task, at most 53,887 (Table V). At most 16 questions are
  asked per task, and the Oracle keeps a separate conversation per task (`user_agent/README.md`). **GUESS:** about 0.1M to
  0.3M input tokens per task on the Oracle's model, and under 1M for the largest records. Reason: each of at most 16
  calls carries the task's records (7K tokens on average, 54K at most) plus the conversation so far. Not measured.

## The user agent (Oracle) method, quoted from the paper

The accepted design's scripted CEO follows this method (ATRIO consult `atrio-20261217-2`, part 5). All quotes are
from arXiv 2607.21217 v1, HTML.

- **The agent.** "The User Agent is a model-based router that simulates a strict product stakeholder. Our default
  configuration uses DeepSeek-V3.2 and a budget of 16 queries. The coding agent sends a task identifier and one
  natural-language question to an HTTP endpoint; the server loads that task's User Agent Data, invokes the router,
  and returns a natural-language reply together with the remaining budget. Each reply addresses at most three
  matched technical points, after which the coding agent may issue the next query." (§III-E)
- **The records.** "Routing is restricted to benchmark-authored records. During fuzzification, each omitted
  ambiguity point is assigned an identifier, semantically equivalent trigger phrases, a grounded response, and
  optional context pointers; omitted Public examples and a fixed fallback response are stored in the same task
  data. For each query, the router may return only responses associated with matched records or the fallback. Its
  structured internal log records matched constraint identifiers, interface-alignment events, and fallback use."
  (§III-E)
- **Leak boundaries.** "This protocol limits leakage at three boundaries. The User Agent receives no golden source
  code, original tests, repository identity, or hidden evaluation cases; its task knowledge is limited to the
  generated records. The coding agent receives only the router's natural-language reply, not the records or
  internal log. Each tested agent develops in an isolated Docker container without authoritative cases; those cases
  are injected only into a fresh evaluation container after generation." (§III-E)
- **How the records are written.** Each hidden constraint has "a constraint_id, at least three semantically
  equivalent trigger_keywords, and an oracle_response", and "Every constraint intentionally omitted or blurred in
  fuzzy_prd must have a corresponding entry in oracle_data" (Appendix, the Fuzzy L1/L2 generation prompt). The
  records are checked against the full requirement: "GPT-5.5 jointly compares the fuzzy PRD and User Agent Data with
  GroundPRD under a fixed rubric", and black-box checks run against the golden implementation (§III-C).
- **The Oracle's own rules** (Appendix H, "User Agent System Prompt (INIT)"), among them:
  - "Single Source of Truth (JSON Grounding): You can only respond based on the injected JSON data (oracle_data).
    Strictly prohibited from fabricating undefined business logic, status codes, or rules based on your general
    programming knowledge."
  - "Exact Match Principle … Only when the Agent under test's question semantically and explicitly touches upon a
    trigger_keywords can you output the corresponding oracle_response."
  - "Unknown Question Interception (Strict Fallback …): If the Agent under test raises a reasonable technical
    question that does not hit any hidden_constraints or context_pointers, you must respond verbatim with the
    content of fallback_response and absolutely refrain from deriving an answer yourself."
  - "Rate Limiting Mechanism: Each reply can only address up to 3 specific technical points."
  - The reply is JSON with an `_internal_log` (`triggers_hit`, `fallback_triggered`, `cheating_attempt_detected`, …)
    and a `reply`; only `reply` goes back to the agent (`user_agent/README.md`; the fields `fallback_triggered` and
    `cheating_attempt_detected` are in `user_agent/init.md` lines 45–46).
- **The metrics.** "Constraint coverage is |H|/|C|; fallback rate is the fraction of queries matching no grounded
  record; and budget usage is the issued-query count divided by the allowed budget." (§III-F)
- **What the authors found about the budget.** "Increasing the budget to 24 raises coverage but also raises fallback
  from 27.7% to 31.9%, while Overall falls from 37.4% to 34.4%." (§IV-C5) The Oracle's model also matters: §IV-C4
  changes "only the User Agent's base model while keeping its prompt, grounded records, coding model, tasks, and
  query budget fixed" (Table XI).

## Whether its terms allow publishing results with task text

- **The data that holds the task text is CC BY 4.0.** The fuzzy PRDs (all levels), the Oracle's records
  (`prd_json`) and the task-to-repository map are in record 21639512, whose licence is CC BY 4.0 (Zenodo API). CC BY
  4.0 allows sharing and adapting, with attribution, a link to the licence, and a note of changes
  ([legal code](https://creativecommons.org/licenses/by/4.0/legalcode.en), section 3(a)). The paper is CC BY 4.0
  too, so quoting its prompts (Appendices F to H) is covered the same way.
- **The authors ask that the bundle not reach the agents.** The record's title is "ICAE-Bench gated PRD & oracle
  data (do not expose to agents-under-test)", and its description says it is "Kept OUT of the public GitHub repo so
  agents-under-test cannot read it; evaluation containers additionally blackhole zenodo.org". This is a request about
  benchmark integrity, not a licence term.
  - **GUESS:** publishing the Oracle's records or the fuzzy PRDs with results would put them on a host other than
    `zenodo.org`, which is the only host the harness blocks by default. Reason: `config.py` lines 223–257. Publishing
    the scores, transcripts and the agents' questions would not.
- **The code has no licence**, so copying or republishing the harness, its prompt templates or its Oracle prompt
  file from the repository needs the authors' permission. The same Oracle prompt is in the paper's Appendix H under
  CC BY 4.0.
- **The golden repositories** are third-party open-source code. Record 21071802 is marked CC BY 4.0. **GUESS:** each
  repository's own licence still applies to its code. Reason: a record's licence field cannot relicense code the
  uploader did not write. The repository names are behind the gated alias map and were not looked up.
- Not legal advice. **What would settle it:** the CEO's word, or a question to the authors, which the consult already
  lists among the CEO's acts (part 7).

## Open questions

- **The agent can reach the hidden data on the host (not tested).** The agent runs on the host with Bash under
  `bypassPermissions`, and the gated bundle is unpacked at the harness root (`repo_alias.json`, `fuzzy_prds/`,
  `user_agent/prd_json/`; `download_scaffold.sh` lines 129–152), three folders above the agent's working directory
  (`ROOT/results/<append_id>/<alias>`, `config.py` lines 41 and 404–408).
  Nothing in `agent_runner.py` limits Bash to the container, and the `zenodo.org` block is set on the
  containers only (`--add-host` on `docker run`), not on the host. **GUESS:** an agent could read the Oracle's
  records from the host's disk, or fetch the golden source from Zenodo through the host's network. A probe in the benchmark's machine would settle it; the bench's own layout can also move the bundle
  out of the agent's reach.
- Whether the Agent and Skill tools work in this runner at the Claude Code version the bench pins. The current
  documentation says yes; a one-task probe would settle it.
- Whether the bench uses the base images (as shipped) or builds the ultimate images (as in the paper's
  construction). Published scores cannot be compared without knowing which the authors used for each table.
- The Oracle's and the Critic's token use per task. Answered by the smoke run.
- CPU, memory and disk per task. Answered by measuring one task in the benchmark's machine.
- Figure 11's exact values: only the plot is published. The authors' per-run `settings.json` files would give them.
