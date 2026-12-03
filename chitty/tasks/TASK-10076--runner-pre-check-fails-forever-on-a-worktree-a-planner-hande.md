---
title: Runner pre-check fails forever on a worktree a planner handed back with failing WIP
status: planning
labels:
  - epic:TASK-10149
owner: plan-loop
created: 2026-11-27
---

## Description

TASK-651 (2026-11-26): a planner moved it error -> todo with the note "Partial, uncommitted work is in this worktree... revert the edit to `tests/test_next.py`". At the next pickup `_run_check` in `src/chitty/run.py` ran `make check` before starting the agent; the uncommitted `tests/test_next.py` edit fails `test_run_review_compares_only_tool_chitty_in_pyproject`, so the ticket went straight back to `error` ("the worktree had uncommitted changes before the check") without any agent session. It will do so on every retry.

The planner note and the runner disagree: the note assumes the worker will fix the WIP, but the pre-check refuses to start the worker. Either (a) the guides tell whoever returns a ticket to `todo` to commit passing WIP or discard it first, or (b) when the worktree has uncommitted changes the runner starts the agent anyway with the check output in the prompt. (a) is simpler.

## Notes

Suggestion origin: chitty

## History

- 2026-11-27T08:49:15Z mellow-amber-wren → backlog
- 2026-11-27T08:49:16Z mellow-amber-wren: changed notes
- 2026-11-30T20:29:27Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:42:04Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:25Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T10:48:09Z plan-loop: changed owner
- 2026-12-03T10:48:09Z plan-loop to-plan → planning
