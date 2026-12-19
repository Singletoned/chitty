---
title: 'Recall: apply marks at run start'
status: todo
labels:
  - epic:recall
depends_on:
  - TASK-10501
created: 2026-12-18
moved_from: TASK-SP5BT2
---

## Description

Recall marks (TASK-10501) are otherwise applied only by the session holding the ticket. A mark left by a run that died, or for a ticket whose newest copy sits on a branch with no session, would never apply.

Change: every `chitty run`, in every mode, applies every pending mark not held by a session, with TASK-10501's operation, before pending landings and ticket selection. Plan-only runs (`run_plan`, called from `src/chitty/cli.py`) do it too; mixed runs reach it through `run()`. If the operation reports failures, the run stops with a non-zero exit after it (each mark kept or deleted as that operation decides). Where `run()` reports failures through `error_reporter` (`report_error` in `src/chitty/run.py`) it reports this one too; plan-only runs report no errors today, and this ticket does not add that.

Out of scope: applying marks when a session exits (separate tickets).

## Acceptance Criteria

- [ ] `tests/test_recall.py::test_run_applies_recalls_first`: with marks for unheld tickets in `doing` (with a branch), `done` on a branch (awaiting landing) and `planning` (with a plan worktree), `chitty run` and `chitty run --mode plan` each recall all three before landing or selection: the `done` ticket is not landed and no work agent starts for the `doing` ticket.
- [ ] `tests/test_recall.py::test_run_recall_failure_reported`: a mark whose ticket worktree has uncommitted changes makes `chitty run` and `chitty run --mode plan` exit non-zero naming the paths, start no agent and keep that mark; `chitty run` also calls `error_reporter` once.

## History

- 2026-12-18T08:48:31Z plan-loop → planning
- 2026-12-18T08:49:30Z plan-loop planning → cold-read
- 2026-12-18T08:50:25Z plan-loop: cold read
- 2026-12-18T08:50:32Z plan-loop cold-read → planning
- 2026-12-18T08:53:26Z plan-loop: changed description, acceptance criteria
- 2026-12-18T08:54:32Z plan-loop planning → cold-read
- 2026-12-18T08:55:09Z plan-loop: cold read
- 2026-12-18T08:55:12Z plan-loop cold-read → planning
- 2026-12-18T08:57:36Z plan-loop: changed description, acceptance criteria
- 2026-12-18T08:58:28Z plan-loop planning → cold-read
- 2026-12-18T08:59:09Z plan-loop: cold read
- 2026-12-18T08:59:11Z plan-loop cold-read → planning
- 2026-12-18T09:08:37Z plan-loop planning → to-approve
- 2026-12-18T09:08:51Z plan-loop: renumbered from TASK-SP5BT2
- 2026-12-18T15:15:27Z human to-approve → todo
- 2026-12-19T19:06:39Z tidy-yellow-vole: changed owner
