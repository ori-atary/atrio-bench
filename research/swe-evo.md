# SWE-EVO: phase B study

Date: 2026-12-17. Role in the accepted design: with ChainSWE, "SWE-EVO if its runner takes another agent" ([consult `atrio-20261217-2`](https://github.com/ori-atary/atrio/blob/f56ef36/docs/consults/atrio-20261217-2.md), part 2). Whether its scorer meets that condition went to the CTO as a question, and the CTO's answer is yes: the condition is met through a scorer adapter, and SWE-EVO stays secondary ([proposal P3](../board/proposals/b0-design-proposals.md), "The CTO's answers").

How to read this file: every fact names its source and the commit or version read. "Review row N" is a row of [review B0](../board/reviews/b0-duet-survey.md), which checked the survey claim by claim. **GUESS:** marks an inference, with its reason. Nothing was run: runner facts come from reading code, not from execution. Image sizes are compressed sizes from the registries' APIs, not sizes on disk.

Sources read for this file, beyond the review:
- Repository: <https://github.com/SWE-EVO/SWE-EVO>, read at `9b83d5a` (the head of `main` when read; `bdqnghi/SWE-EVO` serves the same, review row 90).
- Dataset rows: the Hugging Face datasets-server API for `Fsoft-AIC/SWE-EVO` (revision `77310c7`, last modified 2025-12-24), split `test`, read 2026-12-17.
- Image sizes: the Docker Hub API for the 42 Docker Hub images, and the ghcr.io registry API (each image's manifest, summing its layer sizes; config read for OS and architecture) for the 6 ghcr.io images, read 2026-12-17.

## Where it is

- Paper: arXiv [2512.18470](https://arxiv.org/abs/2512.18470), latest v6 dated 2026-05-22 ([v6 HTML](https://arxiv.org/html/2512.18470v6); review row 89).
- Code: <https://github.com/SWE-EVO/SWE-EVO>. It vendors three components: `OpenHands/`, `SWE-agent/` and `SWE-bench/` (the scorer).
- Data: <https://huggingface.co/datasets/Fsoft-AIC/SWE-EVO>, one split `test`, 48 rows, citing arXiv 2512.18470 (review row 91). The repo also holds a copy, `hf_out/hf_dataset/test/`, written by `make_hf_dataset.py` (review row 92).

## Licence (code and data, as read in the LICENSE file or card)

| Part | Licence | Where read |
|---|---|---|
| Repository | MIT, with SWE-bench's copyright line ("Copyright (c) 2023 Carlos E Jimenez, John Yang, …") carried over | [LICENSE at `9b83d5a`](https://github.com/SWE-EVO/SWE-EVO/blob/9b83d5a/LICENSE); review row 93 |
| `SWE-bench/` (scorer) | MIT, the same SWE-bench copyright line | `SWE-bench/LICENSE` at `9b83d5a` |
| `SWE-agent/` | MIT, "Copyright (c) 2024 John Yang, Carlos E. Jimenez, …" | `SWE-agent/LICENSE` at `9b83d5a` |
| `OpenHands/` | MIT outside `enterprise/`; "All content that resides under the enterprise/ directory is licensed under the license defined in "enterprise/LICENSE"", and that folder is present | [`OpenHands/LICENSE` at `9b83d5a`](https://github.com/SWE-EVO/SWE-EVO/blob/9b83d5a/OpenHands/LICENSE); `enterprise/LICENSE` not read |
| Data (`Fsoft-AIC/SWE-EVO`) | **Conflicting:** the card's metadata says `license: apache-2.0`; its text and badge say "This project is released under the MIT License" | [HF card](https://huggingface.co/datasets/Fsoft-AIC/SWE-EVO); review row 94 |
| Task images | Not stated; SWE-bench's environment images, built by third parties (below) | not read |

The data licence conflict needs resolving, by asking the authors, before the data is used or republished.

## Runner

Two steps, per the [README at `9b83d5a`](https://github.com/SWE-EVO/SWE-EVO/blob/9b83d5a/README.md):
1. **Generate** a patch per instance with OpenHands (CodeActAgent, `run_infer.sh`) or SWE-agent (`sweagent run-batch --instances.path_override <repo>/hf_out/hf_dataset`). The paper's limits are 100 iterations (OpenHands) or 100 LLM calls (SWE-agent) (review row 100). **Gap:** the README's OpenHands command, `./evaluation/benchmarks/swe_bench/scripts/run_infer.sh`, is run from `OpenHands/`, but the vendored copy has no `evaluation/` folder at `9b83d5a`; only the SWE-agent path is complete in the repo.
2. **Score** with [`SWE-bench/evaluate_instance.py`](https://github.com/SWE-EVO/SWE-EVO/blob/9b83d5a/SWE-bench/evaluate_instance.py) `--trajectories_path <dir> --scaffold OpenHands|SWE-agent --max_workers <n>` (default 4). It:
   - reads `output.jsonl` (OpenHands) or `preds.json` (SWE-agent) from the trajectories folder, taking only the patch;
   - loads the task records from `output_final/*.json`, a folder **not in the repository** at `9b83d5a` (it is `make_hf_dataset.py`'s input, `SRC_DIR = "output_final"`);
   - merges the instance's test patch and the agent's patch, pulls each instance's image and retags it under SWE-bench's names, builds environment images that are missing, and runs SWE-bench's `run_instances` with a timeout of 1800 s per instance.

## Does it take an outside agent, and how

**Not natively:** the generators are OpenHands and SWE-agent only, and Claude Code is not mentioned (review rows 15 and 95). **But the scorer takes any agent's patch:** an outside agent can be scored by writing SWE-agent's `preds.json`, `{instance_id: {"model_patch": "<diff>"}}`, and running the scorer with `--scaffold SWE-agent` (review, "Licence and runner facts"). The task stays one release jump per instance, not a chain.

The scorer also needs `output_final/`. The dataset's rows carry the fields it reads (`repo`, `instance_id`, `version`, `end_version`, `test_patch`, `image`, `FAIL_TO_PASS`, `PASS_TO_PASS`, `test_cmds`, `log_parser`). **GUESS:** writing each row to `output_final/<instance_id>.json` stands in for the missing folder. Untested.

An outside agent would work in the instance's image, as the generators do, with the repository at its start version and the release notes as the task.

## Task images and their size

One image per instance, named in the row's `image`. All 48 are linux/amd64 (Docker Hub API; ghcr.io image configs).

| Registry | Images | Compressed size per image (min / median / max) | Sum | Source |
|---|---:|---|---:|---|
| Docker Hub, `xingyaoww/sweb.eval.x86_64.*` | 42 | 1.05 / 1.37 / 3.01 GB | 70.9 GB | Docker Hub API; review row 98 gave 1.05–3.0 GB and about 71 GB |
| ghcr.io, `epoch-research/swe-bench.eval.x86_64.*` (4 `psf/requests`, 2 `scikit-learn`) | 6 | 0.81 / 0.82 / 1.41 GB | 6.1 GB | ghcr.io manifests, sum of layer sizes |
| All | 48 | 0.81 / 1.36 / 3.01 GB | 76.9 GB | |

GB is 10^9 bytes, read 2026-12-17. The sums count shared base layers once per image (all six ghcr.io images share their first layer, for example). **GUESS:** a full pull downloads less than the sum, and on disk each image takes more than its compressed size. Neither is measured.

By repository (dataset rows): `iterative/dvc` 26, `dask/dask` 8, `psf/requests` 4, `modin-project/modin` 3, `pydantic/pydantic` 3, `conan-io/conan` 2, `scikit-learn/scikit-learn` 2.

## What one task's run needs

One task is one instance: one release-to-release jump in one repository. On average it changes 20.9 files and 610 lines and has 874 tests (paper v1, Table 1, as read by consult `atrio-20261217-2`, part 2).

| Need | What the sources say | Source |
|---|---|---|
| CPU and memory | Not stated by the paper. The scorer applies no CPU, memory or network limit to its containers: `docker_build.py` creates them (`containers.create`) with none, at `9b83d5a`. (`constants/python.py` sets a `nano_cpus` value for one spec, but nothing passes it to a container.) SWE-bench's own guide asks for "16GB+ RAM" and 8 CPUs for Docker Desktop: SWE-bench's figures, not SWE-EVO's. | `evaluate_instance.py`, harness code; [SWE-bench Docker guide](https://www.swebench.com/SWE-bench/guides/docker_setup/), review row 99 |
| Disk | The instance's image: 0.81–3.01 GB compressed (above). SWE-bench's guide asks for "at least 120GB free" for its whole harness. Disk per run is not stated. | registry APIs; review row 99 |
| Network | During generation: "we block internet access" (paper); the model API is still reached. During scoring: the scorer pulls each image, so it needs the registry; whether the tests need the network is not stated. | arXiv v6, review row 10; `evaluate_instance.py` |
| Wall-clock time | Not reported. The limits: 100 iterations or 100 LLM calls per instance for generation; SWE-agent's defaults of 30 s per command and 1800 s of total command time, which stops the agent at its next step (not overridden in `SWE-agent/config/default.yaml`); 1800 s per instance for scoring. | review row 100; [`SWE-agent/sweagent/tools/tools.py`](https://github.com/SWE-EVO/SWE-EVO/blob/9b83d5a/SWE-agent/sweagent/tools/tools.py); `evaluate_instance.py` |
| Tokens | Not reported; nor time or cost. | arXiv v6, review row 100 |

## Open questions

Each says what would answer it.
- **The data licence** (Apache-2.0 tag against MIT text). The authors' answer, or a corrected card.
- **Whether the scorer accepts an outside agent's `preds.json` end to end**, given the missing `output_final/` folder. One scoring run with gold patches in the benchmark's machine (phase D, not this lane's).
- **The missing OpenHands evaluation folder.** Only matters if the plain arms are to be checked against the paper's OpenHands numbers; the authors' answer, or OpenHands' upstream `evaluation/` at a matching version.
- **CPU, memory, disk and wall-clock time per instance.** A measurement of one instance in the benchmark's machine.
- **Tokens per instance** for each arm. Only a run measures them; the smoke run in the accepted design does.
- **The task images' terms.** SWE-bench's and the image builders' terms, read at each source.
