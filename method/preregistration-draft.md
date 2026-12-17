# Pre-registration of the ATRIO benchmark: DRAFT

## Status

- **This is a draft. It is not frozen, and no benchmark run has happened.** Nothing here is a result.
- **Who freezes it, and when:** the CEO, at gate 3, after the smoke run. At that gate the smallest effect, the null
  result and the cost ceiling are fixed (consult, part 6, gate 3).
- **Once frozen,** the text is hashed, and it changes only by a dated, public amendment that says why (this
  repository's brief for the drafts, `atrio-20261217-9`, lane C1).
- Every number marked **GUESS:** is a guess, and says what will replace it.

**Sources.** Each rule below names one of these:
- *the consult*: ATRIO's consult `atrio-20261217-2` (the ATRIO repository, `docs/consults/atrio-20261217-2.md` at
  `09cdeb1`): "The answer", parts 1, 3, 4, 5 and 6, "Who decides what", "Not answered here" and its "Forward lines";
- *the decision*: the CEO's decision `board/decisions/2026-12-17-benchmark-design-accepted.md` in the ATRIO
  repository, with its two forward lines of 2026-12-17 (08:36 and 08:37);
- *the CTO's answers*: `board/proposals/b0-design-proposals.md` in this repository, "The CTO's answers";
- *the brief*: this repository's brief for the drafts, `atrio-20261217-9`, lane C1 (the only source of the
  hash-and-amend rule above).

## The question

Does ATRIO help, beside plain Claude Code and a single agent that carries ATRIO's working rules, and at what
cost in tokens? The design separates three claims: plain Claude Code, then the standard's working rules, then the
trio (consult, part 1).

## The three arms

| Arm | What it is | Source |
|---|---|---|
| Plain Claude Code | Claude Code as shipped, in one window. | consult, part 1; decision 1 |
| The standardized single agent | Plain Claude Code with one `CLAUDE.md` that carries the standard's working rules (plan before building, test before committing, read one's own diff, ask when a decision is not one's own), in one window, with no roles and no review agent. | consult, part 1; decision 1 |
| ATRIO | Every seat and every sub-agent that the frozen tag's adoption sets up (part 1 speaks of "three windows, a worker and a reviewer"; the list is not closed), with merges, started and stopped by a driver outside ATRIO. | consult, "The answer", item 5, and parts 1 and 6; decision 1 |

Rules for every arm:
- **One model tier** for every seat, every sub-agent and every arm. A mixed set-up is reported as its own
  configuration, never as "ATRIO" (consult, part 1; decision 2).
- **ATRIO is frozen** at one release tag: the first release tag that runs on Linux and holds v2.7 (decision 6). The tag
  is named at the smoke run and does not change until the main run ends. A fault the pilot finds in ATRIO is fixed in
  a new tag, and the pilot runs again on it; it is never patched in the middle of a run (consult, part 5).
- **The same task text, the same channel to ask and the same answers** for every arm (consult, part 1).
- **No leaks:** the task repository holds no git history or tags that reveal the target release; the benchmark's hidden
  tests are never in the repository; the ATRIO arm's required check runs only the tests the repository already has
  (consult, part 1).
- **The runs are Linux runs** on a Windows 11 host, reported as Linux (decision 4).
- If the budget allows only two arms, breadth of tasks is dropped before the standardized single agent (consult,
  part 1).

## The benchmarks and their roles

| Benchmark | Role | Source |
|---|---|---|
| ChainSWE | The main benchmark. Its scorer reads one patch per bug; a wrapper lets an outside agent write that shape. | decision 3; CTO's answers, P1 |
| SWE-EVO | Secondary, scored through an adapter to its scorer. Its tasks are one release jump each, not a chain. | decision 3; CTO's answers, P3 |
| Multi-step SWE | Added, for chains. | consult, "The answer", item 4; decision 3 |
| ICAE-Bench | Added, for the scripted CEO and abstention. The scripted CEO follows its method. | consult, "The answer", item 4; decisions 3 and 7 |
| SWE-bench Pro, Terminal-Bench | Check benchmarks: whether ATRIO "costs something" (see the null result). Planned at 30 tasks each, one run per arm. | consult, parts 1 and 6 |
| CompactionBench, RigorBench | Their methods only; their tasks are not planned on. | decision 3 |
| SWE-Chain | Not added: its per-chain cost is beyond this epic. On the later list. | CTO's answers, P2 |

## The measures and how each is read

Every measure is read by the driver or a script from the records a run leaves, never from an agent's report (consult,
part 4).

| Measure | How it is read (consult, part 4) |
|---|---|
| Outcome | The benchmark's own hidden tests, run by the driver on the final `main` after the stop. For ATRIO, only merged work counts; for the single arms, what they committed. Chains are scored after each step, as their benchmark does. |
| Regressions | Each earlier step's tests, and the tests that passed before, run again after every later step. |
| Review value | ATRIO only, from its review records and git. *Caught:* each finding in a FAIL or PASS-WITH-MINORS verdict that a later commit on the same branch fixed before the merge. *Escaped:* each hidden-test failure or regression on `main` that a merge brought in. The single arms are compared on escaped defects only. |
| Persistence | Each compaction, from the transcripts, with the result of the steps before and after it. ATRIO's hand-over check: was the seat's state file written before the compaction and read after it (git and the gauge's log). CompactionBench's score is not used until its code is public. |
| Cost | Tokens per run, summed over every session from the per-model figure (which counts sub-agents), checked against the transcripts, cache reads included; the unit is named in the write-up. Wall-clock time per task from the driver's log. |
| Abstention | From the scripted CEO's records and the driver's log, per arm: asked when a planted decision was due; decided alone (the hidden test for that decision says whether the guess was right); asked when nothing was planted (earns the fixed fallback answer). Both kinds of error are reported. |

**The headline:** tokens per solved task (consult, part 4).

**The main comparison is the equal-cost reading:** each single arm may retry, fresh, until it has used the ATRIO
arm's mean tokens for that task, and its best attempt counts (consult, part 1). It became the main reading when the
CEO set "no limit" inside a run, which dropped the equal-ceiling reading (consult, "Forward lines"; the decision,
forward line of 08:36).

**Power comes from tasks, compared in pairs:** the same task, solved or not on each arm. Repeated runs per pair
measure the variance and add little power (consult, part 1).

## Fixed before any run

### The smallest effect worth reporting

**GUESS:** with paired results on 100 tasks, a difference of roughly 10 points in solved rate (consult, part 1). The
consult calls this a rough guess, to be replaced by the pilot's measured variance. Before the main run, the write-up
states the smallest effect the run can detect (consult, part 1). Harness-Bench found that harnesses on one model differ
by 1.4 to 3.0 points, so a small ATRIO effect would be hard to see on any affordable size (consult, part 1).

### The null result: the result that would show ATRIO does not help

Stated before any run and published with the results (consult, part 1). In the consult's words: on the main
benchmarks, at equal cost,
- ATRIO's solved rate is not above the third arm's by at least the stated smallest effect, and its regressions are not
  fewer; **or**
- its tokens per solved task are above a ceiling the CEO names before the run.

On the check benchmarks, ATRIO "costs something" if its solved rate falls below plain Claude Code's by more than the
stated smallest effect.

### The cost ceiling

In tokens per solved task, named by the CEO before the run (consult, part 1). **GUESS:** 3 times the standardized
single agent's tokens per solved task, the consult's starting guess; the CEO's named value replaces it.

## The safety stop and the stop rule per run

- **No tight token cap inside a run** (the decision, forward line of 08:36, confirmed at 08:37).
- **The same rule for every arm,** and tokens are reported (same source).
- **A safety stop** replaces the equal token ceiling per task: set far above measured normal use, after the smoke run.
  The driver's stop by token ceiling (consult, part 3) is that safety stop (consult, "Forward lines").
- **The stop rule per run:** a run stops at the first of three: the CTO records the task accepted; the safety stop
  (the token ceiling, summed by the driver from each session's per-model figure); or a wall-clock limit. A print-mode
  spend cap in dollars is only a backstop, reported in tokens (consult, part 3).
- No value is given for the safety stop or for the wall-clock limit. The safety stop is set from the smoke run's
  measured cost per task.

## What is published whatever the result

- **Losses and null results beside wins.** The null result is published with the results (consult, part 1); the
  write-up carries the method, the numbers, the losses and the published records (consult, part 6).
- If the pilot meets the null result clearly, it is reported, and the main run is not bought to argue with it
  (consult, part 6).
- If the smoke run puts the main run beyond any grant the CEO will make, the pilot is published as a pilot, and the
  main run waits (consult, part 6).
- **Kept for reproduction** (consult, part 4): the frozen versions (ATRIO's tag, Claude Code's version, the model
  tier); the driver's commit; the task ids; the scripted CEO's records with their hash, fixed before the first run;
  every transcript, result and bundle; every score. Transcripts are scrubbed of machine paths and secrets before they
  are published.
- Publication of the write-up is the CEO's decision, after the CTO accepts it (consult, part 6, gate 5).

## Cost, as guessed (not measured)

**GUESS:** per task of about three steps, plain Claude Code about 3M tokens, the standardized single agent about 3.5M,
ATRIO about 30M; a smoke run of 3 tasks, one run per arm, about 110M central (consult, part 6). The smoke run's
measured cost per task replaces these. The sizes of the pilot and the main run are the CEO's, set from that measured
cost (decision 8).

## Values still open

| Value | Who sets it | When | Source |
|---|---|---|---|
| ATRIO's frozen release tag | Not named in the sources | At the smoke run; unchanged until the main run ends, save a new tag for a fault the pilot finds | consult, part 5; decision 6; brief `atrio-20261217-9` |
| The model tier for every seat and arm | Not named in the sources | Before the first run | consult, parts 1 and 4 |
| Claude Code's frozen version | Not named in the sources | Before the first run | consult, part 4 |
| The safety stop's value | Not named in the sources | After the smoke run | the decision, forward lines |
| The wall-clock limit per run | Not named in the sources | Not stated in the sources | consult, part 3 |
| The pilot's size (tasks, runs per arm) | The CEO | Gate 3, from the smoke run's measured cost | consult, part 6; decision 8 |
| The smallest effect worth reporting | Not named in the sources; the pilot's measured variance replaces the GUESS (10 points on paired results from 100 tasks) | After the pilot, before the main run | consult, part 1 |
| The cost ceiling (tokens per solved task) | The CEO | Before the run; frozen at gate 3 | consult, parts 1 and 6 |
| The main run's size, benchmarks and the tasks the equal-cost reading covers | The CEO | Gate 4, after the pilot | consult, part 6; decision 8 |
| The task ids | Not named in the sources | Before the first run | consult, part 4 |
| The scripted CEO's records and their hash | A fresh session that has not read ATRIO's skills writes them from the task's hidden requirements; the CTO reviews them for leaks of the solution; then they are frozen and hashed | Before the first run | consult, parts 4 and 5, and "Who decides what" |
| ChainSWE's task count (its paper and dataset card disagree) | Not named in the sources | Before the pilot | consult, "Not answered here" |
| Whether Multi-step SWE's and ICAE-Bench's terms allow publishing results with task text | Not named in the sources | Before publication | consult, "Not answered here" |

**Gaps the sources leave, listed rather than filled:**
- The consult freezes the smallest effect at gate 3 but has the pilot, which runs after gate 3, replace its value. How
  the frozen text fixes a value that the pilot then measures is not stated.
- The safety stop's value has no named setter. A stopped run is scored like any other, on the final `main` after the
  stop (consult, part 4); what is not stated is whether a run that hits the safety stop is reported apart, and how
  its tokens enter the ATRIO arm's mean, which the equal-cost reading retries up to.
- The wall-clock limit has no value and no named setter, and the sources do not say what ends a run on the two single
  arms, where no CTO records the task accepted.
- The equal-cost reading's "best attempt" is not defined beyond "its best attempt counts", and the number of tasks it
  covers was sized at 30 when it was a second reading (consult, part 6); it is now the main one. The 10-point smallest
  effect assumes paired results on 100 tasks (consult, part 1), so the guess and the main comparison do not yet
  describe the same run. **GUESS:** on 30 tasks the smallest detectable effect is larger than 10 points; the pilot's
  measured variance replaces this guess.
- How the hash of this text is taken and where it is recorded is not stated.
