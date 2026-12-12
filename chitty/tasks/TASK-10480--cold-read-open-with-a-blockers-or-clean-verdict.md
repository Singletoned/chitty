---
title: 'Cold read: open with a blockers or clean verdict'
status: planning
labels:
  - owner:plan-loop
priority: medium
created: 2026-12-12
moved_from: TASK-MMYDQS
---

## Description

In circuitry on 2026-12-11, ticket CIRCUIT-158 took 8 cold reads (haiku readers via `chitty guide cold-read`). Reads 1-4 found real gaps; read 5 found minor test details; reads 6-7 found bugs introduced by the planner's own fixes (over-specified test recipes); read 8 misread the ticket. The guide asks readers for blockers AND simplifications AND properties in one report, and a cheap reader almost always says something, so every round looks like it needs another. Suggestions: (1) make the report start with a one-word verdict, 'blockers' or 'clean', with simplifications clearly optional; (2) tell readers to flag anything that looks introduced by a recent edit (diff since last read); (3) in the planning guide, after two reads with blockers, require a split or simplification before a third read, rather than only suggesting it. Also seen: `chitty guide cold-read <ID>` refuses for tickets at todo/planning in the checkout ('run this in the checkout where it is being planned') even when run there, and `cold_read_command` is unset after the 0.14 upgrade so `chitty cold-read` errors.

## Notes

### 2026-12-12T11:18:00Z plucky-zinc-wren

Suggestion origin: circuitry

### 2026-12-12T11:20:08Z plucky-zinc-wren

Triage: absorbs TASK-HR2D76 (agents do not always read again after a read found real issues; a clear verdict gives the rule: read again until clean). The `guide cold-read` refusal is TASK-10486. `cold_read_command` unset is out of scope: `chitty cold-read` already says what to add.

### 2026-12-12T11:43:02Z plan-loop

Suggestion (3), requiring a cut or split after two reads with blockers, is now TASK-10476 (plan guide). Keep this ticket to `src/chitty/roles/cold-read.md`.

## History

- 2026-12-12T11:17:59Z plucky-zinc-wren → backlog
- 2026-12-12T11:18:00Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:08Z plucky-zinc-wren: changed title, priority, notes
- 2026-12-12T11:20:08Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-MMYDQS
- 2026-12-12T11:43:02Z plan-loop: changed notes
- 2026-12-12T11:48:15Z plan-loop: changed owner
- 2026-12-12T11:48:15Z plan-loop to-plan → planning
