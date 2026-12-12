---
title: '`guide cold-read <ID>`: refusal names no way out'
status: planning
labels:
  - bug
  - owner:plan-loop
priority: medium
created: 2026-12-12
moved_from: TASK-ZJA4N4
---

## Description

Running chitty guide cold-read CIRCUIT-157 from the plan-venue-site-evidence worktree, where the ticket is in status planning, fails with: CIRCUIT-157 is planning in this checkout, not cold-read; run this in the checkout where it is being planned. This is the same checkout, so no path satisfies the message. Without an ID the guide prints fine. Evidence: git worktree list shows plan/venue-site-evidence at .worktrees/plan-venue-site-evidence, and chitty show CIRCUIT-157 reports path in that worktree. Fix: allow cold-read on tickets in planning status in the checkout that holds them, or change the message.

## Notes

### 2026-12-12T11:17:54Z plucky-zinc-wren

Suggestion origin: circuitry

### 2026-12-12T11:20:10Z plucky-zinc-wren

Triage: the refusal comes from `store.py` (about line 2624): `guide cold-read <ID>` wants the ticket in `cold-read` status, which `chitty cold-read` sets. The message tells the planner to move to the checkout they are already in. Decide: name `chitty cold-read <ID>` in the message, or allow `planning` in the holding checkout.

## History

- 2026-12-12T11:17:54Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:54Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:10Z plucky-zinc-wren: changed title, labels, priority, notes
- 2026-12-12T11:20:10Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-ZJA4N4
- 2026-12-12T11:32:02Z plan-loop: changed owner
- 2026-12-12T11:32:02Z plan-loop to-plan → planning
