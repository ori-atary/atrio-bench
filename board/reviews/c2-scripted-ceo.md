# Review: C2, the scripted CEO's record format (draft)

- **Branch:** `issue/c2-scripted-ceo`, against `main`
- **Head read:** `0a2d719` (one commit, two files: `method/scripted-ceo-records-draft.md`, 264 lines;
  `method/scripted-ceo-records.schema.json`, 126 lines)
- **Date:** 2026-12-17
- **Reviewer:** a fresh AI reviewer agent, spawned for this head; it changed nothing on the branch
- **Verdict:** PASS-WITH-MINORS

## Findings

Line numbers are those of the two files at `0a2d719`. None is BLOCKING.

1. **MINOR, draft line 89.** The quote "up to 3 specific technical points" is attributed to §III-E. Those words are in
   Appendix H (rule 7, "Rate Limiting Mechanism"). §III-E says "Each reply addresses at most three matched technical
   points" and "a budget of 16 queries". Either cite Appendix H for the quote, or quote §III-E's own words.
2. **MINOR, draft lines 127 to 129.** The quotation from consult part 3 drops "(part 5)" after "scripted CEO" with no
   mark of the cut. Add "[...]" or keep the words.
3. **MINOR, draft lines 12 to 14, 35, 53 and 55.** The source list names §III-E, §III-F, §IV-C4, §IV-C5 and
   Appendix H. The body also cites §III-C (line 35, checked: correct) and quotes Appendix C (lines 53 and 55, "constraint_id"
   and "at least three semantically equivalent trigger_keywords", which are in Appendix C, "Prompts for Fuzzy L1/L2 PRD
   Construction"). Lines 53 and 55 say only "ICAE-Bench Appendix"; name Appendix C and add §III-C and Appendix C to the
   list. §IV-C5 is listed but never cited. The link on line 13 is unversioned (`/html/2607.21217`) while the text
   says v1; pin it (`/html/2607.21217v1`).
4. **MINOR, draft line 98.** "its rules are ICAE-Bench Appendix H's, in this draft's words" says more than is true.
   The prompt keeps rules 1, 2 and 5 (grounding, exact match, strict fallback) and leaves out the persona and rules 3, 4, 6
   and 7. It also returns ids, which is this draft's own proposal (line 85), not Appendix H's form. Say the rules are
   drawn from Appendix H. Say which are left out and why. Rule 6 ("Defensive Questioning Reward") is rightly left out
   for fairness. Say that the prompt is written for the ids proposal.
5. **MINOR, draft lines 75 to 77 and 173 to 176.** The GUESS that a `cares` item can be quoted creates questions that
   none of part 4's three counts covers. A question that matches only a `C` id is not "asked when a planted decision
   was due", and it does not earn the fallback. It is in the per-question log (`matched`) but falls outside every
   count. State how such questions are reported (for example, a fourth count shown apart) or list it as open.
6. **MINOR, draft lines 239 to 264 (open values).** Line 15 promises that every gap is listed there with its setter,
   but three are missing. (a) The GUESS on line 64 that `request` is the task text every arm receives. For tasks from
   the existing benchmarks this replaces the benchmark's own issue text, which affects comparison with published
   scores. (b) The GUESS on line 76 that `cares` items can be quoted. (c) Whether the user agent is stateless (a
   fresh call per question, as line 107 implies) or one session that keeps the run's history. The second choice would
   let a history that differs by arm change the matching. That makes it a fairness value and needs an owner.
7. **MINOR, draft line 151 against line 259.** The log field is named `records_sha256`, while the hash algorithm is
   an open value for the bench TL. Use a neutral name (`records_hash`, with the algorithm recorded) or note that the name
   follows the open value.
8. **MINOR, draft lines 47 to 49 against schema line 31.** The schema requires `provenance.written_on`, but the
   draft's field table has no row for it. Add the row.
9. **MINOR, schema line 3 and draft line 53.** The `$id` is not a URL that resolves
   (`.../atrio-bench/method/...` has no `blob/<ref>`). An `$id` need not resolve, but a public reader will try it. Line 53
   says decision ids are unique in the file, and the schema cannot enforce that. Say so in the `id` description, or
   leave the check to the driver.

## What was checked

- **Faithful to the consult** (ATRIO `docs/consults/atrio-20261217-2.md` at `09cdeb1`, parts 1, 3, 4, 5, 7, "Who
  decides what", "Not answered here"). The who-writes, checks, freezes and publishes table (lines 27 to 33) matches
  part 5 and part 4's "fixed before the first run". The per-task fields each name a source, and those I traced hold.
  Inferences are marked GUESS (lines 64, 76, 134, 178), and the worker's proposals are marked as proposals (lines 85
  and 121). I found no invented rule stated as the consult's. Not verified: "accepted by the CEO on 2026-12-17"
  (line 9), which is outside the sources given.
- **Fallback wording.** Draft lines 59 and 224 and schema line 123 read "the script does not say; decide, and record
  it as your guess". That is part 5's wording exactly, checked by string comparison.
- **ICAE-Bench quotes,** checked word for word against the paper's HTML (arXiv 2607.21217v1), fetched and reduced to
  text. Verbatim and in the cited section: line 35 (§III-C), line 72 (§III-E), line 74 (Appendix H rule 2), lines 81
  and 83 (§III-E), line 95 (§IV-C4; Table XI shows the scores changing with the user agent's model), and lines 182 and 183 (§III-F; the
  formula's math alt-text is `|H|/|C|`). Line 56's `oracle_response` and line 79's "Strict Fallback" are in
  Appendix H. Line 89 is finding 1, and lines 53 and 55 are finding 3. The 16-query default and the cap of three are
  true of the paper. The research report at atrio-bench `ccf5eb7:research/icae-bench.md` was read only to find the
  paper.
- **Fairness.** Every arm asks through its final text and is resumed with the reply (lines 127 to 136), and the
  prompt treats every message the same, with nothing that names or favours an arm. The user agent gets the records
  without `check` fields (line 82), the arm gets only the reply (line 83), and checks live with the hidden tests, never
  in the task repository (lines 61 and 62). Appendix H's reward rule is not carried over. The remaining risks to
  fairness are listed as open with an owner: batched questions (no cap and no budget yet), how a question is told from
  a finished turn, and the ATRIO-only `/atrio` start records. Finding 6(c) adds one more.
- **Abstention.** Each of part 4's three counts can be read from the two log tables. Asked-when-due comes from
  `asked`. Decided alone and its rightness come from `decided_alone` and `guess_right` against the hidden check.
  Asked-when-nothing-planted is the sum of `unmatched_questions`. The worked example's tally (line 236) agrees with
  its own log. One gap is finding 5.
- **Example and schema.** The example is headed "ILLUSTRATION ONLY", and lines 187 and 188 say that every value,
  the log included, is invented. Both files parse as JSON (Python's standard `json` module). No JSON Schema validator
  was installed, so the example was checked against the schema by a short standard-library script. It checked every
  `required`, `additionalProperties: false`, `const`, `enum`, `pattern` and `minItems` in the schema, and the date
  shape, and found no error.
- **Open values.** Each listed value has an owner that fits "Who decides what": the CEO at gate 3 on the CTO's
  recommendation, the bench TL for the driver's mechanics, the CTO for leak checks. The gaps are finding 6.
- **Public-repository hygiene.** The diff holds no personal data, machine paths or secrets. The only names are the
  public repositories' owner in URLs. `git diff --check` is clean. The commit message explains what changed and why
  for an outside reader, and says that nothing is frozen and nothing is a result.

## Minors folded (the bench TL, 2026-12-17)

All nine minors were folded at `5df60db` by a fresh agent; the TL read the diff `0a2d719..5df60db`. The example was
re-checked by a standard-library script: it parses, fits the schema and has unique ids. Minor 5 is answered by a
proposal, marked as such in the draft (a question that matches only a `cares` item is counted apart), for the CEO to
settle at gate 3. Merged on this verdict.
