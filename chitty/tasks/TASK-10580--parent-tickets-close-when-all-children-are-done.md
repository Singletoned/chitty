---
title: 'Parent tickets: close when all children are done'
status: planning
priority: medium
created: 2026-12-21
moved_from: TASK-J9G6KR
---

## Description

TASK-10513 is a parent (label `+parent`, `depends_on` its children) with no work of its own. Its description told the reader to close it once every child was `done` or `dropped`, by moving it to `backlog` and then `done`, because `done` is refused from other statuses ("requires -s review first"). Instead, once its dependencies cleared, the plan loop picked it up as `to-plan` work, and it ended up `blocked` (for an unrelated reason) with all six children done.

Need: a deterministic step (in the runner, or `chitty edit` when the last child lands) that sets a `+parent` ticket to `done` once every `depends_on` child is `done` or `dropped`, and keeps such tickets out of the plan loop. Then parent descriptions no longer need manual closing instructions.

## Notes

### 2026-12-21T20:41:54Z quick-zinc-ibis

Suggestion origin: chitty

## History

- 2026-12-21T20:41:54Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:54Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:51Z quick-zinc-ibis: changed title, priority
- 2026-12-21T20:47:51Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-J9G6KR
- 2026-12-21T22:13:58Z plan-loop to-plan → planning
