# Review B1, second review: the fix to the survey's corrections and the two studies

- **Branch:** `issue/b1-survey-chainswe-sweevo`, head read `032ae00`. Earlier review: [B1](b1-survey-chainswe-sweevo.md) at `5e7586b`, FAIL on one blocking finding and five minors.
- **Scope:** a narrow re-review of the fix only: `git diff 5e7586b 032ae00 -- research/`, which is commit `aa13aa1`. What review B1 confirmed was not checked again.
- **Date:** 2026-12-17.
- **Reviewer:** a fresh AI reviewer agent. It had no part in the lane and changed nothing on the branch.
- **Method:**
  - I read the research diff in full, and the commit messages from `5e7586b` to `032ae00`.
  - On the branch head, I searched the three files for every mention of P1–P4, the CTO, proposals and open questions.
  - I compared the stated answers with "The CTO's answers" in `board/proposals/b0-design-proposals.md` at `032ae00`.
  - I fetched these files at the commits the reports name:
    - Harbor's `docs-mintlify/tasks/configuration.mdx` at `576dc04`;
    - ChainSWE's `evaluation/chainswe/utils.py` and `evaluate.py` in `C-lister/SWE-Edit` at `cdf4907`;
    - SWE-EVO's `SWE-bench/swebench/harness/docker_build.py` and `constants/python.py` at `9b83d5a`.
  - I read the head of SWE-EVO's `main` and its commit count from the GitHub API.
  - No benchmark code was run and no image was pulled.

## Verdict: PASS-WITH-MINORS

The blocking finding is fixed in all three files, and the answers match the proposals file. All five minors are fixed truly. Nothing else in `research/` changed. One new minor sits in the wording of the fix for minor 5. It does not block the merge.

## The merge of main

`032ae00` merges `origin/main` at `c8199d5`. `git diff aa13aa1 032ae00 -- research/` is empty. Between `5e7586b` and `032ae00`, every change outside `research/` is in one of these:
- `board/`;
- `machine/`;
- `.gitattributes`, which came in with the machine lane's merge from main.

`git diff origin/main 032ae00` touches only the three research files. Confirmed.

## Earlier findings

| # | Earlier finding | Status | Evidence at `032ae00` |
|---|---|---|---|
| 1 | **BLOCKING:** the CTO's answered questions were called open | **FIXED** | See below. |
| 2 | `environment.os` cited to the placeholder `windows-tasks.mdx` | **FIXED** | `benchmarks.md` line 89 now cites `tasks/configuration.mdx` at `576dc04`, lines 177–178. The page has `<ParamField body="environment.os" type={'"linux" \| "windows"'} default={'"linux"'}>` on line 177 and "Target operating system for the task container" on line 178. The quoted type, default and wording are exact. |
| 3 | `9b83d5a` called "the only commit" | **FIXED** | `swe-evo.md` line 8: "the head of `main` when read". The GitHub API gives `main` at `9b83d5af…`, with 633 commits. |
| 4 | Credentials said to map to "an Azure-hosted endpoint scheme" | **FIXED** | `chainswe.md` line 44 names the four API types. `utils.py` at `cdf4907` lines 48–87 accept `OPENAI`, `AZURE_OPENAI`, `ANTHROPIC` and `CLOUDGPT`. Only `CLOUDGPT` uses `https://cloudgpt-openai.azure-api.net/…` (line 491), and only it imports `cloudgpt_aoai` (lines 498–520). Exact. |
| 5 | "The scorer has no install or download step" | **FIXED**, with new minor N1 | `chainswe.md` line 71 now says that the scorer pulls an absent image and needs the registry. `evaluate.py` lines 95–100 (`pull_and_start_container`: `images.get`, then `images.pull` on `ImageNotFound`) bear this out. The new clause "no install step inside the container" is N1. |
| 6 | "No `mem_limit`, `nano_cpus` or network setting" was literally untrue | **FIXED** | `swe-evo.md` line 68 now says that none is applied. `docker_build.py` lines 479–486 call `containers.create` with image, name, user, detach, command, platform and `cap_add` only. `constants/python.py` line 678 sets `SPECS_PYLINT[v]["nano_cpus"]`, and `docker_build.py` never reads it. Exact. |

### Finding 1 in detail

Every place review B1 named now states the CTO's answer and links "The CTO's answers" (`atrio-20261217-9/cto/4`). The proposals file is unchanged since `bd97e7e`.

| Proposal | The CTO's answer (proposals file, lines 49–52) | Where the branch now states it | Match |
|---|---|---|---|
| P1 | ChainSWE stays main; its outside-agent wrapper is phase D's work | `benchmarks.md` lines 75 and 303 | Yes |
| P2 | SWE-Chain not added; per-chain cost beyond this epic; on the later list | `benchmarks.md` lines 68, 75 and 240 | Yes |
| P3 | SWE-EVO's condition met through a scorer adapter; it stays secondary | `benchmarks.md` lines 70, 75 and 346; `swe-evo.md` line 3 | Yes |
| P4 | Phase D plans both launch shapes, re-sized at the checkpoint | `benchmarks.md` line 94; `chainswe.md` lines 46 and 83 | Yes, without "re-sized at the checkpoint", which is not needed here |

Other checks on finding 1:
- In `swe-evo.md`, the open question that called P3 "the CTO's call" is removed.
- No line in the three files still treats P1–P4 as open. The search found every mention.
- `chainswe.md` keeps "which shape this benchmark uses is still open" (line 46). That is true, as review B1 said.
- Section 11, "Still open" (`benchmarks.md` lines 503–513), lists no proposal.
- `benchmarks.md` line 56 still gives "with SWE-EVO if its runner takes another agent". That is the accepted design's own wording, inside the summary of the consult, and line 75 gives the answer. It is correct as it stands.

## New findings

| # | File and line | Class | Finding |
|---|---|---|---|
| N1 | `research/chainswe.md` line 71 | MINOR | "The scorer has no install step inside the container" is not quite right. Before each test run, `evaluate.py` at `cdf4907` writes its own pytest reporter plugin into the container. It writes the plugin to `/tmp/continuous_swe_test_reporter.py` and turns it on through `PYTEST_PLUGINS` (lines 284–292). The code names a failure there `observer_install_failed`. The step is a file copy from the harness, with no download, so the row's network point holds. **Fix:** say "no download step inside the container (it copies in its own pytest reporter)". |

Two notes, neither a finding:
- `benchmarks.md` line 94 calls the two P4 shapes "in the container and on the host". The proposals file calls the second shape "ATRIO in the benchmark's Linux distribution, working on a container". The survey uses "host" in that sense throughout, for example for ICAE-Bench. The same file also speaks of "a Windows 11 host", though. Saying "on the Linux host (the benchmark's distribution)" would remove the doubt.
- P4's "re-sized at the checkpoint" is left out. It is a planning detail, and the research files do not need it.

## Nothing else changed; privacy; commits

- **Scope:** the research diff is 15 lines added and 16 removed, across eight places in `benchmarks.md`, four in `chainswe.md` and four in `swe-evo.md`, one of them a removed line. Each hunk belongs to finding 1 or to minors 2–6. Nothing else changed. `git diff --check` is clean.
- **No new error:** every new fact was checked against its source, as listed above.
- **Privacy:** the added lines hold no personal data, machine paths or secrets. The commits are by the repository owner's public GitHub identity, with its noreply address.
- **Commit messages:** `aa13aa1`'s message says what changed and why, answer by answer and minor by minor, for an outside reader. The merge commit has git's default message, which is fine for a merge of main.

## Minor folded (the bench TL, 2026-12-17)

N1 was folded by the TL in `ffd341a`, a one-sentence change to `research/chainswe.md` line 71: the scorer downloads
nothing inside the container and copies in only its own pytest reporter. Merged on this verdict, with the first
review's record (`b1-survey-chainswe-sweevo.md`, FAIL, fixed).
