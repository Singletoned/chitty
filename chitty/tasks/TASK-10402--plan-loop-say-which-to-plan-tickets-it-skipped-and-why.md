---
title: 'Plan loop: say which to-plan tickets it skipped and why'
status: planning
labels:
  - owner:plan-loop
created: 2026-12-07
moved_from: TASK-FZ58HK
---

## Description

`chitty run --loop --mode plan` printed `No unowned to-plan tickets.` while `chitty serve` showed four `to-plan` tickets. The person read it as the planner missing work. All four were owned: TASK-411 and TASK-10367 by `human`, TASK-595 and TASK-634 by `untestable`. `choose_ticket` in `src/chitty/planning.py` skips any ticket with an owner or branch, so skipping them was correct. The message just doesn't say so.

Suggested change: when it skips tickets, print them with the reason, for example `No unowned to-plan tickets; skipped: TASK-411 (owner human), TASK-595 (owner untestable)`. It cost a debugging round-trip with an agent.

## Notes

### 2026-12-07T21:40:18Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:17Z kind-ochre-toad → backlog
- 2026-12-07T21:40:18Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-FZ58HK
- 2026-12-07T22:20:56Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:02:29Z plan-loop: changed owner
- 2026-12-07T23:02:29Z plan-loop to-plan → planning
