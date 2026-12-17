# Review: C1, the draft pre-registration

- **Branch:** `issue/c1-preregistration`, against `main`
- **Head read:** `e1a9186` (one commit, one file: `method/preregistration-draft.md`, 159 lines)
- **Date:** 2026-12-17
- **Reviewer:** a fresh AI reviewer agent, spawned for this head; it changed nothing on the branch
- **Verdict:** PASS-WITH-MINORS

## Findings

Line numbers are those of `method/preregistration-draft.md` at `e1a9186`. None is BLOCKING.

1. **MINOR, line 113.** "**GUESS:** none is given for the safety stop's value" is not a guess. It says that no
   value exists yet. The GUESS marker is meant for guessed numbers (line 10), so this line should be plain text, for
   example "No value is given; it is set from the smoke run's measured cost per task."
2. **MINOR, line 149.** The scripted CEO's records are listed as "Not named in the sources". The consult names their
   setters in part 5: a fresh session that has not read ATRIO's skills writes them from the task's hidden requirements,
   the CTO reviews them for leaks, and they are then frozen and hashed. "Who decides what" also gives the CTO "the
   review of the scripted records for leaks". Part 4 fixes the timing: "fixed before the first run". The row should say
   so.
3. **MINOR, line 156, second half.** "How a run that reaches it is scored is not stated" goes too far. Part 4 reads
   the outcome "on the final `main` after the stop", and that covers any stop. The real gap is narrower: the sources do
   not say whether a run that hits the safety stop is reported apart, or how its tokens enter the ATRIO arm's mean,
   which the equal-cost reading retries up to. Restate the gap that way.
4. **MINOR, lines 107 to 113 and 136 to 151.** The stop rule per run is only half stated. Part 3 stops a run at the
   first of three things: the CTO records the task accepted, the token ceiling (now the safety stop), or a wall-clock
   limit. A print-mode dollar cap serves only as a backstop, reported in tokens. The draft keeps only the safety stop.
   It does not mention the wall-clock limit, and the open-values table has no row for its value or for who sets it.
   The sources also do not say what ends a run on the two single arms. That belongs in the gaps list, not left
   unsaid.
5. **MINOR, lines 36 to 37 and 140.** "The tag is named at the smoke run" is credited to decision 6 and the brief, but
   decision 6 does not say it. It comes from the consult, part 5, which also says the tag "does not change until the
   main run ends" and that "a fault the pilot finds in ATRIO is fixed in a new tag, and the pilot runs again on it".
   That exception is a pre-registered event, so the draft should carry it with its source.
6. **MINOR, lines 12 to 17.** The Sources list says the draft draws on the consult's parts 1, 4 and 6 and its Forward
   lines. The draft also cites "The answer" (lines 31, 52, 53), part 3 (line 112), "Not answered here" (lines 150 and
   151) and the brief `atrio-20261217-9` (lines 9 and 140). The list should name all of them. The brief is the only
   source for the hash-and-amend rule on lines 8 and 9.
7. **MINOR, line 31.** The ATRIO arm is described as "The roles (CTO, TL), a worker and a reviewer". Part 1 speaks of
   "three windows, a worker and a reviewer", and part 6's "CTO, TL, worker, reviewer" is the description behind a
   cost guess, not a definition of the arm. Naming two roles reads as a closed list. Define the arm by what the frozen
   tag's adoption sets up, or match part 1.
8. **MINOR, lines 145 and 157 to 158.** The "Who sets it" cell on line 145 names a method ("Measured from the pilot's
   variance"), not a setter. Gap 3 (lines 157 and 158) leaves out the link that makes it matter. The 10-point
   smallest-effect guess rests on paired results on 100 tasks (part 1), but the equal-cost reading, now the main
   comparison, was sized at 30 tasks (part 6). The guess and the main comparison therefore do not yet describe the
   same run.

## The four gaps the draft names (lines 153 to 159)

- **The smallest effect: frozen at gate 3, measured by the pilot. Real.** Part 6, gate 3 ("After the smoke run"),
  says: "The pre-registration is frozen then: the smallest effect, the null result, the cost ceiling (part 1)". Part 1
  calls the 10-point figure "a rough guess, to be replaced by the pilot's measured variance". The pilot runs between
  gate 3 and gate 4 ("After the pilot"). "Not answered here" repeats that "the pilot measures the variance it rests
  on". The consult never says how a value frozen at gate 3 can then be replaced by a measurement made after it. The
  null result's first clause depends on "the stated smallest effect", so the null result is not fully fixed at gate 3
  either. The gap is real, and the draft is right to list it rather than settle it. The draft is also consistent: line
  6 freezes it at gate 3, and line 145 sets it after the pilot, which shows the same tension.
- **The safety stop's setter. Real.** The decision's forward lines say "set far above measured normal use" and "after
  the smoke run", and the consult's forward line says the same, but neither names who sets it. Its scoring half is
  narrower than stated (finding 3).
- **The meaning of "best attempt", and the reach of the equal-cost reading. Real.** Part 1 says only "its best attempt
  counts". Part 6 sizes the equal-cost reading at 30 tasks, at a time when it was one of two readings. The forward
  line makes it the main one and does not re-size it.
- **How the hash is taken and where it is recorded. Real.** The consult hashes the scripted CEO's records, not the
  pre-registration. The hash rule comes from the brief, which this review did not have to read.

## What was checked

- **Tracing.** Every rule and number was traced to the consult `atrio-20261217-2` at `09cdeb1` (whole file), the
  decision `2026-12-17-benchmark-design-accepted.md` at `09cdeb1` and its two forward lines, and
  `board/proposals/b0-design-proposals.md` on `main`, "The CTO's answers". Each one traces, apart from the citations
  in findings 5 and 6. Nothing is invented. Every guessed number (lines 86, 104 and 131) is marked GUESS and says what
  replaces it.
- **The null result (lines 93 to 100), word by word against part 1.** Both clauses and the check-benchmarks clause
  match the consult's words exactly. The consult's parenthetical starting guess for the ceiling ("3 times the third
  arm's") is moved, correctly marked, to the cost ceiling section (line 105).
- **The measures table (lines 63 to 70) against part 4.** Outcome, regressions, review value (caught and escaped),
  persistence, cost and abstention match in substance. Only short qualifiers are left out. The headline, "tokens per
  solved task", matches part 4.
- **The forward lines.** The equal-cost reading is the main comparison (lines 74 to 77). The equal ceiling appears
  only as dropped (line 76) or replaced by the safety stop (line 111), and never as a reading. There is no tight cap,
  and the same rule holds for every arm (lines 109 and 110). Decision 8 stands as written: the pilot's and the main
  run's sizes are the CEO's (lines 134, 144 and 147).
- **Benchmarks and roles (lines 48 to 56).** These match decision 3 and the CTO's answers P1 to P3. The check
  benchmarks match parts 1 and 6.
- **Status, one tier, the arms, leaks and Linux.** These match part 1 and decisions 1, 2 and 4. The gate 3 freeze
  matches part 6.
- **No result is stated.** Line 5 says that no run has happened. The only figures quoted are third-party findings,
  each credited (line 89), and cost guesses, each marked.
- **Public-repository hygiene.** The draft contains no personal data, no machine paths and no secrets. The paths it
  gives are repository-relative. The commit message says what changed and why, for an outside reader, and closes with
  the attribution line.

## Minors folded (the bench TL, 2026-12-17)

All eight minors were folded at `5c08cc3` by a fresh agent; the TL read the diff `e1a9186..5c08cc3`. It also lists one
more gap the review raised: what ends a single-arm run. The gap this draft names between gate 3 and the pilot (the
smallest effect frozen at gate 3, measured by the pilot after it) is real, as this review found, and goes to the CTO
at the checkpoint. Merged on this verdict.
