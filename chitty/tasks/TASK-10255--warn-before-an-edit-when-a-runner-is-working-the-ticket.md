---
title: Warn before an edit when a runner is working the ticket
status: done
labels:
  - bug
created: 2026-12-02
---

## Description

In circuitry, a planner edited `CIRCUIT-MSAMQ7`'s title, description and criteria on a `plan/` branch while `chitty run` was working it. Chitty warned "runner work or review is in progress" only on the last edit, and only after saving it. Landing those edits would have changed the contract under the running worker.

Decided (the person, 2026-12-04): warn, do not refuse. Revisit a refusal only if this recurs.

### Today

- Only `Repo.edit_planning` (`src/chitty/store.py`) checks `locks.holder`, so edits on `main` (`Repo.edit`, including `--human`) never warn.
- `_warn_active` in `src/chitty/cli.py` prints after the write, so a refused edit shows nothing.
- It warns even when the holder is the caller (`holder["you"]`).
- The MCP `edit` and `note` tools (`src/chitty/mcp.py`) drop the flag, so MCP never warns.

### Change

Add `Repo.run_warning(task_id) -> str | None` in `store.py`. It returns `None` when no run lock is held or the record's `you` is true. Otherwise it returns one line naming the ticket, the run's mode and actor (or its `pid` when the record has no `actor`), and its branch: `str(task_id).lower()`, the branch `_worktree` in `src/chitty/run.py` uses. Also name that branch's worktree when `git.worktree_for_branch` finds one.

- CLI `edit` (both paths) and `note`: call it on the original repo right after resolving the ID (before `--human` swaps to another worktree; locks are shared by all worktrees) and echo it to stderr before editing.
- MCP `edit` and `note`: add it to the result's `warnings` (successful calls only).
- Drop the `active` flag from `edit_current` and `edit_planning`, and delete `_warn_active`.

No property test: the inputs are three fixed lock states (none, another actor's, your own), each tested.

Out of scope: refusing the edit; other write commands (`move`, `rename`, `archive`).

## Acceptance Criteria

- [ ] New test `tests/test_edit_warnings.py::test_run_warning_on_main_before_saving`: in the main checkout, while `locks.run_lock` holds `TASK-1` for another actor, `chitty edit TASK-1 --note x`, `chitty edit TASK-1 --human --note x` and `chitty note TASK-1 x` each print a stderr warning that names `TASK-1` and branch `task-1`; and `chitty edit TASK-1` with no options still prints it before failing with "nothing to change".
- [ ] New test `tests/test_edit_warnings.py::test_no_run_warning_for_own_run_or_no_run`: no warning when no lock is held, or when the lock's actor equals `CHITTY_ACTOR` (the worker or reviewer editing its own ticket). Regression test: `tests/test_planning_worktrees.py::test_idle_branch_and_live_runner_lock`, updated to assert the ticket ID and branch rather than the old sentence.
- [ ] New test `tests/test_edit_warnings.py::test_run_warning_on_mcp`: while another actor holds the lock, the MCP `edit` and `note` tools return the same warning in `warnings`.

## Plan

Centralize run-lock warning generation in Repo; show it before CLI edits and attach it to successful MCP results. Add focused lock-state and frontend tests, verify they fail before the fix, then run formatting and checks.

## Notes

### 2026-12-02T15:48:37Z kind-ebony-gannet

Suggestion origin: circuitry

### 2026-12-06T13:47:18Z vivid-quartz-eel

Before the fix, the new CLI and MCP warning tests failed: CLI emitted no warning and MCP returned no warnings. Both pass after the change.

### 2026-12-06T13:49:41Z vivid-quartz-eel

Full review check exposed changed missing-Git autocommit errors; preserved the existing prerequisite error and confirmed the prerequisite grid passes.

### 2026-12-06T13:57:32Z eager-amber-jay

Reviewed: Complete diff inspected; make check and make test passed (1755 tests, 750 subtests).
1: pass - test_run_warning_on_main_before_saving passes; on merge-base with the new test it fails asserting the warning is absent.
2: pass - test_no_run_warning_for_own_run_or_no_run and test_idle_branch_and_live_runner_lock pass; the former also fails when the own-holder suppression is removed in a temporary worktree (unexpected warning).
3: pass - test_run_warning_on_mcp passes; on merge-base with the new test it fails with KeyError: 'warnings'.

## Summary

Run-lock warnings now identify the actor, mode, branch and available worktree before CLI edits, and appear in successful MCP edit and note results. Own runs do not warn. Focused tests and make check pass.

## History

- 2026-12-02T15:48:37Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:37Z kind-ebony-gannet: changed notes
- 2026-12-02T15:51:08Z kind-ebony-gannet: changed labels
- 2026-12-04T11:55:57Z kind-ebony-gannet: changed title, description
- 2026-12-04T11:55:57Z kind-ebony-gannet backlog → to-plan
- 2026-12-04T12:08:06Z plan-loop: changed owner
- 2026-12-04T12:08:06Z plan-loop to-plan → planning
- 2026-12-04T12:09:20Z plan-loop planning → cold-read
- 2026-12-04T12:09:35Z plan-loop: changed description, acceptance criteria
- 2026-12-04T12:10:44Z plan-loop: changed description, acceptance criteria
- 2026-12-04T12:10:44Z plan-loop cold-read → planning
- 2026-12-04T12:11:01Z plan-loop: changed description, acceptance criteria
- 2026-12-04T12:11:01Z plan-loop planning → to-approve
- 2026-12-06T13:15:47Z human: changed owner
- 2026-12-06T13:15:47Z human to-approve → todo
- 2026-12-06T13:41:58Z vivid-quartz-eel todo → doing
- 2026-12-06T13:44:14Z vivid-quartz-eel: wrote the plan
- 2026-12-06T13:47:18Z vivid-quartz-eel: changed notes, summary
- 2026-12-06T13:49:41Z vivid-quartz-eel: changed notes
- 2026-12-06T13:51:31Z vivid-quartz-eel: changed owner
- 2026-12-06T13:51:31Z vivid-quartz-eel doing → review
- 2026-12-06T13:57:32Z eager-amber-jay: changed notes
- 2026-12-06T13:57:32Z eager-amber-jay review → done
