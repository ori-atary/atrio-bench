# Review: lane P1's plan (the environment script)

Plan reviewed at `d82bac8` (`board/lanes/p1-env-script.md`, "Plan"), by a fresh reviewer, before the build.
**Verdict: FAIL** on one blocking finding; eight minors. The reviewer checked a sample: the four ChainSWE file hashes
and sizes at revision `dcaa484eca5b…` match the Hugging Face tree API; Zenodo record 21076652 carries the md5 the plan
names; `wsl.conf` keeps interop and automount off.

1. **Blocking.** The Ubuntu package pins (Python, git, curl, python3.12-venv) are not held, and unattended-upgrades is
   active in the distribution; the Ubuntu archive drops superseded versions, so the pins would drift and could not be
   reinstalled. Only Docker was to be held.
2. Minor. The ChainSWE parquet-to-JSONL step was stated as "what the driver reads"; the driver has no task-file loader
   (`driver/benchmarks/chainswe.py` takes a row dict shaped like the datasets-server `/rows` output).
3. Minor. The leak counts missed `/c/Users/`, forward-slash drive paths and the Windows account name.
4. Minor. Under launch shape 1 Claude Code runs inside the task container; the distribution's binary is not the pin that
   matters for the runs.
5. Minor. shellcheck installed by root adds a package to the isolated machine that only the test needs.
6. Minor. ICAE-Bench not fetched departs from "each benchmark's data fetched"; the TL must accept it on the record.
7. Minor. pip `--require-hashes` needs every transitive dependency locked.
8. Minor. The build estimate cut the lane's own pricing; keep 10.9M central, 16.4M stop.
9. Minor. `grep -rlc` muddled; count files with `grep -rl ... | wc -l`.

## The TL's disposition (2026-12-18)

The plan is not redrafted; the findings go into the build brief as requirements, and the final review checks them.
- 1: every pinned Ubuntu package is `apt-mark hold`-ed (narrower than turning unattended-upgrades off, so security
  updates still reach every other package); a version mismatch is reported FAIL, never "fixed" by installing a
  superseded version. Recorded as a machine change in `machine/README.md`.
- 2: the JSONL conversion is left out; the script fetches and checks the parquet files only. The loader's format is for
  whoever writes the loader.
- 3, 5, 7, 9: taken as stated (shellcheck runs on a static binary as bench in a scratch folder, not installed by root).
- 4: the distribution's Claude Code check stays, labelled as not the run's pin; "the pinned version inside the task
  image" is named as waiting for lane L4.
- 6: accepted: ICAE-Bench's data is not fetched in P1, by the CTO's decision (5) in `cto/2` (licence to the CEO before
  L8) and because its gated bundle needs lane L7's layout; only Zenodo's published md5 is recorded.
- 8: the lane keeps 10.9M central and stops at 16.4M.
