---
title: '`chitty add`: start unplanned tickets in `to-plan`'
status: planning
priority: high
created: 2026-12-21
moved_from: TASK-JSRTDV
---

## Description

Need: a ticket created with `chitty add` outside a planning session should land in `to-plan` (or Chitty's guides should tell agents to pass `-s to-plan`), so it goes through planning and a cold read before a runner can pick it up. Today `chitty add` defaults to `todo`.

Why: in echonomicon on 2026-12-21 the owner asked mid-session for five feature tickets (live search, search button feedback, sort by catalogue rank, mark established podcasts, feed page wording). The agent wrote descriptions and criteria and ran `chitty add`, which put all of them (plus one earlier) straight into `todo`, skipping planning and cold reads. The owner had to notice and ask for them to be moved to `to-plan`. Nothing in `chitty add --help` or the general guide says unplanned tickets belong in `to-plan`.

Ideas (receiver decides): default `chitty add` to `to-plan` unless run inside planning; or warn when `chitty add` creates a `todo` ticket with no cold read; and say it in `chitty guide` (general) where filing tickets is described.

Also seen: `chitty add --depends-on` rejects a ticket title (only IDs), and provisional IDs (TASK-CNC43K) are renumbered on landing, so the IDs an agent reported to the owner went stale immediately. Printing the final ID after `chitty land` would help.

## Notes

### 2026-12-21T20:41:53Z quick-zinc-ibis

Suggestion origin: echonomicon

### 2026-12-21T20:47:28Z quick-zinc-ibis

Merged from TASK-Q6T6PK (same echonomicon incident): also make the next step visible where the agent acts, for example `chitty add` printing "Created in to-plan: run `chitty guide plan` to plan it now, or leave it for a planner", and `chitty add --help` naming the two paths (capture in `to-plan`, or plan now). The renumbered-ID point is TASK-10579.

## History

- 2026-12-21T20:41:53Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:53Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:28Z quick-zinc-ibis: changed title, priority, notes
- 2026-12-21T20:47:28Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-JSRTDV
- 2026-12-21T21:52:55Z plan-loop to-plan → planning
