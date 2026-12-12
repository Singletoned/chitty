---
title: 'Cold read: open with a blockers or clean verdict'
status: todo
labels:
  - untestable
  - owner:agy
priority: medium
created: 2026-12-12
moved_from: TASK-MMYDQS
---

## Description

### Problem

Cold reads rarely settle. The cold-read guide (`src/chitty/roles/cold-read.md`) gives readers "two equal jobs", finding blockers and finding simplifications, and asks for blockers, simplifications and properties in one report. A cheap reader almost always says something, so a planner cannot tell whether a read found anything that must be fixed, and reads again. The plan guide already says to stop at the first read with no blockers, but the report does not say clearly whether there were any.

Evidence: circuitry CIRCUIT-158 (2026-12-11) took 8 cold reads; reads 5 to 8 found only minor test details, bugs from the planner's own fixes, or a misreading.

### Change

Guide text only, in `src/chitty/roles/cold-read.md`. Make these true:

1. The report's first line is a verdict: `blockers` or `clean`. `clean` means the read found no blocker, as the guide already defines blockers; this ticket does not change that definition.
2. Simplifications and extra property ideas are suggestions: alone they do not make the verdict `blockers`, and the planner may ignore them. A weak criterion is still a blocker.
3. Finding simplifications is no longer an equal job with finding blockers; keep it as a secondary job.

Agents read this guide on every cold read, so keep it about the same length: the verdict replaces the closing "Say plainly if you found nothing serious".

Out of scope: the plan guide (`src/chitty/roles/plan.md`, TASK-10476 changes it); code that runs the read (`chitty cold-read` does not parse the report); telling readers to compare the ticket with its last read (TASK-10476 makes planners cut detail instead of adding it, which is where the new bugs came from).

## History

- 2026-12-12T11:17:59Z plucky-zinc-wren → backlog
- 2026-12-12T11:18:00Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:08Z plucky-zinc-wren: changed title, priority, notes
- 2026-12-12T11:20:08Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-MMYDQS
- 2026-12-12T11:43:02Z plan-loop: changed notes
- 2026-12-12T11:48:15Z plan-loop: changed owner
- 2026-12-12T11:48:15Z plan-loop to-plan → planning
- 2026-12-12T11:49:05Z plan-loop: replaced notes; changed labels, description
- 2026-12-12T11:49:10Z plan-loop planning → cold-read
- 2026-12-12T11:49:34Z plan-loop: cold read
- 2026-12-12T11:49:35Z plan-loop cold-read → planning
- 2026-12-12T11:49:41Z plan-loop: changed description
- 2026-12-12T11:49:43Z plan-loop planning → cold-read
- 2026-12-12T11:50:01Z plan-loop: cold read
- 2026-12-12T11:50:03Z plan-loop cold-read → planning
- 2026-12-12T11:50:09Z plan-loop: changed description
- 2026-12-12T11:50:11Z plan-loop planning → cold-read
- 2026-12-12T11:50:29Z plan-loop: cold read
- 2026-12-12T11:50:31Z plan-loop cold-read → planning
- 2026-12-12T11:50:35Z plan-loop planning → to-approve
- 2026-12-12T12:52:39Z human: changed owner
- 2026-12-12T12:52:39Z human to-approve → todo
