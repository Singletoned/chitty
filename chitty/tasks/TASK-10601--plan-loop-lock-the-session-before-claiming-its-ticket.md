---
title: 'Plan loop: lock the session before claiming its ticket'
status: done
labels:
  - bug
priority: high
difficulty: low
created: 2026-12-21
moved_from: TASK-F4WHVZ
---

## Description

`_run_plan` in `src/chitty/planning.py` takes a ticket's planning session lock (`hold_session_lock`) too late. It first deletes the ticket's `.session` file, sets the ticket to `planning` and makes the worktree. If another process holds the lock, for example a second plan loop whose session is just finishing, it then stops with a `RuntimeError`, leaving the ticket in `planning` and the other session's `.session` file gone.

Take the lock as soon as the loop has chosen the ticket, before changing anything, and hold it until `_run_plan` has finished with the session, as today. Do not wait for it. If another process holds it, leave the ticket, its `.session` file, branch and worktree alone and raise `NoNextTicket` with a message that the ticket's session is locked, so `chitty run` exits 3 and a later run tries again. Do not block the ticket: the lock clears without a person.

The loop's own `chitty edit` commands on `main`, which claim or block the ticket, now run while the lock is held. `Repo.edit` in `src/chitty/store.py` refuses any edit on `main` while a planning session holds the ticket, so allow edits there by the actor `plan-loop`. Every plan loop and planning agent shares that actor, so any of them may edit the ticket; accept that. Other actors are still refused.

Out of scope: choosing another ticket when the first one is locked; the other users of the lock.

No property test: there is one fixed sequence of steps, with the lock held or free.

## Acceptance Criteria

- [ ] New test `tests/test_planning.py::test_run_plan_leaves_locked_ticket`: with a `to-plan` ticket that has a `.session` file, while the test holds its session lock, `chitty run --mode plan` exits 3 and says the session is locked. The ticket stays `to-plan`, the `.session` file is unchanged, and no `plan/loop-task-1` branch exists. Fails today because the ticket moves to `planning`.
- [ ] New test `tests/test_planning.py::test_run_plan_holds_lock_throughout`: during `chitty run --mode plan`, both the configured `setup` command (which runs while the worktree is made) and the planning agent find the ticket's session lock held. Fails today because the lock is free during `setup`.
- [ ] New test `tests/test_edit_warnings.py::test_planning_lock_allows_plan_loop_edit`: while a planning session holds the ticket's lock, `chitty edit` on `main` succeeds with `CHITTY_ACTOR=plan-loop` and is refused for another actor. Fails today because both are refused.
- [ ] Regression tests: the rest of `tests/test_planning.py`.

## Plan

Add three focused regression tests and confirm they fail; acquire the session lock before claiming or preparing a selected ticket, permit plan-loop edits under that lock, then run planning regression tests and checks.

## Notes

### 2026-12-21T23:46:48Z calm-russet-urchin

Before fix: all three new tests fail: locked run raises RuntimeError after claiming, setup finds lock free and blocks preparation, and plan-loop edit is refused.

### 2026-12-22T00:40:05Z jolly-maroon-zander

Reviewed: implementation and complete diff inspected; make check passed. Full make test reached 99% but did not finish within 600 seconds.
1: pass - test_run_plan_leaves_locked_ticket passes; on the merge base with the new tests applied, pytest fails with CalledProcessError instead of exit 3.
2: pass - test_run_plan_holds_lock_throughout passes; on the merge base the same test fails with missing markers after setup finds the lock free.
3: pass - test_planning_lock_allows_plan_loop_edit passes; on the merge base it fails because the plan-loop edit exits 1 with a planning session error.
4: pass - .venv/bin/python -m pytest -q tests/test_planning.py tests/test_edit_warnings.py: 108 passed.

## Summary

Acquired the planning session lock before claiming or preparing a ticket; locked sessions now exit 3 unchanged, and plan-loop can edit while holding the lock. Added three regression tests; all failed before the fix and pass after it. Planning and edit-warning suites: 108 passed. make check passed.

## History

- 2026-12-21T21:18:21Z plan-loop → planning
- 2026-12-21T21:18:40Z plan-loop planning → cold-read
- 2026-12-21T21:19:04Z plan-loop: cold read
- 2026-12-21T21:19:05Z plan-loop cold-read → planning
- 2026-12-21T21:19:28Z plan-loop: changed acceptance criteria
- 2026-12-21T21:19:30Z plan-loop planning → cold-read
- 2026-12-21T21:19:54Z plan-loop: cold read
- 2026-12-21T21:19:55Z plan-loop cold-read → planning
- 2026-12-21T21:20:10Z plan-loop: changed description
- 2026-12-21T21:20:12Z plan-loop planning → cold-read
- 2026-12-21T21:20:46Z plan-loop: cold read
- 2026-12-21T21:20:47Z plan-loop cold-read → planning
- 2026-12-21T21:21:37Z plan-loop planning → to-approve
- 2026-12-21T21:21:43Z plan-loop: renumbered from TASK-F4WHVZ
- 2026-12-21T21:21:55Z plan-loop: changed owner
- 2026-12-21T23:05:23Z plan-loop: changed description
- 2026-12-21T23:06:20Z plan-loop to-approve → planning
- 2026-12-21T23:06:23Z plan-loop planning → cold-read
- 2026-12-21T23:06:46Z plan-loop: cold read
- 2026-12-21T23:06:48Z plan-loop cold-read → planning
- 2026-12-21T23:07:29Z plan-loop: changed description, acceptance criteria
- 2026-12-21T23:07:31Z plan-loop planning → cold-read
- 2026-12-21T23:08:00Z plan-loop: cold read
- 2026-12-21T23:08:01Z plan-loop cold-read → planning
- 2026-12-21T23:09:11Z plan-loop: changed owner
- 2026-12-21T23:09:11Z plan-loop planning → to-approve
- 2026-12-21T23:29:19Z human to-approve → todo
- 2026-12-21T23:40:44Z calm-russet-urchin todo → doing
- 2026-12-21T23:45:45Z calm-russet-urchin: ran work with agent_command
- 2026-12-21T23:45:54Z calm-russet-urchin: wrote the plan
- 2026-12-21T23:46:48Z calm-russet-urchin: changed notes
- 2026-12-21T23:49:11Z calm-russet-urchin: changed summary
- 2026-12-21T23:52:19Z calm-russet-urchin: changed owner
- 2026-12-21T23:52:19Z calm-russet-urchin doing → review
- 2026-12-22T00:24:12Z jolly-maroon-zander: ran review with agent_command
- 2026-12-22T00:40:05Z jolly-maroon-zander: changed notes
- 2026-12-22T00:40:05Z jolly-maroon-zander review → done
