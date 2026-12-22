---
title: 'One lock per ticket: planning sessions take the run lock'
status: done
depends_on:
  - TASK-10601
created: 2026-12-21
---

## Description

A ticket has two locks, and neither excludes the other:

- `run_lock` in `src/chitty/locks.py`, held by work, review and error runs.
- `hold_session_lock` in `src/chitty/planning.py`, held by the plan loop and by `chitty join` on a planning session.

Only ticket status keeps a planner and a worker apart. If the status changes while a planning session is open, a run can start on the same ticket. Code that asks whether a ticket is busy must check both locks. No clash has been seen.

### Change

Planning sessions take the run lock, with a new mode `plan` and the actor `plan-loop`. Remove `hold_session_lock` and every check of `chitty/plan/<ID>.lock`. Records and `.session` files stay in `chitty/plan/`.

- Everything that checks the run lock, such as `chitty run` and `chitty show`, then treats a ticket with an open planning session as locked, until the session ends. This is new.
- If a run holds the lock, the plan loop acts as it does for a locked session after `TASK-10601`, and `chitty join` on a planning session exits 1 with the `TicketLocked` message.
- Edits and recalls on `main` during a planning session work as they do after `TASK-10601`, with the same refusal message. The warning from `run_warning` in `src/chitty/store.py` must not name the work branch `task-<n>`, which a planning session does not use.

Update the text on locks in `docs/plan/next-action-and-runner.md`, `docs/plan/pipeline-and-feedback.md`, `docs/plan/cli.md` (`join`) and the top of `src/chitty/locks.py`.

### Out of scope

- Keeping the lock when an agent outlives a killed plan loop (`TASK-10605`).
- `chitty join` on a work session, which takes no lock.
- Planning sessions started before the upgrade, which the new code does not see. Stop them before upgrading.

No property test: the lock modes and the commands that check them are a small fixed set.

## Acceptance Criteria

- [ ] New test `tests/test_planning.py::test_joined_session_locks_ticket`: from inside a `chitty join` planning session on a `todo` ticket, `chitty run --ticket <ID>` refuses the ticket as already being run, and `chitty show <ID> --json` gives `running` with mode `plan`. After the session exits, `running` is null. Fails today because the run lock is free.
- [ ] New test `tests/test_planning.py::test_run_lock_stops_planning`: while a process holds the run lock of the only ticket in mode `work`, `chitty run --mode plan` exits 3 without starting an agent, in three cases: a new `to-plan` ticket, an answered session and an interrupted session. Fails today because planning ignores the run lock.
- [ ] New test `tests/test_planning.py::test_run_lock_stops_join`: with a planning record, while a process holds the ticket's run lock in mode `work`, `chitty join <ID>` exits 1 and names that process. Fails today because `join` ignores the run lock.
- [ ] New test `tests/test_edit_warnings.py::test_planning_session_edit_on_main`: while the run lock is held in mode `plan`, `chitty edit` on `main` by another actor prints the `run_warning` warning, without the branch name `task-1`, and then refuses with a message that a planning session holds the ticket. Fails today because the warning names `task-1` and the message says a run holds the ticket.
- [ ] Regression tests: `tests/test_planning.py`, `tests/test_recall.py` (including `test_planning_session_recall`), `tests/test_run_lock.py` and `tests/test_edit_warnings.py` pass, with tests that used `hold_session_lock` now taking the run lock in mode `plan`. `tests/test_planning.py::test_session_lock` goes with the function it tests.

## Plan

Replace planning session locks with ticket run locks in plan mode, adapt contention and edit warnings, add failing-first integration tests, update lock documentation, and run the specified regression suites and checks.

## Notes

### 2026-12-22T14:32:56Z quick-violet-otter

The six new test cases fail against the pre-change checkout: joined session reports no running lock, all three planning cases start or attempt work, join ignores the run lock, and the warning names task-1. All six pass with the changes.

### 2026-12-22T14:37:29Z quick-violet-otter

The old planning recall contention test hung: it synchronously acquired the run lock while the same planning session already held it. Removed that obsolete two-lock scenario; retained dirty-worktree recall coverage. The earlier four-suite run timed out there.

### 2026-12-22T14:44:55Z quick-violet-otter

Review check ran all 2343 tests successfully but rejected coverage 94.18% below the 94.23% baseline. Restored recall-contention coverage by taking the competing run lock after the session releases it, exercising the real race without deadlock.

### 2026-12-22T14:49:05Z quick-violet-otter

The second full run passed 2345 tests but coverage was still 94.21%, below 94.23%; added focused coverage for incomplete plan-lock metadata.

### 2026-12-22T15:28:03Z tidy-quartz-otter

Reviewed: shared planning run locks and contention handling verified.
1: pass - test_joined_session_locks_ticket passes; on the merge base it fails because running is null.
2: pass - test_run_lock_stops_planning passes for new, answered and interrupted; on the merge base all three attempt planning and fail instead of exiting 3.
3: pass - test_run_lock_stops_join passes; on the merge base join exits 0 instead of 1.
4: pass - test_planning_session_edit_on_main passes; on the merge base the warning contains task-1 and the refusal says a run holds the ticket.
5: pass - the four specified pytest files passed (201 tests); make check passed.

## Summary

Planning sessions and joins now share ticket run locks in plan mode; contention, recall and edit warnings use the same lock. Updated documentation and regression coverage. Six new cases failed before the fix and pass after it; the four requested suites passed (196 tests), and make check passed.

## History

- 2026-12-21T21:54:42Z able-hazel-newt → to-plan
- 2026-12-21T23:00:41Z plan-loop to-plan → planning
- 2026-12-21T23:05:21Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-21T23:05:32Z plan-loop planning → cold-read
- 2026-12-21T23:06:02Z plan-loop: cold read
- 2026-12-21T23:06:04Z plan-loop cold-read → planning
- 2026-12-21T23:06:18Z plan-loop: changed description, acceptance criteria
- 2026-12-21T23:06:23Z plan-loop planning → cold-read
- 2026-12-21T23:06:59Z plan-loop: cold read
- 2026-12-21T23:07:01Z plan-loop cold-read → planning
- 2026-12-21T23:07:27Z plan-loop: changed description, acceptance criteria
- 2026-12-21T23:07:31Z plan-loop planning → cold-read
- 2026-12-21T23:08:04Z plan-loop: cold read
- 2026-12-21T23:08:06Z plan-loop cold-read → planning
- 2026-12-21T23:08:16Z plan-loop: changed description, acceptance criteria
- 2026-12-21T23:08:18Z plan-loop planning → cold-read
- 2026-12-21T23:09:00Z plan-loop: cold read
- 2026-12-21T23:09:02Z plan-loop cold-read → planning
- 2026-12-21T23:09:14Z plan-loop: changed owner
- 2026-12-21T23:09:14Z plan-loop planning → to-approve
- 2026-12-21T23:27:09Z human to-approve → todo
- 2026-12-22T14:13:01Z quick-violet-otter todo → doing
- 2026-12-22T14:16:49Z quick-violet-otter: ran work with agent_command
- 2026-12-22T14:17:04Z quick-violet-otter: wrote the plan
- 2026-12-22T14:32:56Z quick-violet-otter: changed notes
- 2026-12-22T14:37:29Z quick-violet-otter: changed notes
- 2026-12-22T14:40:55Z quick-violet-otter: changed summary
- 2026-12-22T14:44:55Z quick-violet-otter: changed notes
- 2026-12-22T14:49:05Z quick-violet-otter: changed notes
- 2026-12-22T14:52:09Z quick-violet-otter: changed owner
- 2026-12-22T14:52:09Z quick-violet-otter doing → review
- 2026-12-22T15:17:11Z tidy-quartz-otter: ran review with agent_command
- 2026-12-22T15:28:03Z tidy-quartz-otter: changed notes
- 2026-12-22T15:28:03Z tidy-quartz-otter review → done
