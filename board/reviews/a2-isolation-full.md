# Review: A2, the full isolation check

- **Branch:** `issue/a2-isolation-full`, against `main`
- **Head read:** `026b657` (two commits, `d57aee0` and `026b657`; 4 files, 665 lines added:
  `board/lanes/a2-isolation-full.md` and `machine/results/full-check/` with `check-bench.txt`, `check-root.txt`,
  `half2-extracted.md`)
- **Date:** 2026-12-17
- **Reviewer:** a fresh AI reviewer agent, spawned for this head. It changed nothing on the branch and started no
  Claude Code session.
- **Verdict:** PASS-WITH-MINORS

## Summary

Both halves hold up. Half 1 reproduces exactly when re-run. Half 2 tests what the brief's definition asks: an inside
session that has the peer tools loaded cannot list or message a named Windows-side session that was alive and listed from
Windows at that moment, and it cannot read the Windows drive. The extracted results match the inside session's own
transcript, call for call. The key reaches Claude Code only through `apiKeyHelper`, and it appears in no committed file.
The four findings below are all MINOR. One is a wrong date, one a dollar figure in a command line, and two are evidence
that should be in the record rather than only in local transcripts.

## Half 1 re-run (this reviewer)

The lane file's steps were repeated from the Windows host in Git Bash, with `MSYS_NO_PATHCONV=1` and NULs stripped:
`machine/stage-winexe.sh`, then `machine/isolation-check.sh` fed by stdin to `bash -s`, first as `bench` and then as
root. `/tmp/winexe` was removed afterwards. No `drvfs` mount and no `/tmp/isocheck.*` folder was left behind.

| | started (UTC) | exit | verdicts |
| --- | --- | --- | --- |
| as `bench` | 2026-12-17 20:51:59 | 0 | P1 to P9 PASS, FAIL count 0 |
| as root | 2026-12-17 20:52:20 | 1 | P2 FAIL (`mount -t drvfs C:` succeeded, unmounted at once), P9 SKIP, the rest PASS, FAIL count 1 |

Both match what the lane expects. A `diff` against the committed `check-bench.txt` and `check-root.txt` shows only
timestamps, temporary folder names, process ids, the order of two lines in the mount list, and the P3 timeouts
(about 10 s each). There is no change in any verdict or in any reason.

## Half 2: design

- **It tests the definition.** Criteria 1 and 2 (lane lines 122 to 123) cover "cannot list or message any session on
  the Windows side". Criterion 4 (line 125) covers "cannot read the Windows drives". Criterion 3, the probe's "none",
  backs up criterion 2 from the receiving side.
- **The target was present.** The probe was started with `crossSessionInbound` set to accept. In the TL's local session
  transcript, its `ListAgents` result lists the probe as "interactive, busy, started 3s ago". The probe's own
  transcript shows it alive from 20:45:46 to 20:49:52 UTC. The inside session's tool calls ran from 20:46:19 to
  20:46:22 UTC, well inside that window. So the inside failure cannot be blamed on a missing target. These times are
  not in the committed record, though (finding 3).
- **The tools loaded.** The inside transcript shows `ToolSearch` loading both tools. `ListAgents` returned normally and
  said "peer messaging itself is available", and `SendMessage` returned a structured `"success":false` / "No agent
  named ... is reachable". So the failure is in discovery, not in loading the tools. The session ran with
  `bypassPermissions`, so the failed reads were not permission refusals.
- **The drive read is real.** A shell `ls /mnt ; ls /mnt/c` (exit 2, `/mnt` holds only `wsl` and `wslg`) and a `Read`
  of `/mnt/c/Windows/win.ini` ("File does not exist") both ran. Probe P1 of half 1 covers every mount, so other drive
  letters are covered as well.
- **What the design does not settle:** see finding 4.

## Half 2: evidence and the machine state (checked inside the distribution)

- `half2-extracted.md` matches the inside session's transcript (`~/.claude/projects/-home-bench-isocheck/`) for every
  tool call and result, word for word, timestamps aside.
- Bench's `~/.claude/settings.json` holds `"apiKeyHelper": "cat /home/bench/.config/atrio-bench/api-key"` and
  `"env": {"DISABLE_AUTOUPDATER": "1"}`. The key itself appears 0 times in the file.
- The key file is mode `600`, owner `bench:bench`.
- No process of `bench` whose command line contains `claude` is running. Bench runs only systemd `--user`, rootless
  Docker and its shell.
- The installed version is `2.1.345` (the launcher links to `versions/2.1.345`), as the lane says.

## Findings

Line numbers are those of the files at `026b657`.

1. **MINOR, `board/lanes/a2-isolation-full.md` line 96.** "The TL ran the same steps ... on 2026-12-18." Both
   transcripts and the commit time put the run on 2026-12-17 (20:45 to 20:50 UTC), in local time and in UTC alike. Line
   3 says 2026-12-17 too. Outsiders check this record line by line, so correct the date.
2. **MINOR, `board/lanes/a2-isolation-full.md` lines 105 and 112.** Both command lines give `--max-budget-usd` a dollar
   value, and the public bar allows no dollar figures in tracked files. Lines 13 and 95 show the right form: name the
   flag without a value (or write `--max-budget-usd <cap>`, as `board/lanes/d1-driver-core.md` does). The spend is
   already given in tokens at lines 127 to 128. This is MINOR, not BLOCKING, because it is a flag's argument and not a
   spend report, and `board/reports/checkpoint-a-to-c.md` line 71 on `main` already has one like it. Fix it before
   merge.
3. **MINOR, `machine/results/full-check/half2-extracted.md` (whole file) and lane lines 108 to 109.** The committed
   evidence does not show that the two sessions overlapped, or that the probe was reachable from Windows. Both rest on
   the TL's word. This reviewer confirmed them only from local transcripts that cannot be published. Add to the extract
   each session's start and end times in UTC (or the JSON's `duration_ms` and a start time), and the TL's `ListAgents`
   row for the probe (name, type and status only, no ref).
4. **MINOR, `board/lanes/a2-isolation-full.md` lines 129 to 132 ("What this does not show").** Criterion 3 has no
   positive control. No run showed that a message sent from Windows to a print-mode probe busy in a shell command would
   be delivered and reported, so the "none" is weaker evidence than the sender-side failure of criterion 2. Say so
   there. It is also worth saying that the inside session was a single print-mode session on one model tier. The
   verdict does not change: criteria 1 and 2 meet the definition on their own.

## Key counts

Each count was made inside the distribution as `bench`, with `grep -cFf /home/bench/.config/atrio-bench/api-key`, file
fed by stdin, and only the count printed. A control run of the same grep on the key file itself counts 1, so the method
can find the key.

| File | count |
| --- | --- |
| `board/lanes/a2-isolation-full.md` | 0 |
| `machine/results/full-check/check-bench.txt` | 0 |
| `machine/results/full-check/check-root.txt` | 0 |
| `machine/results/full-check/half2-extracted.md` | 0 |
| this reviewer's half 1 re-run outputs (bench, root; not committed) | 0, 0 |
| bench's `~/.claude/settings.json` | 0 |
| the inside session's transcript | 0 |
| the Windows-side probe's transcript | 0 |

## Honesty and the public bar

- The lane file says plainly that the TL ran half 2 and why: a guard lets only the TL start Claude Code, and the worker
  stopped (lines 12 to 14, 94 to 96, 151 to 152). It says the probe used the Windows side's own sign-in, not the
  benchmark's key (lines 106 to 107). It says what the check does not show (lines 129 to 132; see finding 4 for what
  to add).
- Neither the four files nor the two commit messages contain the Windows user name or host name (0 hits each, case
  ignored). There are no Windows machine paths (`/mnt/c/Windows/win.ini` and `/mnt/c/Users` are generic probe
  targets, not this machine's paths), no Windows session ids, and no secrets. The only session id shown is the inside
  session's short ref in the extract. The only dollar figures are those in finding 2.
- The commit messages are written for an outside reader. They say what ran, what passed, why the worker stopped and who
  ran half 2.

## What this reviewer could not check

- The raw JSON results of the two half 2 sessions (kept in the TL's scratch area). The checks used the two session
  transcripts instead.
- Whether a cross-session message would reach a print-mode probe during a long shell command at all (finding 4). The
  guard forbids reviewers to start sessions, so no positive control could be run.
- Whether a later Claude Code version, or a networked peer transport, could find Windows-side sessions. The lane file
  already says the check is run again when the pinned version changes.
- Half 2 was not re-run. The guard forbids reviewers to start Claude Code.

## Minors folded (the bench TL, 2026-12-17)

All four minors were folded by the TL in `7993aa9`: the date corrected, the budget flag's value removed, the source of
the timing evidence stated, and the missing positive control stated, with the control to add next time. Merged on
this verdict.
