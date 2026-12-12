---
title: 'Recall: planning loop gives the ticket back'
status: dropped
labels:
  - epic:recall
depends_on:
  - TASK-10502
created: 2026-12-12
provisional: true
---

## Description

`chitty edit --recall` (TASK-10502) writes a recall mark for a ticket a planning session holds, and refuses moving it into `to-approve` or `todo`. Nothing yet gives it to the person who recalled it.

Change: the planning loop (`run_plan` in `src/chitty/planning.py`) checks for a mark on its ticket after every planning-agent invocation, new or resumed, before any other handling, including a non-zero exit or a missing record. It also applies, at the start of each planning run, every pending mark for a `planning` ticket that no planning session holds; this covers a mark written just as a session ended.

Applying a mark: the ticket on `main` becomes `planning`, owned by the actor in the mark's note, with that note and a note naming the plan worktree and branch, which are kept so the person can look at, land or discard the plan. The ticket's planning record is removed (it no longer waits for approval), then the mark. Split-off tickets and their records are left alone. If the agent had already landed the ticket as `to-approve` or `todo`, it is on `main` and is taken back the same way.

## Acceptance Criteria

- [ ] `tests/test_planning.py::test_plan_loop_applies_recall`: with a fake planning agent and a recall recorded during its session, for a new session that succeeds, one that exits non-zero, and a resumed session, the ticket ends `planning` on `main`, owned by the recaller, with the recall note and a note naming the kept worktree and branch; its record and the mark are gone. In the success case a split-off ticket's record is kept.
- [ ] `tests/test_planning.py::test_plan_loop_late_recall`: a mark for an unheld `planning` ticket (written after its session ended, with the ticket left `to-approve` or `todo` on `main` by the agent) is applied at the start of the next planning run as above.

## Summary

Folded into TASK-10501: one `apply_recalls` sweep serves the runner and the planning loop.

## History

- 2026-12-12T23:39:40Z plan-loop → planning
- 2026-12-12T23:39:57Z plan-loop planning → cold-read
- 2026-12-12T23:40:17Z plan-loop: cold read
- 2026-12-12T23:40:18Z plan-loop cold-read → planning
- 2026-12-12T23:41:03Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:41:16Z plan-loop planning → cold-read
- 2026-12-12T23:41:55Z plan-loop: cold read
- 2026-12-12T23:41:56Z plan-loop cold-read → planning
- 2026-12-12T23:42:33Z plan-loop: changed summary
- 2026-12-12T23:42:33Z plan-loop planning → dropped
