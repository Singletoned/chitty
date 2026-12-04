---
title: Test the `configured main branch has no tip` error from `ticket_source`
status: done
created: 2026-11-21
---

## Description

`ticket_source` (`src/chitty/ticket_source.py:52-53`) raises `` ChittyError("configured main branch `<main_branch>` has no tip") `` when a ticket has no ticket-branch candidate, the checkout is not on `main_branch` (and not a planning branch holding a working copy of that ticket), and `main_branch` has no commit. `tests/test_property_ticket_source.py` already covers this pure branch with Hypothesis, so no new property test is needed; this ticket adds real-Git integration coverage through `Repo.source_copy` and `chitty show`.

### Scope

- Test-only change in `tests/test_source_copy_errors.py` on `TestSourceCopyErrors`:
  - Commit `TASK-1` on a repository whose only integration branch is `master` (default `main_branch = "main"` has no commit) and check out `task-2` (another ticket's branch, so `Repo.planning_branch()` and `Repo.own_ticket_branch(TASK-1)` both return `None`) with no `task-1` branch.
  - Verify `Repo.open(self.root).source_copy(TaskId.parse("TASK-1"))` raises `ChittyError` containing `` configured main branch `main` has no tip `` and `self.run_cli("show", "TASK-1", exit_code=1).stderr` contains the same message.

### Out of scope

- Changing production code in `src/chitty/ticket_source.py` or `src/chitty/store.py`, or testing other CLI commands.

## Acceptance Criteria

- [x] `tests.test_source_copy_errors.TestSourceCopyErrors.test_missing_main_branch_tip` verifies on a real Git repo with `TASK-1` committed on `master` (no `main` or `task-1` branch, default `main_branch = "main"`) checked out on `task-2` that `Repo.open(self.root).source_copy(TaskId.parse("TASK-1"))` raises `ChittyError` containing `` configured main branch `main` has no tip `` and `self.run_cli("show", "TASK-1", exit_code=1).stderr` contains `` configured main branch `main` has no tip ``. Regression tests: `make check` passes.

## Plan

Create a real Git fixture with the committed ticket on master and checkout task-2, then assert the missing main tip error through both Repo.source_copy and chitty show. Run formatting and make check before committing.

## Notes

Reviewed: Test coverage and full diff checked.
1: pass - The real Git fixture exercises both source_copy and show; make check passed (1467 tests). In a temporary merge-base worktree, replacing the error message with an injected fault made the focused pytest fail for source_copy; rerunning with that assertion removed also failed for show, confirming both assertions detect the fault.

## Summary

Added real-Git regression coverage for the missing main branch tip through Repo.source_copy and chitty show. Focused test and make check pass.

## History

- 2026-11-21T09:12:33Z nimble-umber-gannet → backlog
- 2026-11-29T10:46:11Z zesty-teal-gannet backlog → planning
- 2026-11-29T10:47:17Z zesty-teal-gannet: replaced notes; changed description, acceptance criteria
- 2026-11-29T10:47:17Z zesty-teal-gannet planning → cold-read
- 2026-11-29T10:50:07Z zesty-teal-gannet: changed description, acceptance criteria
- 2026-11-29T10:50:07Z zesty-teal-gannet cold-read → planning
- 2026-11-29T10:50:28Z zesty-teal-gannet planning → cold-read
- 2026-11-29T10:52:00Z zesty-teal-gannet cold-read → planning
- 2026-11-29T10:52:26Z zesty-teal-gannet planning → todo
- 2026-11-29T12:56:23Z mellow-white-kestrel todo → doing
- 2026-11-29T13:01:59Z mellow-white-kestrel: wrote the plan
- 2026-11-29T13:08:32Z mellow-white-kestrel: changed summary; ticked acceptance criteria
- 2026-11-29T13:15:20Z mellow-white-kestrel doing → review
- 2026-11-29T13:28:46Z eager-umber-marten: changed notes
- 2026-11-29T13:28:46Z eager-umber-marten review → done
