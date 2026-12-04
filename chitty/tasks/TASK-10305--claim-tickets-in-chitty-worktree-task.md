---
title: Claim tickets in `chitty worktree task`
status: done
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10326
  - TASK-10327
created: 2026-12-03
moved_from: TASK-HRT4V8
---

## Description

`chitty run` claims a `todo` ticket by setting `doing` on its branch, and holds the run lock while its agent works. `chitty worktree task <ID>` (`create_worktree` in `src/chitty/run.py`) only makes the worktree and runs setup, releasing the lock when setup ends. A plain run picks up unowned `doing` tickets but skips owned ones (`skip_reason` in `src/chitty/selection.py`). So nothing stops `chitty run` taking over work that someone started by hand.

The person decided (2026-12-04): `chitty worktree task` claims a `todo` or `doing` ticket by setting `doing` with the owner `actor()` (`src/chitty/actor.py`; a person with `CHITTY_ACTOR=human` gets `human`). The owner is cleared when the ticket enters `review` (`TASK-10326`), so the runner then reviews it as usual.

In `create_worktree`, after the rebase (`TASK-10327`) and before setup, while the run lock is held, edit the ticket on the branch with `Repo(worktree, main_repo.config).edit(...)`, as the runner does in `_run_ticket_with_log`: `Edit(status="doing", owner=<actor>, skip_verdicts=True, skip_current_version=True)` for `todo`, and the same without `status` for `doing`. Autocommit commits it on the ticket branch. `chitty next` in the main checkout reads the ticket branch's newer copy (`Repo._choose_source` in `src/chitty/store.py`), so it sees the owner (unless `main` also changed that ticket file since the branch split). Any other status (`review`, `blocked`, `error`, `to-plan`, and so on) is left as it is.

- Call `actor()` before making the worktree, so a shell with no actor fails with `actor()`'s error and changes nothing, just as `chitty edit` does. This replaces the `TASK-10236` decision that the command needs no actor. `tests/test_worktree_command.py::test_task_creates_and_sets_up` removes `CHITTY_ACTOR`, so change it to set one.
- The claim replaces any existing owner. A run that holds the lock still makes the command refuse.

Update `docs/plan/cli.md` (`worktree` section) and the `chitty worktree task` paragraph in `README.md` to say it claims the ticket.

Out of scope: clearing the owner (`TASK-10326`); rebasing (`TASK-10327`); guide wording.

## Acceptance Criteria

- [x] New test `tests/test_worktree_command.py::test_task_claims_ticket`, parametrized over the starting status (`todo`, `doing`, `blocked`, `error`): with `CHITTY_ACTOR=agent-a`, after `chitty worktree task 1`, a `todo` or `doing` ticket is `doing` with owner `agent-a` on the `task-1` branch, and `chitty next` in the main checkout no longer selects it; a `blocked` or `error` ticket is unchanged. Parametrized, not a property test: the statuses are a small fixed set and the command runs real Git.
- [x] New test `tests/test_worktree_command.py::test_task_without_actor_changes_nothing`: with no `CHITTY_ACTOR` (the fixture's isolated environment has no session identity), `chitty worktree task 1` on a `todo` ticket exits 1 with `cannot determine actor`, and creates no branch or worktree.
- [x] Regression tests: `tests/test_worktree_command.py` passes, with `test_task_creates_and_sets_up` setting `CHITTY_ACTOR` and `test_task_reuses_branch_and_worktree` changed to expect the claim commit on top of the work commit.

## Plan

Validate the actor before creating a worktree; claim todo and doing tickets on their branch after rebase under the run lock. Add real-Git regression tests, update the worktree documentation, and run checks.

## Notes

### 2026-12-04T20:59:24Z tidy-quartz-kestrel

Before the fix, the new todo and doing claim cases and the no-actor case failed as expected; the blocked case exposed a test setup requirement for a reason note.

### 2026-12-04T21:08:00Z daring-zinc-raven

Reviewed: Claiming worktrees meets the criteria.
1: pass - test_task_claims_ticket passes all four statuses; at merge base with branch tests, todo failed on status and doing failed on owner, while blocked and error passed.
2: pass - test_task_without_actor_changes_nothing passes; at merge base the command exited 0 rather than 1 and created a worktree.
3: pass - .venv/bin/pytest tests/test_worktree_command.py -q: 41 passed; make check passed.

## Summary

Task worktree creation now requires an actor and claims todo or doing tickets after rebase, replacing any owner. Added real-Git coverage and updated documentation. make check, the worktree tests, and make test pass.

## History

- 2026-12-03T20:26:17Z plan-loop → to-plan
- 2026-12-03T20:26:45Z plan-loop: renumbered from TASK-HRT4V8
- 2026-12-04T09:16:23Z plan-loop: changed owner
- 2026-12-04T09:16:23Z plan-loop to-plan → planning
- 2026-12-04T11:59:56Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-04T12:00:14Z plan-loop planning → cold-read
- 2026-12-04T12:01:58Z plan-loop: changed description, acceptance criteria
- 2026-12-04T12:02:32Z plan-loop cold-read → to-approve
- 2026-12-04T19:55:18Z human: changed owner
- 2026-12-04T19:55:18Z human to-approve → todo
- 2026-12-04T20:56:47Z tidy-quartz-kestrel todo → doing
- 2026-12-04T20:58:50Z tidy-quartz-kestrel: wrote the plan
- 2026-12-04T20:59:24Z tidy-quartz-kestrel: changed notes
- 2026-12-04T21:02:18Z tidy-quartz-kestrel: changed summary
- 2026-12-04T21:04:06Z tidy-quartz-kestrel: changed owner
- 2026-12-04T21:04:06Z tidy-quartz-kestrel doing → review
- 2026-12-04T21:08:00Z daring-zinc-raven: changed notes; ticked acceptance criteria
- 2026-12-04T21:08:00Z daring-zinc-raven review → done
