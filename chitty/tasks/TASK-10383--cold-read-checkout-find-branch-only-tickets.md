---
title: 'Cold-read checkout: find branch-only tickets'
status: todo
created: 2026-12-06
moved_from: TASK-AXEAPZ
---

## Description

`chitty guide cold-read <ID>` and `chitty cold-read <ID>`, run in the main checkout, refuse a ticket that exists only on a branch: `Error: no task <ID> in <main>/chitty/tasks`. Every ticket added while planning lives only on its plan branch until it lands, so a reader started from main, as `.claude/agents/cold-reader.md` does, cannot read any new ticket. On 2026-12-06 a reader stopped on this error for a new ticket.

In `cold_read_checkout` in `src/chitty/store.py`, check `repo.exists(task_id)` first. When it is false, skip the `find_for_show` status check and go straight to the existing search of `repo.branch_changes(task_id)` for `cold-read` worktrees, which already lists branch copies when main has none. Keep the existing errors for several matches, and for zero matches when this checkout has a copy (`<ID> is <status> in this checkout, not cold-read; ...`). For zero matches with no copy here, raise `<ID> has no copy in this checkout and is not cold-read in any worktree; run this in the main checkout or where it is cold-read` (`branch_changes` only searches from main).

Out of scope: how `chitty show` and other commands treat branch-only tickets.

## Acceptance Criteria

- [ ] Extend the Hypothesis test `tests/test_guide_cold_read.py::test_finds_plan_worktree` to also draw whether `main` has the ticket. When it does not, the ticket file is created only inside each worktree, never in the main checkout's working tree. Property: whenever exactly one worktree copy is `cold-read`, `chitty guide cold-read TASK-1` in the main checkout prints that worktree in its "Work in" line; with none, it exits 1 with the "is <status> in this checkout, not cold-read" error if main has a copy and the "has no copy in this checkout" error if not; with several, it names them all. Today it fails with `no task TASK-1` when main has no copy.

## History

- 2026-12-06T15:01:03Z plan-loop → planning
- 2026-12-06T15:01:12Z plan-loop planning → cold-read
- 2026-12-06T15:03:06Z plan-loop: changed description, acceptance criteria
- 2026-12-06T15:03:06Z plan-loop cold-read → planning
- 2026-12-06T15:03:13Z plan-loop: renumbered from TASK-AXEAPZ
- 2026-12-06T15:03:28Z plan-loop planning → to-approve
- 2026-12-06T17:28:43Z human: changed owner
- 2026-12-06T17:28:43Z human to-approve → todo
