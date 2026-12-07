---
title: Show what is dirty when a handoff is refused for a dirty worktree
status: dropped
labels:
  - epic:TASK-10149
  - owner:plan-loop
created: 2026-11-25
---

## Description

From TASK-C9HGE5 (echonomicon `TASK-213`, folded into `TASK-676` on 2026-11-25 and split out here): a reused worktree held a whitespace-only `chitty.toml` change from an earlier session's formatter, so the worker's move to `review` was refused at handoff for uncommitted changes the worker had not made. Suggestions: show the dirty diff (or at least each path and whether it is staged) in the refusal, and report tracked changes already present when a session starts, so the worker knows they are not its own.

## Summary

The main fix this ticket asks for is already in the code. Every refusal for a dirty worktree now names each dirty path in backticks: the status-change guard in `src/chitty/store.py` (`require_clean`, since 0.8.0, and at review entry since 2026-11-09), the runner's review block and land refusal in `src/chitty/run.py` (`_block_dirty_review`, the land check), and, since `TASK-676` (Name uncommitted worktree changes when the pre-check fails), the pre-check failure note.

The two remaining suggestions are small extras that nobody has shown a need for. One is to mark which paths are staged or to show the diff, which an agent can already get from `git status` or `git diff`. The other is to report leftover changes when a session starts, which would be a new prompt feature with design choices. I recommend dropping the ticket.

## History

- 2026-11-25T22:35:21Z golden-coral-stoat → backlog
- 2026-11-30T20:29:30Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:56Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:14Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T09:03:52Z plan-loop: changed owner
- 2026-12-03T09:03:52Z plan-loop to-plan → planning
- 2026-12-03T11:40:12Z human: changed summary
- 2026-12-03T11:40:12Z human planning → dropped
