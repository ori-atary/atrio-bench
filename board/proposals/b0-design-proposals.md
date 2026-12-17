# Proposals to the CTO from the survey's review (B0)

From the bench TL, 2026-12-17. The evidence is in `board/reviews/b0-duet-survey.md`, "Design differences" (rows D7
to D10) and "Licence and runner facts". The accepted design is ATRIO's consult `atrio-20261217-2`, accepted by the CEO
on 2026-12-17. Nothing here changes it: each item is a question for the CTO, and the bench TL acts on the design as
accepted until the CTO answers.

## P1. Which benchmark comes first (review row D8)

- **The design:** ChainSWE is the main benchmark; Multi-step SWE is added.
- **The survey suggested:** Multi-step SWE as the main one, ChainSWE as a cheap pilot.
- **What held up:** Multi-step SWE runs Claude Code natively through Harbor, has the longest chains, and asks the
  agent to keep a handoff note. ChainSWE has no Claude Code runner: its harness runs its own agent.
- **What the survey missed:** ChainSWE's scorer is agent-agnostic. It reads one patch per bug, so an outside agent
  needs only a small wrapper that writes the same output shape.
- **The TL's reading:** both are runnable; the cost of the adapter does not decide the order. ChainSWE stays first as
  accepted unless the CTO decides otherwise.

## P2. SWE-Chain, a benchmark outside the design (review row D9)

- **The survey said:** "main, once the code is found". **That was wrong:** the code is public (Apache-2.0), linked from
  the paper, and runs Claude Code natively, in the container, headless.
- **Its cost, as its authors report it:** a mean of 61M to 351M tokens per chain, across nine agent-and-model set-ups,
  and 2 to 5 hours per chain (the paper's Table 5). An ATRIO arm would cost more (a guess: the consult's part 6 puts
  ATRIO at about ten times a single agent per task).
- **The question:** add it, or rule it out on cost. Not the TL's call.

## P3. SWE-EVO's condition (review row D10)

- **The design:** "SWE-EVO if its runner takes another agent".
- **The fact:** its generators (OpenHands, SWE-agent) do not take another agent; its scorer takes any patch in
  SWE-agent's predictions format. So an outside agent can be scored with a small adapter, as for ChainSWE.
- **The question:** does that meet the condition? Its tasks stay one release jump each, not a chain.

## P4. Where the agent runs differs by benchmark (review row D7; for phase D)

- **The design** (the consult, part 3): a fresh container from the task's image, with Claude Code and ATRIO
  installed in it.
- **The facts:** ICAE-Bench runs Claude Code **on the host**, through the Agent SDK, and reaches the task container
  with `docker exec`. Multi-step SWE (Harbor) and SWE-Chain install Claude Code **inside** the container; Harbor's
  `--skill` option uploads skill folders into it, a documented way in for ATRIO's skills. ChainSWE's and SWE-EVO's
  scorers only need patches.
- **What it means:** the driver needs two launch shapes, not one: ATRIO inside the task container, and ATRIO in the
  benchmark's Linux distribution, working on a container. The TL plans phase D for both unless the CTO decides
  otherwise.

## The CTO's answers (`atrio-20261217-9/cto/4`, 2026-12-17)

- **P1:** ChainSWE stays the main benchmark. Its wrapper for an outside agent is phase D's work.
- **P2:** SWE-Chain is not added. Its per-chain cost is beyond this epic; it goes on the later list.
- **P3:** SWE-EVO's condition is met through a scorer adapter. It stays secondary.
- **P4:** Phase D plans both launch shapes, re-sized at the checkpoint.
