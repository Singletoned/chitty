---
title: Decide the rules for configurable statuses
status: dropped
labels:
  - untestable
  - epic:TASK-607
  - owner:plan-loop
created: 2026-11-23
---

## Description

Settle with the person, then record in `docs/plan/` (and update `docs/plan/non-goals.md`), the rules for configurable statuses before building them. Points to decide, with the suggestion's proposals:

- Workflows: custom statuses only with `workflow = "tickets"`; `workflow = "runner"` keeps the built-in set (or requires a superset), because the runner relies on `todo`, `doing`, `review`, `done`, `blocked`, `planning` and `error`.
- Which statuses count as finished for dependencies, `archive` and default `list` filtering, for example `closed_statuses = ["done", "dropped"]`.
- The status a new ticket gets, and how `-s` choices are validated once they come from config.
- List glyphs and five-letter abbreviations for custom statuses: derived, or set in config.
- How this relates to TASK-599 (a built-in `dropped` status).

Then split the build into small tickets under TASK-607.

## Summary

Every repository gets Chitty's fixed list of twelve statuses. A personal todo
repository that wants `open`, `waiting`, `done` and `dropped` cannot have them,
and `docs/plan/non-goals.md` still lists configurable statuses as a non-goal.


Settle the rules below with you, record them in `docs/plan/config.md` and
`docs/plan/task-file.md`, remove the line from `non-goals.md`, then split the
build into small tickets under TASK-607.


The status names are hard-coded in about 60 rules across `store.py` and
`run.py`: for example `done` needs `review`, `blocked` needs a note, and a
dropped ticket needs a Summary. Settling which of these rules carry over
before any code is written keeps the build tickets small and stops each one
re-arguing the design. The alternative, building the feature and finding the
rules as we go, would spread the decisions across several reviews.

## History

- 2026-11-23T10:40:43Z witty-russet-gannet → backlog
- 2026-12-01T16:42:01Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-07T21:37:02Z plucky-ebony-falcon: changed owner
- 2026-12-07T21:44:13Z plan-loop: changed owner
- 2026-12-07T21:44:13Z plan-loop to-plan → planning
- 2026-12-09T22:58:31Z human: changed summary
- 2026-12-09T22:58:31Z human planning → dropped
