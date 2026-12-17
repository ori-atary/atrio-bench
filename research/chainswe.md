# ChainSWE: phase B study

Date: 2026-12-17. Role in the accepted design: the main benchmark ([consult `atrio-20261217-2`](https://github.com/ori-atary/atrio/blob/f56ef36/docs/consults/atrio-20261217-2.md), part 2). Not to be confused with SWE-Chain (arXiv 2605.14415), a different benchmark ([survey, section 2](benchmarks.md)).

How to read this file: every fact names its source and the commit or version read. "Review row N" is a row of [review B0](../board/reviews/b0-duet-survey.md), which checked the survey claim by claim. **GUESS:** marks an inference, with its reason. Nothing was run: runner facts come from reading code, not from execution. Image sizes are compressed sizes from the registry's API, not sizes on disk.

Sources read for this file, beyond the review:
- Harness: <https://github.com/C-lister/SWE-Edit>, read at `cdf4907` ("Support for ChainSWE"), folder [`evaluation/chainswe/`](https://github.com/C-lister/SWE-Edit/tree/cdf4907/evaluation/chainswe).
- Dataset rows: the Hugging Face datasets-server API for `C-lister/ChainSWE` (card at revision `dcaa484`), all four splits, read 2026-12-17.
- Image sizes: the Docker Hub API (`/v2/repositories/<repo>/tags/<tag>`, the `size` of the linux/amd64 image), for every image the dataset names, read 2026-12-17.

## Where it is

- Paper: arXiv [2607.02606](https://arxiv.org/abs/2607.02606), v2 dated 2026-09-01; EMNLP 2026, [ACL Anthology](https://aclanthology.org/2026.emnlp-main.371/) (review rows 16 and 68).
- Data: <https://huggingface.co/datasets/C-lister/ChainSWE>, 19.8 MB of parquet files, no code (review row 70). The paper's "Our data and code are available at C-lister/ChainSWE" names no host; `github.com/C-lister/ChainSWE` does not exist (review row 69).
- Harness: <https://github.com/C-lister/SWE-Edit>, a fork of <https://github.com/microsoft/SWE-Edit> with `evaluation/chainswe/` added; the dataset card links it ("Evaluation is run with the SWE-Edit", review row 71).
- Not public: the harness's docstrings refer to a parent repository (which they call "SWE-Chain", not the CUHK-ARISE benchmark of that name) holding the data file `continuous-swe/data/data.jsonl`, a credentials helper and an OpenHands runner ([`main.py`](https://github.com/C-lister/SWE-Edit/blob/cdf4907/evaluation/chainswe/main.py) and [`utils.py`](https://github.com/C-lister/SWE-Edit/blob/cdf4907/evaluation/chainswe/utils.py) at `cdf4907`; review, "Licence and runner facts").

## Licence (code and data, as read in the LICENSE file or card)

| Part | Licence | Where read |
|---|---|---|
| Data (`C-lister/ChainSWE`) | MIT, in the card's metadata (`license: mit`); no copyright line | [HF card](https://huggingface.co/datasets/C-lister/ChainSWE), review row 73 |
| Harness (`C-lister/SWE-Edit`) | MIT, "Copyright (c) Microsoft Corporation": the fork's inherited licence | [LICENSE at `cdf4907`](https://github.com/C-lister/SWE-Edit/blob/cdf4907/LICENSE) |
| Paper | CC BY 4.0 | ACL Anthology, review row 73 |
| Task images | Not stated. They come from the source benchmarks, each under its own terms. Distinct images per `source` value over all splits (one image appears under two values): `swe-rebench-v2` 112, `swe-gym` 43, `swe-rebench` 34, `swebench-pro` 27, `swebench` 23, `swebench-live` 10, `mixed` 1 | Dataset rows (`source`); the images' terms were not read |

## Runner

`evaluation/chainswe/main.py` at `cdf4907`, per sequence (a chain of bugs in one repository):
1. Pulls the sequence's `docker_image` and starts it as **root**, with no CPU, memory or network limit set (`utils.py`, the container's create arguments).
2. Installs `uv` inside the container with `curl -LsSf https://astral.sh/uv/install.sh | sh` (`utils.py`).
3. Runs the SWE-Edit agent inside the container through `docker exec`: `uv run --python 3.12 --with <sweedit wheel> /agent/run_agent.py` (`main.py`, `run_sweedit_in_container`).
4. Captures each bug's change as a git diff and writes predictions JSONL.

Options and defaults (`main.py`): `--mode sequential|sequential-memory|interleaved` (required); `--timeout 1800` seconds per agent run, that is, per bug (review row 81); `--max_workers 8` sequences in parallel; `--dataset continuous-swe/data/data.jsonl`, a path in the non-public parent repository. The agent's iteration limit is 100 (`max_iterations=100` in [`swebench_agent.py`](https://github.com/C-lister/SWE-Edit/blob/cdf4907/src/sweedit/core/agenthub/swebench_agent.py)), matching the paper's "100 turns".

Scoring, [`evaluate.py`](https://github.com/C-lister/SWE-Edit/blob/cdf4907/evaluation/chainswe/evaluate.py): replays each bug's `model_patch` in fresh containers, `--mode sequential|interleaved` (default `interleaved`), `--test-timeout 900` seconds, `--workers 8`. Each scoring container is limited to 6 GB memory, 2 CPUs, 1 GB shared memory and 1,024 processes. It writes a read-only test reporter into the container and runs the bug's `test_cmds`.

The dataset's rows carry every field the runner and scorer read (`continuous_id`, `repo`, `base_commit`, `docker_image`, `source`, `bug_fixes` with `swebench_instance_id`, `patch`, `test_patch`, `test_cmds`, `FAIL_TO_PASS`, `PASS_TO_PASS`). **GUESS:** a JSONL export of one split, passed with `--dataset`, stands in for the missing data file. Untested.

## Does it take an outside agent, and how

**Not natively.** The runner drives SWE-Edit only. **But the scorer is agent-agnostic:** it reads a `model_patch` per bug (review, "Licence and runner facts"). So an outside agent, Claude Code with or without ATRIO, needs a wrapper that replaces `run_sweedit_in_container` with its own call on the same container and workspace, and keeps the runner's git-diff capture and output shape. The wrapper also has to replace the runner's model credentials, which map a local `.env` to one of four API types, `OPENAI`, `AZURE_OPENAI`, `ANTHROPIC` and `CLOUDGPT`; only `CLOUDGPT` is an Azure-hosted endpoint, and it alone needs the non-public helper `cloudgpt_aoai.py` (`utils.py`).

Where the outside agent runs is open: inside the task container, as the runner runs SWE-Edit, or on the host working through `docker exec`, as ICAE-Bench does. The CTO's answer to [proposal P4](../board/proposals/b0-design-proposals.md) is that phase D's driver plans both launch shapes; which shape this benchmark uses is still open. The runner execs as root; Claude Code refuses `--dangerously-skip-permissions` as root (**GUESS** from its documented behaviour, not checked here), so an in-container agent would need a non-root user.

## Task images and their size

- One image per sequence, named in the row's `docker_image`. All are linux/amd64 (review row 78; Docker Hub API).
- The paper: the source benchmarks "ship pre-built Docker images"; one environment per chain is reset to the base commit (review row 76).
- Which images a run needs depends on the split, and which split is canonical is open:

| Split | Sequences | Bug fixes | Distinct images | Compressed size per image (min / median / max) | Sum |
|---|---:|---:|---:|---|---:|
| `unique` | 213 | 956 | 213 | 0.45 / 1.04 / 8.63 GB | 334.9 GB |
| `len_3` + `len_4` + `len_5` | 376 | 1,504 | 249 | 0.45 / 1.04 / 8.63 GB | 397.8 GB |

  Counted from the datasets-server rows and the Docker Hub API on 2026-12-17; GB is 10^9 bytes. The `unique` figures match the review's (row 79). The card calls `unique` "a non-overlapping sequence union from the three length-specific splits, not additional data"; still, 36 images (62.9 GB) are used only by length-split sequences that `unique` leaves out.
- Hosts: all on Docker Hub; namespaces over the 249 images: `swerebenchv2` 112, `xingyaoww` 43, `swerebench` 34, `jefzda` 27, `swebench` 23, `starryzhang` 10.
- The sums count shared base layers once per image. **GUESS:** a full pull downloads less than the sum, since many images share bases; on disk, after decompression, each image takes more than its compressed size. Neither is measured.

## What one task's run needs

One task is one chain of 3–5 bugs (mean 3.04 in the paper; review row 84).

| Need | What the sources say | Source |
|---|---|---|
| CPU and memory | The paper's machine: "CPU-only Linux server (x86_64) with 32 cores and 64 GB of RAM", running 4 evaluations in parallel. The runner sets no limit on the agent's container; each scoring container is held to 2 CPUs and 6 GB. **GUESS** (the review's): about 16 GB per run, from 64 GB shared by 4 runs. | arXiv HTML §4, review row 80; `utils.py`, `evaluate.py` at `cdf4907` |
| Disk | The chain's image: 0.45–8.6 GB compressed (above). Disk for the container's workspace, `uv`, a Python 3.12 and the agent's dependencies is not stated. | Docker Hub API; not found in the paper or the code |
| Network | Needed by the runner: it downloads `uv` from astral.sh inside the container, and the agent calls its model API. **GUESS:** `uv run --python 3.12 --with <wheel>` also downloads Python 3.12 and the wheel's dependencies unless the image has them. The paper states no network rule. The scorer downloads nothing inside the container (it copies in only its own pytest reporter), but it pulls the image when it is absent (`pull_and_start_container`), so scoring needs the registry; it sets no network limit; whether the bugs' test commands need the network is not known. | `utils.py`, `main.py`, `evaluate.py` at `cdf4907`; survey, section 5 |
| Wall-clock time | Not reported. The limits: 30 minutes per bug for the agent (`--timeout 1800`; the paper: "a per-instance timeout of 30 minutes") and 900 s per scoring test run. So at most 1.5–2.5 h of agent time per chain of 3–5 bugs, plus scoring (arithmetic on the limits, not a measurement). | arXiv HTML §4, review row 81; `main.py`, `evaluate.py` |
| Tokens | Total tokens are not reported. The paper gives peak context per chain, 42k–64k tokens (Table 8), and cost per chain in currency only (Table 2), "computed from the input and output tokens". | review rows 82 and 83; consult `atrio-20261217-2`, part 2 |

## Open questions

Each says what would answer it.
- **Which split is canonical**, and how the paper's 100 chains and 304 bugs relate to the card's 376 sequences and 1,504 fixes. The authors' answer, or the paper's split named in a later version.
- **Disk per run, and size on disk of the images.** A pull and one run in the benchmark's machine (a phase D measurement, not this lane's).
- **Whether scoring runs offline.** One scoring run with the container's network off, in the benchmark's machine.
- **Tokens and wall-clock time per chain for Claude Code, and for each arm.** Only a run measures them; the smoke run in the accepted design does.
- **Memory per run.** A measurement of one chain's peak container memory.
- **Where an outside agent runs** (inside the container or on the host) and whether it must run as non-root: phase D's driver design, which plans both shapes (the CTO's answer to [proposal P4](../board/proposals/b0-design-proposals.md)).
- **The task images' terms.** The source benchmarks' licences, read at each source.
