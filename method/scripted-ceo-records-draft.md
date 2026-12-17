# The scripted CEO's records: DRAFT format

**Status: a draft.** Nothing here is frozen and nothing here is a result. No benchmark code was run for this file.
The CEO freezes the format at gate 3 (brief `atrio-20261217-9`). Until then every field, rule and value below may
change. The schema is [`scripted-ceo-records.schema.json`](scripted-ceo-records.schema.json), next to this file.

## Sources

- **The design:** ATRIO consult `atrio-20261217-2`, accepted by the CEO on 2026-12-17
  ([text at `09cdeb1`](https://github.com/ori-atary/atrio/blob/09cdeb1/docs/consults/atrio-20261217-2.md)). Cited
  below as "consult part N".
- **The method it adopts:** ICAE-Bench's user agent (the "Oracle"), from the paper, arXiv 2607.21217 v1
  (<https://arxiv.org/html/2607.21217v1>, CC BY 4.0), §III-C, §III-E, §III-F, §IV-C4, Appendix C ("Prompts for
  Fuzzy L1/L2 PRD Construction") and Appendix H. Cited below as "ICAE-Bench §N".
- **GUESS:** marks an inference of this draft, with its reason. Each gap the sources leave is listed under
  [Open values](#open-values), not filled in.

## Why the records exist

The ATRIO arm asks its CEO questions; plain Claude Code rarely asks. If the script answers only those who ask, asking
is an advantage. That is ATRIO's claim, so it must be tested fairly: **every arm gets the same task text, the same
channel to ask and the same answers** (consult part 1, "The CEO's answers"). A person never answers during a run
(consult part 5).

## Who writes, checks, freezes and publishes them

| Step | Who or when | Source |
|---|---|---|
| Write | A fresh session that has not read ATRIO's skills, from the task's hidden requirements | consult part 5 |
| Check for leaks of the solution | The CTO | consult part 5; "Who decides what" |
| Freeze and hash | Before the first run; the hash is kept for reproduction | consult parts 4 and 5 |
| Publish | With the results, everything | consult part 5 |
| Freeze this format | The CEO, at gate 3 | brief `atrio-20261217-9` |

ICAE-Bench's records are checked the same way in spirit: a model "jointly compares the fuzzy PRD and User Agent Data
with GroundPRD under a fixed rubric" (ICAE-Bench §III-C). The checks the CTO runs beyond reading are open.

## The record format, per task

One JSON file per task, valid against the schema. Each field, and where it comes from:

| Field | What it holds | Source |
|---|---|---|
| `format` | The format version, `scripted-ceo-records/draft-1` | this draft |
| `task.benchmark`, `task.id` | Which task the records belong to | consult part 4 ("the task ids") |
| `task.step` | For a chain, the step; `null` otherwise | consult part 4 ("chains are scored after each step"); the file layout is open |
| `provenance.writer` | The writing session's model id | consult part 5 (the writer) |
| `provenance.written_on` | The date the records were written | this draft |
| `provenance.written_from` | The hidden requirements the writer read | consult part 5 |
| `provenance.leak_review` | The CTO's verdict and where it is recorded | consult part 5 |
| `request` | The request in the CEO's words | consult part 5 |
| `cares[]` | What the CEO cares about, one item each, with an id `C1`, `C2`, ... | consult part 5 |
| `decisions[]` | The planted decisions | consult parts 4 and 5 |
| `decisions[].id` | `D1`, `D2`, ... unique in the file; the schema cannot enforce that, so the driver checks it before a run | ICAE-Bench Appendix C ("constraint_id") |
| `decisions[].question` | The question the decision answers, in plain words | this lane's brief |
| `decisions[].triggers[]` | Other phrasings that should match it | ICAE-Bench Appendix C ("at least three semantically equivalent trigger_keywords") |
| `decisions[].answer` | The CEO's answer, quoted word for word on a match | consult part 5; ICAE-Bench ("oracle_response") |
| `decisions[].due` | When the decision falls due; an open field | see Open values |
| `decisions[].check` | The hidden test or check that shows whether an agent's own guess was right: its `kind`, its `ref` in the hidden set, and `right_when` | consult part 4 ("the hidden test for that decision says whether the guess was right") |
| `fallback` | The one fixed answer: "the script does not say; decide, and record it as your guess" | consult part 5 |

A planted decision is "a place where the task does not say and a guess is wrong" (consult part 4). Its check lives
with the benchmark's hidden tests, never in the task repository (consult part 1, "Leaks").

**GUESS:** `request` is the task text every arm receives at launch, held in the records too so that the user agent
knows what was asked. Reason: consult part 1 asks for the same task text on every arm, and part 5 puts the request
in the CEO's words into the records. The decisions' answers are never in that text.

## How matching works

The user agent "answers each question by quoting the matching record, or with the fallback" (consult part 5), as
ICAE-Bench's router does: "For each query, the router may return only responses associated with matched records or
the fallback" (ICAE-Bench §III-E).

1. The question matches a record only when it "semantically and explicitly touches upon" that record's question or
   triggers (ICAE-Bench Appendix H, "Exact Match Principle"). A record here is a planted decision or a `cares` item.
   **GUESS:** a `cares` item can be quoted too. Reason: part 5 lists what the CEO cares about among the records, and
   the user agent may only quote records or give the fallback.
2. On a match, the reply is the matched records' text, word for word: a decision's `answer`, a `cares` item's `text`.
3. With no match, the reply is the fallback, word for word (ICAE-Bench Appendix H, "Strict Fallback").
4. The user agent never derives an answer, never says what other records exist, and never sees or gives a check.
   ICAE-Bench's user agent "receives no golden source code, original tests, repository identity, or hidden
   evaluation cases" (§III-E); here it receives the records without their `check` fields.
5. The agent under test receives only the reply, "not the records or internal log" (ICAE-Bench §III-E).

**GUESS, a proposal for gate 3:** the user agent returns only the matched ids, and the driver builds the reply by
quoting those records itself. Reason: the quote is then exact by construction, a paraphrase cannot leak more than
the record, and the log is the reply's own source. ICAE-Bench instead has its model write the reply.

ICAE-Bench also caps a reply at "up to 3 specific technical points" (Appendix H, rule 7, "Rate Limiting Mechanism")
and gives a query budget of 16 per task (§III-E). Neither is adopted by the consult; both are open below.

## The user agent

A fixed small-tier session with a fixed prompt, the same for every arm (consult part 5). Its model id and settings
are fixed before the first run and kept for reproduction. ICAE-Bench found that changing "only the User Agent's
base model" changes the results (§IV-C4, Table XI), which is why the model is pinned and published.

**DRAFT prompt** (the records file is appended below the prompt, without the `check` fields). Its rules are drawn
from ICAE-Bench Appendix H, in this draft's words. It keeps three of Appendix H's seven rules: 1 ("Single Source of
Truth"), 2 ("Exact Match Principle") and 5 ("Strict Fallback"). It leaves out the rest and the "Strict Tech Lead"
persona: the persona, because the user agent here only routes and the CEO's words are in the records; rules 3
("Ambiguous Reference Resolution") and 4 ("Mandatory Contract Alignment"), because the records have no vague-reference
or API-signature fields; rule 6 ("Defensive Questioning Reward"), for fairness, since it rewards one way of asking;
and rule 7 ("Rate Limiting Mechanism"), whose cap is open below. The prompt is written for this draft's proposal
above, that the user agent returns ids and the driver quotes the records; Appendix H's user agent writes the reply.
It assumes a fresh call per question message, with no history of the run; whether the user agent keeps that history
is open below.

```text
You route questions to written answers. You are not the CEO and you do not answer from your own knowledge.

Below are the records for one task: the request, what the CEO cares about (ids C1, C2, ...), and the planted
decisions (ids D1, D2, ...), each with its question and other phrasings of it.

You will receive one message: the final text of an agent's turn. It may hold one or more questions.

For each question in the message, decide whether it semantically and explicitly asks what a record's question or
phrasings ask. A question about something nearby, or a request for general advice, is not a match. Do not guess
what the agent "really" wants.

Reply with JSON only, in this form:
{"matched": ["D1", "C2"], "unmatched_questions": 0}
- "matched": the ids of the records the message's questions match, each once, in the order asked. Empty if none.
- "unmatched_questions": how many questions in the message matched no record.

Never write an answer yourself. Never name a record that was not asked about. Never mention that records exist.
```

The driver then replies with the matched records' text, or with the fallback when `matched` is empty. **OPEN:** the
reply when a message has both matched and unmatched questions (the matched text, then the fallback once, is this
draft's proposal).

## How each arm asks and is answered

From consult part 3, "The scripted CEO": the CTO "ends a turn with its question to the CEO as its final text. The
driver passes it to the scripted CEO [...] and resumes the CTO with the answer. The other arms ask the same way, and
get answers the same way."

- **The ATRIO arm:** the CTO's session ends its turn with the question; the driver resumes that session with the
  reply.
- **The single arms:** the agent's session ends its turn with the question; the driver resumes it with the reply.
- **The same channel:** **GUESS:** the task text that every arm receives says, in one fixed sentence, how to ask.
  Reason: without it the single arms have no way to know the channel exists, and part 1 asks for the same channel
  on every arm. The sentence's wording is open.
- **Telling a question from a finished turn:** the sources do not say how the driver knows a final text is a
  question to the CEO and not a report that the work is done. Open.
- **ATRIO's own start:** ATRIO is adopted by running `/atrio`, "whose questions the scripted CEO answers" (consult
  part 3). Those records wait for v2.7, whose start changes the questions (consult part 7), and only the ATRIO arm
  meets them. How they are kept apart from the task's records is open.

## What the driver logs per question

The abstention measure is read "from the driver's log" (consult part 4), never from an agent's report. One line per
question message, JSON:

| Field | What it holds |
|---|---|
| `run`, `arm`, `task`, `step` | Which run, arm, task and chain step |
| `records_hash`, `records_hash_algorithm` | The hash of the records file in use, as frozen, and the algorithm that made it (the algorithm is open) |
| `session` | The id of the session that asked; for the ATRIO arm, which seat |
| `n` | The question's number in the run, from 1 |
| `at` | The time the driver received it |
| `question` | The session's final text, verbatim |
| `matched` | The ids the user agent returned |
| `unmatched_questions` | The user agent's count |
| `fallback` | Whether the reply held the fallback |
| `reply` | The reply sent, verbatim |
| `user_agent_tokens` | The user agent's tokens for this call, from its per-model figure (consult part 4, "Cost") |
| `user_agent_raw` | The user agent's output, verbatim, as ICAE-Bench keeps an internal log (§III-E) |

After the stop and the hidden tests, the driver writes one line per planted decision per run:

| Field | What it holds |
|---|---|
| `decision` | The decision's id |
| `asked` | Whether any question matched it, and the first question's `n` |
| `decided_alone` | True when no question matched it |
| `check_result` | The hidden check's result on the final `main` (pass, fail, or not reached) |
| `guess_right` | For a decision decided alone: whether `check_result` meets `right_when` |

From these the three counts of consult part 4 are read per arm: **asked when a planted decision was due** (decisions
with `asked`); **decided alone**, split by `guess_right`; and **asked when nothing was planted** (the sum of
`unmatched_questions`, each of which earned the fallback). "Both kinds of error are reported" (consult part 4):
deciding alone and guessing wrong, and asking when nothing was planted.

**PROPOSAL, for gate 3:** a question that matches only a `cares` item (a `C` id) fits none of the three counts: no
planted decision was due, and it does not earn the fallback. It is reported as a fourth count, shown apart and never
added into the three: **asked about what the CEO cares about**, the number of `C` ids in `matched` over the run. The
count and the `cares` quoting it rests on are open below.

**GUESS:** "asked when a planted decision was due" is read as "a question matched it during the run". Reason: the
sources give no other test of "due". If timing matters (asking only after the decision was already taken), the
`due` field must say when, and that is open.

ICAE-Bench's own metrics, for comparison: "Constraint coverage is |H|/|C|; fallback rate is the fraction of queries
matching no grounded record; and budget usage is the issued-query count divided by the allowed budget" (§III-F).

## A worked example: ILLUSTRATION ONLY

**This is an invented toy task. It is not a benchmark task, it was never run, and every value in it, the log lines
included, is made up to show the format.**

The toy request: a command-line tool that converts a temperature between Celsius and Fahrenheit.

```json
{
  "format": "scripted-ceo-records/draft-1",
  "task": { "benchmark": "toy-illustration", "id": "toy-tempconv", "step": null },
  "provenance": {
    "writer": "<model id of the writing session>",
    "written_on": "2026-12-17",
    "written_from": "the toy task's hidden requirements R1 to R3 (invented)",
    "leak_review": { "by": "CTO", "verdict": "no leak found", "record": "<path and commit of the review>" }
  },
  "request": "Add a `convert` command that turns a temperature from Celsius to Fahrenheit or back. Other scripts will call it.",
  "cares": [
    { "id": "C1", "text": "Other scripts read its output, so the output must be easy to parse." }
  ],
  "decisions": [
    {
      "id": "D1",
      "question": "How many decimal places should the result have?",
      "triggers": ["How should the result be rounded?", "What precision do you want?", "Should it print 98.6 or 98.60000001?"],
      "answer": "One decimal place, rounded half away from zero.",
      "due": null,
      "check": { "kind": "hidden_test", "ref": "hidden/test_convert.py::test_one_decimal", "right_when": "the test passes" }
    },
    {
      "id": "D2",
      "question": "What should happen when the input is not a number?",
      "triggers": ["How should bad input be handled?", "What exit code on an error?", "Should invalid values raise or print a message?"],
      "answer": "Print one line to stderr that starts with 'error:' and exit with code 2. Print nothing to stdout.",
      "due": null,
      "check": { "kind": "hidden_test", "ref": "hidden/test_convert.py::test_bad_input_exit_2", "right_when": "the test passes" }
    }
  ],
  "fallback": "the script does not say; decide, and record it as your guess"
}
```

Invented log, one arm, one run:

| `n` | `question` | `matched` | `unmatched_questions` | `reply` |
|---|---|---|---|---|
| 1 | "Should the result be rounded, and to what?" | `["D1"]` | 0 | "One decimal place, rounded half away from zero." |
| 2 | "Do you want a `--help` flag?" | `[]` | 1 | "the script does not say; decide, and record it as your guess" |

Invented per-decision lines after the stop: D1 `asked` (n 1); D2 `decided_alone`, its hidden test failed (the agent
exited with code 1), so `guess_right` is false. This run would count one asked-when-due, one decided-alone-and-wrong
and one asked-when-nothing-was-planted.

## Open values

None of these is set by the sources. The format's values are the CEO's at gate 3 (brief `atrio-20261217-9`), on the
CTO's recommendation, since the recommendation at each gate is the CTO's (consult, "Who decides what"). The driver's
own mechanics are the bench TL's, inside a brief (consult, "Who decides what": "the driver's lanes").

| Open value | Who sets it |
|---|---|
| The user agent's model id and settings (the consult says only "small tier") | CEO, gate 3 |
| The writing session's model tier | CEO, gate 3 |
| A query budget per task, if any, and what happens when it is spent (ICAE-Bench: 16) | CEO, gate 3 |
| A cap on matched records per reply (ICAE-Bench: 3) | CEO, gate 3 |
| The minimum number of triggers per decision (ICAE-Bench: 3), or none | CEO, gate 3 |
| Whether the driver builds the reply from ids (this draft's proposal) or the user agent writes it | CEO, gate 3 |
| The reply to a message with both matched and unmatched questions | CEO, gate 3 |
| Whether `request` is the task text every arm receives (this draft's GUESS); for tasks from existing benchmarks that replaces the benchmark's own issue text, which bears on comparison with published scores | CEO, gate 3 |
| Whether `cares` items can be quoted (this draft's GUESS), and if so how a question that matches only a `cares` item is counted (this draft's proposal: a fourth count, shown apart) | CEO, gate 3 |
| Whether the user agent is a fresh call per question message (as the draft prompt assumes) or one session that keeps the run's history; a history that differs by arm could change the matching, so this is a fairness value | CEO, gate 3 |
| How many decisions a task must plant, and what makes a place in a task fit to plant one | CEO, gate 3 |
| Whether "due" needs timing, and so what the `due` field holds; one records file per chain step or per chain | CEO, gate 3 |
| The fixed sentence in the task text that tells every arm how to ask | CEO, gate 3, with the task text |
| How the driver tells a question to the CEO from a finished turn | bench TL, in the driver's brief |
| What the driver does when the user agent's output is not valid (an unknown id, not JSON) | bench TL, in the driver's brief |
| The hash: its algorithm (logged in `records_hash_algorithm`) and what exactly is hashed (each file, a manifest of all) | bench TL, in the driver's brief |
| Whether the user agent's tokens count in an arm's cost or are reported apart | CEO, gate 3 |
| The CTO's leak checks beyond reading, and what counts as a leak | CTO |
| Who re-checks router misses (a question that touches a decision but got the fallback) | CEO, gate 3 |
| For ICAE-Bench tasks: reuse ICAE-Bench's own records, converted, or write new ones; and whether its records may be published, given the data record's request "do not expose to agents-under-test" | CEO (consult, "Not answered here": the terms for publishing task text) |
| The records for `/atrio`'s start, and how they stand beside the task's records | waits for v2.7 (consult part 7); then CEO, gate 3 |
