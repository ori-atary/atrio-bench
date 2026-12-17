# CompactionBench: its method only

Date: 2026-12-17. Lane B2 of brief `atrio-20261217-9` (phase B, the study).

The accepted design uses CompactionBench for its method only: it names no released code or data (ATRIO consult
`atrio-20261217-2`, part 2). **Nothing here is an ATRIO result**, and no code was run.

## How this file was made

- It builds on the review `board/reviews/b0-duet-survey.md` (B0); facts B0 marked CONFIRMED are cited as "B0 row N".
- Sources opened for this file, read on 2026-12-17:
  - The preprint's PDF, converted to text with `pdftotext`:
    <https://www.microsoft.com/en-us/research/wp-content/uploads/2026/10/CompactionBench_preprint.pdf>
    (SHA-256 of the file read: `58a3d5c6e0e817f59d7345973dba8fb3b7abe0819e2f66b0be3667cb445029b5`).
  - OpenClaude's `LICENSE` and `README.md` at commit `2fb88b8f9820f2cb2a3fc3389091feb118ca4e78` (2026-12-16) of
    <https://github.com/Gitlawb/openclaude>.
- **GUESS:** marks an inference, with its reason.

## Where the method is described

- "Benchmarking Long-Horizon Agent Context Compaction with CompactionBench", a preprint on Preprints.org, DOI
  10.20944/preprints202611.0780.v1, by authors at Microsoft and UIUC (B0 row 113). Microsoft Research page:
  <https://microsoft.com/en-us/research/publication/benchmarking-long-horizon-agent-context-compaction-with-compactionbench>.
- In the PDF: §3.2 (how the tasks are built), §5.1 (setup), Table 3 (results and cost), Appendix A (task source,
  construction, harness and evaluation) and Table 6 (the task inventory).

## The method in short

- **Tasks are software releases, fed as successive requests.** "We decompose a repository's release history into
  changelog features and concatenate them semantically: each turn introduces a predetermined feature that extends
  the codebase produced by previous turns." The requests are fixed: "follow-up requests in the task sequence must be
  fixed in advance rather than generated from an individual agent trajectory, ensuring consistent workloads across
  benchmark evaluations." (§3.2)
- **Source and size.** "COMPACTIONBENCH instantiates the construction in Section 3.2 using release-evolution tasks
  from SWE-EVO … The main evaluation in Table 3 uses eight release transitions across four repositories, containing
  315 changelog items (Table 6). A release transition is one evaluated task; its items are successive requests
  within that task." (Appendix A) The four repositories in Table 6 are Conan, Dask, DVC and Pydantic.
- **Order of the requests.** "We split each task's changelog into bullet-level requirements, retaining multi-line
  descriptions. Requirements with an identifiable pull-request number are ordered by ascending number; remaining
  requirements follow in their original order. … The first request specifies the repository and release goal. Later
  requests introduce new requirements for the agent to implement without regressing existing ones." (Appendix A)
- **One persistent session, checkpointed.** The adapter "supplies successive changelog requirements, resumes the same
  OpenClaude session, and checkpoints the accumulated source changes after each request. The working tree and
  conversation state therefore persist throughout a release task, with context management performed by the
  compaction policy under evaluation." (Appendix A)
- **A leak they found and closed.** "We also observed agents cheating in the original SWE-EVO setup by reading Git
  history and tag references to retrieve target-release code instead of implementing the requested changes. We
  therefore rebuild the generation images with repository history and release references stripped … Evaluation
  excludes agent-generated changes to tests and scores the resulting source patch." (Appendix A)
- **Score.** "We evaluate the final cumulative source patch using repository tests, we average the accuracy across
  tasks weighted over the number of tests." (Appendix A) The per-request checkpoints are kept, but the paper
  describes no per-request score (B0 row 116).
- **The variable is the compaction policy.** "We use a popular 400K-token context capacity and 128k output capacity.
  We follow the triggering rule used by Codex and other harnesses, with compaction triggered at (400K − 128K) × ρ,
  where ρ is the trigger ratio." H is 90 % and L is 50 %; each summary is capped at 20K tokens (§5.1; B0 row 115).
- **Repeats and metrics.** "We use COMPACTIONBENCH tasks for the main experiment and report averages over tasks
  across five repeated trials. We focus on three end-to-end metrics: (M1) task accuracy, (M2) total token cost, and
  (M3) task completion time. We additionally report token usage, caching, context pressure, and compaction events."
  (§5.1)
- **Scale, from Table 3** ("Avg. across tasks & trials", one model, GPT-5.6 Sol), over the seven policies compared:
  - total input tokens per task 20.9M to 34.0M, of which cached 20.4M to 33.5M; output tokens 47K to 55K;
  - task completion time 25.6 to 33.2 minutes;
  - compactions per trial 0.95 to 3.35, at most 9 in a trial;
  - task accuracy 69.29 % to 77.95 %.
  The table also gives costs in currency; they are left out here, since this benchmark counts tokens.

## What the ATRIO benchmark could borrow (facts, not decisions)

1. **Release-to-requests task construction**: a release's changelog cut into bullet-level requests, ordered by
   pull-request number, fed one at a time into one working tree. Every request is fixed before any run, so every arm
   gets the same sequence.
2. **History stripping**: rebuild each task repository without git history or release tags. The paper saw agents
   copy the target release from them. The consult names the same rule for every ATRIO task repository (part 1,
   "Leaks").
3. **Score the final source patch with the repository's tests, weighted by test count, and exclude the agent's own
   changes to tests.**
4. **Checkpoint the source after each request.** The paper does not score the checkpoints. They could be scored
   later with the same tests, to see when a regression came in (a use the paper does not make).
5. **Report compaction events with the outcome**: compactions per trial, their maximum, and the tokens and time
   around them. This matches the consult's "Persistence" measure (part 4), which reads each compaction from the
   transcripts.
6. **Five repeats per configuration**, averaged over tasks and trials.
7. **A size reference**: 20.9M to 34.0M input tokens and 25.6 to 33.2 minutes per task, with one model and one
   harness (Table 3). **GUESS:** an ATRIO run on a task of this kind uses more, since three roles and their
   sub-agents each hold a context. Reason: the consult's cost model (part 6). Only the smoke run measures it.
8. **What does not carry over:** the compaction policy is the paper's variable, inside one fixed agent loop. In the
   ATRIO benchmark, compaction is Claude Code's own, and ATRIO's hand-over re-boots a role from its state file. The
   consult (part 2) says the task construction and the score after compaction are the parts to borrow.

## Licence position

- **No code or data released.** The Microsoft Research page links no code, dataset or download (B0 row 2). The PDF
  was searched for "open-source", "release" statements, "available" and "GitHub" links: it names no release of its
  own code or tasks. The tasks can only be rebuilt from SWE-EVO's public material by following the method.
- **The preprint's own licence was not read.** What would answer it: the Preprints.org record for the DOI above.
- **OpenClaude, the harness the paper used, must not be reused.** Its `LICENSE` at `2fb88b8` begins: "This repository
  contains code derived from Anthropic's Claude Code CLI. The original Claude Code source is proprietary software:
  Copyright (c) Anthropic PBC. All rights reserved." It offers only the contributors' modifications under MIT, "where
  legally permissible", and ends: "The underlying derived code remains subject to Anthropic's copyright. This project
  does not have Anthropic's authorization to distribute their proprietary source. Users and contributors should
  evaluate their own legal position." (B0 row 118)
  - Its README, at the same commit, says: "OpenClaude is an independent community project and is not affiliated
    with, endorsed by, or sponsored by Anthropic." So the survey's "not affiliated" wording is in the README, not in
    the LICENSE.
  - The README's badge reads "license-MIT", which the LICENSE text does not bear out for the derived code.
- **Pier** (the container framework the paper used) was not looked up; nothing of it is to be reused.
- **SWE-EVO**, the source of the tasks: its code repository is MIT with the SWE-bench copyright line, and its Hugging
  Face data card carries conflicting licence statements (Apache-2.0 in the metadata, MIT in the text) (B0 rows 93 and
  94). A rebuild from SWE-EVO's tasks inherits that open question.
