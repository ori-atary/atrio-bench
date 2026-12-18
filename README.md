# atrio-bench

This repository is the benchmark of the [ATRIO standard](https://github.com/ori-atary/atrio). ATRIO is a standard
for running Claude Code as a small organisation of role sessions (a CTO, a Team lead, an Architect) with workers and
reviewers. This repository will hold the benchmark's harness, its method and, later, its results. It is built in the
open.

## Status

This is work in progress. **Nothing in this repository is a result yet.**

## What is here today

- `research/benchmarks.md`: a survey of candidate benchmarks, written by an AI assistant. It was reviewed claim by
  claim; the review's record is `board/reviews/b0-duet-survey.md`, and what it found is to be corrected in the open, in
  this repository's history.
- `board/`: the bench Team lead's working records: its state file now, and lane files and review records as the
  work runs.

## How the work is done

The board's own records are committed to `main` directly. Every other change is built on its own branch and is
merged into `main` only after a fresh reviewer has passed it. This is the repository's own working rule, not a
setting GitHub enforces; each reviewer's verdict is recorded under `board/reviews/`. The survey above was committed
before this rule applied, which is why it was reviewed afterwards (`board/reviews/b0-duet-survey.md`). Errors will be
corrected in commits that say what was wrong.

## Licence

Apache License 2.0. See [`LICENSE`](LICENSE).
