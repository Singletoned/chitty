---
title: '`chitty cold-read`: run the reader in the cold-read checkout'
status: done
created: 2026-12-04
---

## Description

`chitty cold-read <ID>` starts the reader in the wrong checkout. `cold_read()` in `src/chitty/run.py` runs `cold_read_command` with `cwd=repo.root`, the checkout it was called from. Called from the main checkout for a ticket that is `cold-read` in a plan worktree, the reader starts in main, and its `chitty show` prints main's older copy. On 2026-12-04 readers twice reported "no Acceptance Criteria" for tickets that had them this way. Then `repo.record_cold_read` adds the "cold read" History entry to main's copy, not to the copy that was read.

In `cold_read()`, find the checkout with `cold_read_checkout(repo, task_id)` (in `src/chitty/store.py`; `guide()` already uses it for its "Work in" line). Run the reader with that checkout as `cwd`, and record the read with `Repo.open(checkout).record_cold_read(task_id)`.

Out of scope: the guide text; hand-started readers such as `.claude/agents/cold-reader.md` (a separate ticket makes `chitty show` in main point at the newer copy); how `cold_read_checkout` chooses.

No property test: this wires one chosen path into a subprocess call, and `tests/test_guide_cold_read.py::test_finds_plan_worktree` already covers the choice over generated worktree states.

## Acceptance Criteria

- [x] New test `tests/test_cold_read_command.py::test_reader_runs_in_cold_read_worktree`: with the ticket `planning` on committed `main` and `cold-read` committed in one plan worktree, `chitty cold-read TASK-1` run in the main checkout starts the reader with that worktree as its working directory (the reader script records `os.getcwd()`; compare resolved paths) and exits 0. Afterwards the worktree's ticket file has a "cold read" History entry and main's ticket file has none.
- [x] Regression tests: `tests/test_cold_read_command.py` passes.

## Plan

Add an integration regression test with divergent main and plan worktree tickets, confirm it fails, then run and record the reader in the checkout selected by cold_read_checkout. Run formatting, checks and cold-read tests.

## Notes

### 2026-12-06T17:31:52Z zesty-teal-raven

Regression test fails before the fix: reader records the main checkout instead of the plan worktree.

### 2026-12-06T17:39:11Z kind-dusky-wren

Reviewed: implementation and complete diff checked; make check passed.
1: pass - test_reader_runs_in_cold_read_worktree passes; in a temporary merge-base checkout with the test applied and its own environment, .venv/bin/pytest -q tests/test_cold_read_command.py::test_reader_runs_in_cold_read_worktree failed because the reader ran in repo rather than plan-worktree.
2: pass - .venv/bin/pytest -q tests/test_cold_read_command.py: 8 passed, 3 subtests passed.

## Summary

Run the reader and record its successful read in the selected cold-read checkout. Added a worktree regression test, confirmed it fails before the fix, and passed the cold-read command tests and make check.

## History

- 2026-12-04T20:05:28Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:28Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:42Z sunny-fawn-kestrel: changed summary
- 2026-12-04T21:03:42Z sunny-fawn-kestrel backlog → dropped
- 2026-12-04T21:05:39Z sunny-fawn-kestrel: changed notes, summary
- 2026-12-04T21:05:39Z sunny-fawn-kestrel dropped → planning
- 2026-12-04T21:13:00Z sunny-fawn-kestrel: changed title, description
- 2026-12-04T21:13:03Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:13:06Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:13:09Z sunny-fawn-kestrel: replaced notes
- 2026-12-04T21:13:09Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:14:41Z sunny-fawn-kestrel: changed description
- 2026-12-04T21:14:41Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T21:14:44Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:14:44Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:15:27Z sunny-fawn-kestrel: changed description
- 2026-12-04T21:15:27Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T21:15:32Z sunny-fawn-kestrel planning → todo
- 2026-12-04T23:48:01Z able-hazel-puffin todo → doing
- 2026-12-04T23:50:04Z able-hazel-puffin: wrote the plan
- 2026-12-04T23:52:08Z able-hazel-puffin: changed notes
- 2026-12-04T23:52:15Z able-hazel-puffin: changed owner, notes
- 2026-12-04T23:52:15Z able-hazel-puffin doing → to-plan
- 2026-12-06T13:17:26Z plan-loop: changed owner
- 2026-12-06T13:17:26Z plan-loop to-plan → planning
- 2026-12-06T13:18:09Z plan-loop: changed description
- 2026-12-06T13:18:22Z plan-loop: replaced notes; wrote the plan
- 2026-12-06T13:18:22Z plan-loop planning → cold-read
- 2026-12-06T13:19:18Z plan-loop: changed description
- 2026-12-06T13:21:36Z plan-loop: changed description
- 2026-12-06T13:21:36Z plan-loop cold-read → to-approve
- 2026-12-06T14:58:01Z plan-loop to-approve → planning
- 2026-12-06T14:58:51Z plan-loop: replaced notes; changed title, description, acceptance criteria; wrote the plan
- 2026-12-06T14:59:00Z plan-loop: changed description, acceptance criteria
- 2026-12-06T14:59:12Z plan-loop: changed acceptance criteria
- 2026-12-06T14:59:52Z plan-loop planning → cold-read
- 2026-12-06T15:01:00Z plan-loop: changed acceptance criteria
- 2026-12-06T15:01:00Z plan-loop cold-read → planning
- 2026-12-06T15:01:21Z plan-loop planning → to-approve
- 2026-12-06T17:28:18Z human: changed owner
- 2026-12-06T17:28:18Z human to-approve → todo
- 2026-12-06T17:28:52Z zesty-teal-raven todo → doing
- 2026-12-06T17:31:12Z zesty-teal-raven: wrote the plan
- 2026-12-06T17:31:52Z zesty-teal-raven: changed notes
- 2026-12-06T17:33:09Z zesty-teal-raven: changed summary
- 2026-12-06T17:35:06Z zesty-teal-raven: changed owner
- 2026-12-06T17:35:06Z zesty-teal-raven doing → review
- 2026-12-06T17:39:11Z kind-dusky-wren: changed notes; ticked acceptance criteria
- 2026-12-06T17:39:11Z kind-dusky-wren review → done
