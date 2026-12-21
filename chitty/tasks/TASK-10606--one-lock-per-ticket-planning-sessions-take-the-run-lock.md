---
title: 'One lock per ticket: planning sessions take the run lock'
status: todo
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
