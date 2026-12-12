---
title: '`chitty run`: keep macOS awake while it runs'
status: planning
labels:
  - epic:TASK-10153
  - owner:plan-loop
priority: high
created: 2026-12-12
moved_from: TASK-YBPRNP
---

## Description

Evidence (circuitry, night of 2026-12-11): `uv run chitty run --loop` was started without `caffeinate`. An unrelated 5-hour `caffeinate` (PID 22928) ended at 01:27:19 UTC; the Mac went into idle sleep at 01:28:44 (`pmset -g log`). OrbStack logged `msg=sleep` at 01:28:39 and `msg=wake` only at 09:08:40, so Docker was frozen all night.

Cost: the agent on CIRCUIT-N3PJK9 kept running in short DarkWake windows (notes at 01:54, 02:25, 02:46). It saw `mate check` "time out after 20 minutes during unittest discovery" and `docker version` time out, blocked the ticket for a Docker fault, and filed a false suggestion about an intermittent unittest hang. At 03:03 the runner then moved CIRCUIT-PTSK3W to `doing` and created its worktree, but the agent log is empty; by morning no runner was alive and the ticket was stranded in `doing`.

Proposed: on macOS, `chitty run` holds a sleep-prevention assertion for its whole lifetime (spawn `caffeinate -i -w <own pid>`, or IOPMAssertion). Optionally, when check output shows wall-clock gaps far longer than the timeout, report "machine slept" rather than blaming the ticket.

## Notes

### 2026-12-12T11:17:55Z plucky-zinc-wren

Suggestion origin: circuitry

## History

- 2026-12-12T11:17:55Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:55Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:13Z plucky-zinc-wren: changed title, labels, priority
- 2026-12-12T11:20:13Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-YBPRNP
- 2026-12-12T11:37:55Z plan-loop: changed owner
- 2026-12-12T11:37:55Z plan-loop to-plan → planning
