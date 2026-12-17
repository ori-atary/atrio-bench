# Multi-step SWE: the phase B study

Date: 2026-12-17. Lane B2 of brief `atrio-20261217-9` (phase B, the study).

**Nothing here is an ATRIO result.** No benchmark code was run for this file. Every runner fact comes from reading
code and documentation. Every number is the benchmark authors' own, or was counted from their files as stated.

## How this file was made

- It builds on the review `board/reviews/b0-duet-survey.md` (B0). Facts that B0 marked CONFIRMED were not checked
  again; they are cited as "B0 row N". Nothing that B0 marked WRONG or NOT SUPPORTED is carried over.
- Sources opened for this file, all read on 2026-12-17:
  - The repository `Klavis-AI/Multi-step-SWE` at commit `346719bbb9eb9afaf16ac1eda038cff87ca9f343` (2026-11-04),
    the same commit B0 read. All 69 `task.toml` files were parsed with Python's `tomllib`; the counts below come from
    that parse.
  - Harbor's documentation, `harbor-framework/harbor` at commit `576dc046920d90cf8937ecf7792cbf6cc0ca1757`, folder
    `docs-mintlify/`.
  - The paper, arXiv 2611.07166 v1, from its HTML full text: <https://arxiv.org/html/2611.07166>.
- **GUESS:** marks an inference, with its reason. "Not found" says where it was looked for.

## Where it is

- **Paper:** arXiv 2611.07166, v1 submitted on 4 November 2026 (<https://arxiv.org/abs/2611.07166>; B0 row 18
  corrects the survey's date). The paper's own licence on arXiv is CC BY 4.0 (the arXiv HTML header).
- **Code and tasks:** <https://github.com/Klavis-AI/Multi-step-SWE>, 69 task folders under `tasks/` (B0 row 21).
- **Site and leaderboard:** <https://multistepswe.com>. Its leaderboard table needs JavaScript and was not read
  (B0 row 20).
- **Hugging Face dataset:** none (B0 row 22).

## Licence

- **Repository, tasks included:** MIT, "Copyright (c) 2026 Klavis AI"
  ([LICENSE](https://github.com/Klavis-AI/Multi-step-SWE/blob/346719bbb9eb9afaf16ac1eda038cff87ca9f343/LICENSE)).
  The README: "Bundled upstream code retains its original license." (B0 row 23)
- **The task text is in that repository.** Each task folder holds `task.toml`, an `environment/` Dockerfile, and per
  step an `instruction.md`, `tests/`, a `solution/` and a `workdir/`. So the task text, the reference solutions and
  the verifiers are all published under the repository's MIT licence, except bundled upstream material.
  - Bundled upstream material is marked per task: 66 of the 69 task folders have a `LICENSES/` folder and a
    `THIRD_PARTY_NOTICES.md`; `h264-decoder-profile-chain`, `jvm-classfile-version-chain` and
    `pdf-library-version-chain` have neither (counted by review B2 over all 69 folders at `346719b`). Across
    `tasks/`, 322 files and 73 folders, the `LICENSES/` folders among them, have names that start with LICENSE or
    COPYING in any case (counted by review B2 with `git ls-tree` at `346719b`; an earlier `find` gave 395, files and
    folders together).
    For example, `lua-vm-version-chain`'s notice names Lua (MIT) and the official Lua test suites.
  - ATRIO's consult `atrio-20261217-2` (part 2) says "data licence not stated". The repository shows that the tasks
    are in the MIT-licensed repository itself, with upstream parts under their own licences.
- **Runner (Harbor):** Apache-2.0 (B0 row 24).
- **Publishing results with task text:** MIT allows copying and publishing with the copyright and permission notice
  kept. Upstream material keeps its own licence, so a quote of a task's upstream part follows that part's notice.
  **GUESS:** a published ATRIO result that quotes `instruction.md` text needs only the MIT notice and attribution. The
  reason is that the instructions sit in the MIT repository outside the `LICENSES/` folders. This is a reading of
  the licence text, not legal advice.

## Runner

- **Harbor**, installed with `uv tool install harbor`. One task:
  `harbor run --path tasks/lua-vm-version-chain --agent claude-code --model <model> --effort max --allow-agent-host api.anthropic.com`.
  Full evaluation: `--path tasks --n-attempts 4` (B0 row 25).
- **Steps:** Harbor's multi-step format. "Each step starts a fresh conversation by default"; `--resume-trajectory`
  continues the session instead (`docs-mintlify/tasks/multi-step.mdx` line 141; B0 row 43).
- **Verifier:** all 69 tasks set `verifier.environment_mode = "separate"`, so each step is graded in its own
  container. The paper (Appendix A): "When the agent finishes or its budget expires, Harbor copies the workspace into
  the step's verifier container. … Every step runs and is scored even if an earlier step received a reward of zero."
- **Scoring:** all 69 tasks set `multi_step_reward_strategy = "mean"`. The README: "Compute task solve rate from all
  step rewards; Harbor's mean reward is not the task solve rate." (B0 row 41)
- **The paper's own runs:** "Each model is run four times per task", each in "an agent harness provided by Harbor
  (Claude Code, Codex CLI, mini-swe-agent, or Grok Build) at the highest reasoning effort that the harness supports"
  (§3.1). "Every harness is used as provided by Harbor, without custom tools or prompts." (Appendix D; B0 row 27)

## Does it take an outside agent, and how

**Yes. Claude Code is a built-in Harbor agent (`claude-code`), and it runs inside the task container.**

- Harbor installs the agent into the container while the image is set up. The sample `task.toml` says it in a
  comment: the `[environment]` network is "Public only for image setup: Harbor installs the agent harness under this
  baseline. The agent phase has no network". All 69 tasks set `environment.network_mode = "public"`.
- Harbor "reuse[s] the version installed in the image if it matches the requested `version`, or if no version is
  specified. Otherwise, they install the requested version (latest if unspecified)."
  (`docs-mintlify/agents/pre-integrated-agents.mdx`; B0 row 26)
- **Ways to put ATRIO in the container, as documented by Harbor:**
  - `--skill <dir>`: Harbor "Uploads each directory to `/runtime/skills/<skill-name>` in the agent sandbox", and
    "Claude Code uses `$CLAUDE_CONFIG_DIR/skills`" (`docs-mintlify/jobs/skills.mdx` lines 13 and 17). Skills are
    uploaded "after the environment healthcheck and before agent setup".
  - A native settings file for Claude Code: `--ak "config=<file>"` or inline JSON
    (`pre-integrated-agents.mdx`, "Native configuration").
  - A pre-built image: with `--ak skip_install=true`, Harbor "trusts the image to provide the agent and
    everything it needs to run" (same page, "Pre-installed agents").
  - A custom installed agent (`BaseInstalledAgent`; B0's runner table).
- **What ATRIO needs in the container:** ATRIO's README asks for "Claude Code 2.1.340 or later, Git, Python 3.13 or
  later" ([README at `f56ef36`](https://github.com/ori-atary/atrio/blob/f56ef36/README.md), "Quick start").
  - The task images' base images, from the final-stage `FROM` lines of the 69 `environment/Dockerfile` files
    (counted by review B2): `debian:bookworm-slim` 44, Debian-based `rust` 10, `node` 3 and `golang` 3, Ubuntu
    (20.04, 22.04 and 24.04) 4, and one each of `python:3.7-slim-bullseye`, `debian:trixie-slim`,
    `eclipse-temurin:21-jdk`, `gcc:16` and `python:3.11-slim-bookworm`.
  - Two of the 69 Dockerfiles name Python 3.13 or later (a `grep` for `python3.13`–`3.19`, `python:3.13`–`3.19` or
    `uv python install`). A third gets one without naming it: `dwarf-debugger-version-chain` is on
    `debian:trixie-slim` and installs `python3`, which is 3.13.5 in Debian 13
    ([packages.debian.org](https://packages.debian.org/trixie/python3); found by review B2). So at least 3 task
    images have a Python 3.13 or later.
  - **GUESS:** most task images need a Python 3.13 added before ATRIO can run. Reason: Debian bookworm's own
    `python3` package is 3.11.2 ([packages.debian.org](https://packages.debian.org/bookworm/python3), read 2026-12-17), and apart from `debian:trixie-slim` (one task), none of the other base images comes with a 3.13. A build in the benchmark's machine would
    settle it.
- **Network during the agent phase:** 20 tasks `no-network`, 36 `allowlist`, 13 with no agent network set, which is
  public (B0 row 36). Harbor auto-allowlists the agent's model endpoint when no host is given
  (`docs-mintlify/agents/base-url-management.mdx`). So ATRIO has to be in the image, or uploaded by Harbor, before
  the agent phase starts.
- **A scripted user:** Harbor has a "Simulate a user" trial type, in which "a user agent … receives the task
  instruction" and "the target starts without it and learns the task through conversation"
  (`docs-mintlify/jobs/simulate-a-user.mdx`). It is listed here as a runner fact only; the accepted design's
  scripted CEO follows ICAE-Bench's method (see `research/icae-bench.md`).

## Task images and their size

- Each task builds its own image from `environment/Dockerfile`, and a separate verifier image. No `task.toml` names a
  registry image (B0 row 29).
- **Sizes: not stated anywhere.** Looked for in the README, the paper, and every `task.toml` (no `docker_image`
  field). The images are built locally, so only a build can measure them: a `docker build` of each task in the
  benchmark's machine, reading `docker image inspect --format '{{.Size}}'` (the size on disk, uncompressed). That is
  not this lane's work.
- `build_timeout_sec` in `[environment]`, over the 69 tasks: 900 s (2 tasks) to 14,400 s (1 task); 33 tasks set
  1,800 s. These are limits for building the image, not measured build times.

## What one task's run needs

Counted from the 69 `task.toml` files at `346719b`, except where a paper section is cited.

| Need | What the tasks set | Count of tasks |
|---|---|---|
| CPU (agent environment) | 4, 7 or 8 CPUs | 34, 32, 3 |
| Memory (agent environment) | 6, 8, 12, 16 or 32 GiB (`memory_mb` 6,144 to 32,768) | 2, 33, 7, 26, 1 |
| Disk (agent environment) | 10 to 60 GiB (`storage_mb` 10,240 to 61,440); 20 GiB in 33 tasks | 69 |
| GPU | none (`gpus = 0`) | 69 |
| Verifier container | 4 to 8 CPUs, 4 to 32 GiB memory, 10 to 60 GiB disk, always separate | 69 |
| Agent network | `no-network`, `allowlist` (model host), public | 20, 36, 13 |
| Steps per task | 5 to 15 | 69 |

- **Harbor's own defaults** do not apply to these tasks, since every task sets its values. When a task omits them,
  "Harbor leaves CPU sizing to the selected provider", and the same for memory and storage
  (`docs-mintlify/tasks/configuration.mdx` lines 182–190; B0 row 32 corrects the survey here).
- **GUESS:** while a step is graded, the agent container and the verifier container may both be alive, so the
  machine's peak need per task may be the sum of the two. Reason: the verifier is a separate container that receives
  a copy of the workspace. Whether Harbor stops the agent container first was not checked.
- **Wall-clock time (budgets).** Each step's agent budget is 2, 3 or 4 hours (B0 row 34). Summed per task over the
  69 `task.toml` files: 10 to 60 hours, median 16 hours, 1,298 hours over all 69 tasks. The verifier budgets, summed
  per task, run from 3.3 to 88.7 hours (median 8). These are limits, not measured times.
- **Wall-clock time (measured by the authors).**
  - On later steps, "agents spent a median of 45 minutes on each of them" (§2.7; B0 row 35).
  - "Only 12% of failed steps run to within five minutes of the time budget. For six of these models, the median
    failed step uses 24–37% of its budget, leaving 77–93 minutes unused" (§3.3).
  - In the EVM case study, three rollouts solved the task, "each in 6.4 to 7.5 hours of agent time" (Appendix B).
- **Tokens: not reported.** No token figure was found in the paper's HTML (B0 row 37), and the leaderboard was not
  readable. What would answer it: the smoke run's own count, in the benchmark's machine.
- **Hardware the authors used: not stated.** Searched the paper's HTML for machine, CPU, cloud and provider terms;
  none were found.

## Open questions

- Built image sizes, per task. Answered only by a build in the benchmark's machine.
- Tokens per step and per task on each arm. Answered only by the smoke run.
- Whether the agent and verifier containers run at the same time (the machine's peak memory). Answered by Harbor's
  code, or by watching one task run.
- Which way ATRIO goes into the container (`--skill`, a native settings file, a pre-built image with
  `skip_install`, or a custom agent), and how its Python 3.13 gets there. A driver decision, not this lane's.
- Whether Claude Code's sign-in works when the agent phase may reach only the model host. Answered by a one-task
  probe.
- The leaderboard's rows and its model and harness settings: the site needs JavaScript (B0 row 20).
