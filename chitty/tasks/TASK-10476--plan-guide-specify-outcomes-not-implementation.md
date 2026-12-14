---
title: 'Plan guide: specify outcomes, not implementation'
status: todo
labels:
  - untestable
  - owner:agy
priority: medium
created: 2026-12-12
moved_from: TASK-B6GTAJ
---

## Description

### Problem

Planners over-specify tickets. Each implementation detail is one more thing that can be wrong and one more thing every cold read checks. Fixing reader findings by adding more detail creates new findings, so the reads never settle.

Evidence: circuitry CIRCUIT-158 (2026-12-11) took 8 cold reads. About half its text was detail a worker would settle from the code in minutes: new function names and placement, who sorts, how dates display, test class names, data generation and patches, and the exact `chitty edit -s blocked` command (which `chitty guide work` already teaches). That detail caused 5 of the 8 reads, and reads 6 and 7 found bugs that the planner's fixes for the previous read had introduced.

### Change

Guide text only, in `src/chitty/roles/plan.md`. Make these rules true:

1. A ticket specifies what other code or people depend on (interfaces, file formats, command output, the person's experience, existing files and callers affected) and decisions with real alternatives. It leaves new function names and placement, internal data flow, test recipes (data generation, fixtures, patches) and workflow steps another Chitty guide teaches to the worker. Criteria say what a test must show and name the test, so review can run it.
2. To fix a reader finding, first try removing or loosening detail. Add detail only for a real gap.
3. After two reads in a row that found blockers, cut or split the ticket before a third read. Today the guide only says the ticket is "likely too big".
4. A command named in a ticket was checked against its help, including the options it requires.

The bullet "Where logic can be a pure function, name it as an internal surface" conflicts with rule 1: keep the advice to make such logic a pure function that tests call directly, but leave its name to the worker.

Agents read this guide every session, so keep it roughly the same length. Fold the rules into existing bullets rather than adding new ones: rule 1 absorbs "leaving generator recipes and fixture wiring to the worker" from the property-test bullet; rule 2 replaces the "Resolve reader findings" sentence; rule 3 replaces the "likely too big" sentence; rule 4 joins "Check every claim about code, commands…".

Out of scope: `src/chitty/roles/cold-read.md` (reader verdicts and flagging over-specification are TASK-10480) and tidying up after a design change (TASK-10487).

## Acceptance Criteria

- [ ] `make check` and `make test` pass.

## History

- 2026-12-12T11:17:59Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:59Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:19Z plucky-zinc-wren: changed title, labels, priority, notes
- 2026-12-12T11:20:19Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-B6GTAJ
- 2026-12-12T11:41:15Z plan-loop: changed owner
- 2026-12-12T11:41:15Z plan-loop to-plan → planning
- 2026-12-12T11:42:02Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-12T11:42:03Z plan-loop planning → cold-read
- 2026-12-12T11:42:24Z plan-loop: cold read
- 2026-12-12T11:42:24Z plan-loop cold-read → planning
- 2026-12-12T11:42:35Z plan-loop: changed description
- 2026-12-12T11:42:37Z plan-loop planning → cold-read
- 2026-12-12T11:42:54Z plan-loop: cold read
- 2026-12-12T11:42:56Z plan-loop cold-read → planning
- 2026-12-12T11:43:04Z plan-loop planning → to-approve
- 2026-12-14T11:57:46Z human: changed owner
- 2026-12-14T11:57:46Z human to-approve → todo
