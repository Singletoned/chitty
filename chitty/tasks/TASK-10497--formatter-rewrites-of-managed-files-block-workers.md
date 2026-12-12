---
title: Formatter rewrites of managed files block workers
status: planning
labels:
  - owner:plan-loop
priority: low
created: 2026-12-12
moved_from: TASK-K6XD2H
---

## Description

In taidy, TASK-33 (switch the Markdown formatter to mdformat) sat in `blocked` for a week. Its `make check` needed `make format` to reformat Chitty's block in `AGENTS.md` and several ticket files. A maintainer note on the ticket said to do this, but the work guide says never to edit Chitty's block in `AGENTS.md` on a ticket branch and never to hand-edit ticket files, so the worker blocked it.

Outcome: a project formatter's mechanical rewrite of Chitty-managed files never blocks a ticket. Options for the planner: the work guide allows such rewrites, or Chitty writes those files in a form the common Markdown formatters leave alone (as TASK-10448 did for `chitty.toml` comments). Prefer the option that needs no agent judgement.

Also seen: `chitty land` on a `hotfix/` branch failed on a legacy `owner` key in an unrelated ticket file, fixed with `chitty fix`. Split that into its own ticket if it still happens on current `main`.

## Notes

### 2026-12-12T21:48:23Z golden-jade-jay

Suggestion origin: taidy

## History

- 2026-12-12T21:48:22Z golden-jade-jay → backlog
- 2026-12-12T21:48:23Z golden-jade-jay: changed notes
- 2026-12-12T21:50:46Z golden-jade-jay: changed title, priority, description
- 2026-12-12T21:50:46Z golden-jade-jay backlog → to-plan
- 2026-12-12T21:50:57Z golden-jade-jay: renumbered from TASK-K6XD2H
- 2026-12-12T23:12:45Z plan-loop: changed owner
- 2026-12-12T23:12:45Z plan-loop to-plan → planning
