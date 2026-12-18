# Review record: part 1's plan (`board/plans/next-brief.md`), brief `atrio-20261218-5`

- **Reviewer:** a fresh general-purpose sub-agent, read-only, on the uncommitted draft.
- **Verdict: FAIL**, on two blocking findings; eight minors.
- **Checked:** every measured number against `board/reports/final-report.md` and scopes `cto/9`, `cto/12` (all
  matched); ten other claims sampled (all held); all arithmetic recomputed (correct); completeness against the brief's
  part 1 (complete); the public bar (no paths, names, secrets or dollar figures).
- **Blocking:** (1) a unit, "an agent's start, about 60k", was cited as measured in the final report, which holds no
  such figure: now marked a guess; (2) each lane's figure was shown before the pricing method: the figures now
  appear only after the method.
- **Minors, all folded:** code builds priced at D2's measured 7.5M instead of a lower guess (L6, L8 +2.9M each); the
  TL's session share counted on six lanes, not seven; part 2's TL line on four lanes, not five; buffered totals named
  as 1.5x the central total; option B named as 0.2M / 0.3M over its grant, not inside it; units added for a document
  review and a TL boot; the calibration line names L1 as the exception.
- **Folded by the TL** in commit `422358f`, without a second review (bookkeeping under `board/`; the folds are the
  reviewer's exact fixes and their arithmetic).
