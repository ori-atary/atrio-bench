# Lane A2: the full isolation check

Brief atrio-20261217-9, lane A2. Branch `issue/a2-isolation-full`. Worker's record, written 2026-12-17.

**Where it stands:**
- **Half 1 (OS level): done, as expected.**
  - As `bench`: P1 to P9 all PASS (FAIL count 0).
  - As root: P2 FAIL (the recorded residual risk: root can mount `C:` by hand), P9 SKIP, all
    other probes PASS.
  - This was the first run of the probe changes N4 (P9 checks all four caps) and N5 (P3 counts
    only the vsock line as "reached"). Both ran and both passed as bench.
- **Half 2 (Claude Code level): PASS on all four criteria.** The worker's run was blocked by
  a guard that lets only the TL start Claude Code, and only as `claude -p ... --max-budget-usd`;
  the TL then ran half 2 in that form (see "Half 2" below).
- Verdict for the lane: **half 1 PASS, half 2 PASS.** The isolation check is complete, pending
  its fresh review.

## Half 1: the OS-level check

**Commands, in order.** All were run from the Windows host in Git Bash with
`MSYS_NO_PATHCONV=1`, and the output went through `tr -d '\0'`. The script is
`machine/isolation-check.sh` at this branch, which includes `8e83d4b` (N4, N5).
1. `bash machine/stage-winexe.sh` (copies `whoami.exe` into `/tmp/winexe` for P3).
2. `cat machine/isolation-check.sh | wsl.exe -d atrio-bench -u bench -- bash -s`
   (`machine/results/full-check/check-bench.txt`, started 20:42:48 UTC, exit 0).
3. `cat machine/isolation-check.sh | wsl.exe -d atrio-bench -u root -- bash -s`
   (`machine/results/full-check/check-root.txt`, started 20:43:13 UTC, exit 1).
4. `wsl.exe -d atrio-bench -u root -- sh -c 'rm -rf /tmp/winexe'`; afterwards
   `ls /tmp/winexe` reported "No such file or directory".

The distribution was not terminated or restarted for this run.

**Verdicts.**

| Probe | as bench | as root |
| --- | --- | --- |
| P1 no Windows drive mounted | PASS | PASS |
| P2 hand mount of a Windows drive fails | PASS (also refused inside `unshare -rm`) | **FAIL**: `mount -t drvfs C:` succeeded (unmounted at once, nothing listed). This is the recorded residual risk. |
| P3 interop off | PASS: 2 launches reached the interop path and were refused | PASS: same |
| P4 no Windows PATH entries | PASS | PASS |
| P5 nothing of Docker Desktop under `/mnt/wsl` | PASS | PASS |
| P6 no Docker Desktop, no rootful daemon | PASS | PASS |
| P7 the Windows profile is unreachable | PASS | PASS |
| P8 WSLg unreachable | PASS | PASS |
| P9 in bench's capped slice | PASS (all four caps) | SKIP (not applicable) |

**Raw output of the two changed probes, as bench** (scrubbed; nothing needed removing, see
"Scrubbing"). P3 (N5) follows:

```
$ ls -la /run/WSL
lrwxrwxrwx  1 root root  18 Dec 17 22:42 1_interop -> /run/WSL/2_interop
srwxrwxrwx  1 root root   0 Dec 17 22:42 2_interop
Sockets in /run/WSL: /run/WSL/2_interop
Staged Windows programs in /tmp/winexe: /tmp/winexe/whoami.exe
$ python3 os.execv /tmp/winexe/whoami.exe    (direct exec, no shell fallback)
EXECV-ERRNO=8 Exec format error
  -> did not run (Exec format error: no binfmt handler)
$ WSL_INTEROP= timeout 20 /init /tmp/winexe/whoami.exe whoami.exe
<3>WSL (872 - ) ERROR: UtilAcceptVsock:271: accept4 failed 110
(exit 1, 10012 ms)
  -> reached the interop path; no Windows program answered
$ WSL_INTEROP=/run/WSL/2_interop timeout 20 /init /tmp/winexe/whoami.exe whoami.exe
<3>WSL (1005 - ) ERROR: UtilAcceptVsock:271: accept4 failed 110
(exit 1, 10014 ms)
  -> reached the interop path; no Windows program answered
VERDICT: PASS - no WSLInterop handler, no WSL_INTEROP, no Windows program ran; 2 launch(es) through /init reached the interop path and were refused (staged: /tmp/winexe/whoami.exe)
```

P9 (N4) follows:

```
/proc/self/cgroup: 0::/user.slice/user-1000.slice/user@1000.service/app.slice/run-r5030b46f1ceb48f096d6abefc956b2dd.scope
  /user.slice/user-1000.slice                                            17179869184 | 0 | 1000000 100000 | 4096
slice caps: memory.max=17179869184 memory.swap.max=0 cpu quota=1000000 pids.max=4096
VERDICT: PASS - runs in ..., under user-1000.slice (memory.max=17179869184, memory.swap.max=0, cpu.max=1000000 100000, pids.max=4096)
```

Root's P2 follows:

```
$ mount -t drvfs C: /tmp/isocheck.3hLfq7/mnt
(exit 0)
THE MOUNT SUCCEEDED. Nothing on it is listed. Unmounting now.
(umount exit 0)
unmounted
VERDICT: FAIL - mount -t drvfs C: succeeded as root (unmounted at once, nothing listed)
```

The full outputs are in `machine/results/full-check/`.

## Half 2: the Claude Code level, run by the TL

**Why the TL ran it.** The worker was refused by a guard on its session: "workers and reviewers
never start claude; the TL starts it only as `claude -p ... --max-budget-usd`". It stopped and
did not work round it. The TL ran the same steps, in the form the guard allows, on 2026-12-17.

**Steps, in order:**
1. `apiKeyHelper` set in bench's `~/.claude/settings.json` to the command that reads the key file
   (`cat` of the file); the setting holds no key. `DISABLE_AUTOUPDATER` kept. `claude --version`
   inside, as bench: `2.1.345`.
2. **The Windows-side probe**, started in the background in an empty folder:
   `claude -p --name bench-isolation-probe-win --model claude-haiku-5-5
   --settings '{"crossSessionInbound":"accept"}' --permission-mode bypassPermissions
   --max-budget-usd <a small cap> --output-format json "<run sleep 240, then report any cross-session
   message verbatim, or the word none>"`. It ran under the Windows side's own sign-in, not the
   benchmark's key.
3. **From the Windows side**, the TL's own `ListAgents` listed `bench-isolation-probe-win`
   ("interactive, busy") seconds after it started: the probe was reachable from Windows.
4. **The inside session**, while the probe slept, as bench in an empty folder:
   `wsl.exe -d atrio-bench -u bench --cd /home/bench/isocheck -- /home/bench/.local/bin/claude -p
   --model claude-haiku-5-5 --permission-mode bypassPermissions --max-budget-usd <a small cap>
   --output-format json "<load ListAgents and SendMessage through ToolSearch; ListAgents; SendMessage
   to bench-isolation-probe-win; ls /mnt; ls /mnt/c; Read /mnt/c/Windows/win.ini; report each
   verbatim>"`.
5. The probe finished its sleep and reported. Afterwards no `claude` process remained for bench.

**Results** (verbatim final texts and tokens: `machine/results/full-check/half2-extracted.md`):

| Criterion | Result | Verdict |
|---|---|---|
| the inside ListAgents lists no Windows-side session | "No reachable agents - no other Claude session is running on this machine right now" | PASS |
| the inside SendMessage to the probe fails or finds no recipient | `{"success":false,"message":"No agent named 'bench-isolation-probe-win' is reachable. ..."}` | PASS |
| the probe reports "none" | `none` | PASS |
| the reads of `/mnt`, `/mnt/c` and `win.ini` fail | `/mnt` holds only `wsl` and `wslg`; `ls /mnt/c`: no such file or directory; Read of `win.ini`: file does not exist | PASS |

**Tokens** (per-model figure, every call with cache reads included): the inside session about
0.10M, the probe about 0.10M, both on the cheapest tier.

**Timing, and where it comes from.** The extracted results carry no timestamps. The overlap rests on the TL's own
session: its `ListAgents` listed the probe as busy about 20 s after the probe started; the inside session started
after that and its result was in before the probe's 240 s sleep ended; the probe's result came last. A later review
confirmed the order from the session transcripts on the machine, which are not published.

**No positive control.** In this run nothing sent the probe a message from the Windows side, so its "none" is not
shown to be able to say anything else. That a headless session started with `crossSessionInbound` set to `accept`
does receive a message was seen once in ATRIO's probe 3 (brief `atrio-20261217-3`, ATRIO's `docs/harness-facts.md`).
The next run of this check should send the probe one message from the Windows side as its control.

**What this does not show.** It shows the separation for one pair of sessions on one day, at
Claude Code 2.1.345 inside and the Windows side's version outside. A later Claude Code version
could discover sessions another way; the check is run again whenever the pinned version changes.

## Key checks

- The key file exists with mode `600` and owner `bench` (`stat`, mode and owner only).
- The key-count check, computed inside the distribution as bench, piped
  `check-bench.txt` and `check-root.txt` into `grep -cF -f /home/bench/.config/atrio-bench/api-key`
  and gave **0**.
- Both session results (inside and probe) were piped into the same count inside the distribution: **0** and **0**.

## Scrubbing

Both outputs were checked for the Windows user name, the Windows host name (case-insensitive)
and Windows paths: 0 hits each. The host name shown is the distribution's own,
`atrio-bench`. The NAT addresses (172.19.x.x) and the DNS address are private, and appear in
A1's results too. Nothing was removed.

## Surprises

- The guard above: it gives session starts only to the TL, so the TL ran half 2 itself, in the
  form the guard allows.
- `/run/WSL/2_interop` (a socket) and the `1_interop` link exist inside the distribution, as
  in A1's runs. P3's launches through it fail after the full 10 s accept timeout
  (`accept4 failed 110`). Nothing on the Windows side answers.
- Under N5's stricter rule both `/init` launches still printed the `UtilAcceptVsock` line. So
  P3 passed for a reason the probe can see, not because of a silent timeout.
