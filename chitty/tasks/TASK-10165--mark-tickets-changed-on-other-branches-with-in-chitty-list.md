---
title: Mark tickets changed on other branches with 🌿 in `chitty list`
status: done
labels:
  - epic:TASK-376
priority: next
depends_on:
  - TASK-603
created: 2026-12-01
moved_from: TASK-JPQ67H
---

## Description

On `main`, `chitty list` should show which tickets some other branch has changed, using `Repo.branch_changes` from TASK-603. What matters is that such a branch exists; which branch it is can be found with `chitty show` or `git branch`.

Change, in `chitty list` (`list_` in `src/chitty/cli.py`):

- Text output: a ticket with any `Repo.branch_changes` entry (deletions included) gets ` 🌿` after its title and labels. Count it in `room` as `label_text` is, so the title shrinks rather than the marker. Add the glyph as `BRANCH_CHANGE_GLYPH` in `src/chitty/selection.py`.
- `--json`: each item gains `changed_on`, the same list `chitty show --json` gives.
- The status column keeps today's copy (the newer of `main` and `task-<n>`), so work in progress stays visible.

The index is built once per command, so the cost is one `git diff` per unmerged ref, not per ticket. Off `main`, or outside Git, nothing changes.

Out of scope: `next`, `run` and the MCP `list` tool.

## Acceptance Criteria

- [x] Tests in `tests/test_list_branch_changes.py`, class `ListBranchChanges`, on `main`, where each branch has a commit of its own: with `plan/x` changing `TASK-1` and `plan/y` deleting `TASK-3`, the `TASK-1` and `TASK-3` lines of `chitty list` end with `🌿` and the `TASK-2` line does not; at a narrow `list_width` the `TASK-1` title is shortened and the line still ends with `🌿`; `--json` items carry `changed_on`; from a worktree on `plan/x`, no line has `🌿`. They fail before the change
- [x] In `tests/test_list_performance.py`, `GIT_CALLS_PER_TICKET_BRANCH` becomes 5 (the new diff), and a new test `TestScanCounts.test_git_calls_per_other_branch` shows that 3 unmerged `plan/` branches, each with a commit changing only a file outside `chitty/`, cost 2 more Git calls than 1 such branch. Regression tests: `TestListPerformance`, `tests/test_list_terminal_width.py`, `tests/test_list_glyphs.py`
- [x] `make check` passes

## Plan

Reuse the cached branch-change index in list output, matching show JSON semantics and reserving marker width; add branch/worktree and Git-call tests, then run formatting and checks.

## Notes

### 2026-12-01T18:10:17Z daring-umber-vole

The new list branch-change tests failed before implementation because markers were absent. Existing MCP parity tests needed to exclude the new CLI-only JSON field; MCP list remains unchanged.

### 2026-12-01T18:18:12Z youthful-maroon-gannet

Reviewed: Complete diff inspected; checks pass.
1: pass - ListBranchChanges passes in make check; against merge-base with branch tests applied, pytest tests/test_list_branch_changes.py failed both tests with missing marker assertions.
2: pass - TestScanCounts.test_git_calls_per_other_branch and listed regression tests pass in make check; against merge-base, pytest tests/test_list_performance.py::TestScanCounts::test_git_calls_per_other_branch failed with 0 != 2 ([15, 15]). The per-ticket constant is 5.
3: pass - make check: 1509 passed, 823 subtests passed; ruff and pyright passed.

### 2026-12-01T18:20:20Z youthful-maroon-gannet

Runner error (landing): working tree is dirty in /Users/singletoned/src/singletoned/chitty; commit or stash these first:

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-10165`

Log: `/Users/singletoned/src/singletoned/chitty/.git/chitty/run/TASK-10165-20261201181329402960Z.log`

Error output:

```text
?? tmp-10174-desc.md
```

Retry: fix the cause, then `chitty run --errors` starts a repair agent, which returns it to `review` or sets it to `blocked` with the reason.

### 2026-12-01T20:18:34Z vivid-white-heron

The landing blocker has cleared: the main checkout now has a clean working tree. Preserved implementation and prior review are unchanged; returning for review and landing.

### 2026-12-01T20:25:04Z sunny-teal-jay

Reviewed: Complete diff inspected; checks pass.
1: pass - make check passes ListBranchChanges; applying its tests to the merge base and running pytest tests/test_list_branch_changes.py fails both marker assertions.
2: pass - make check passes the performance and specified regression tests; with the performance test applied to the merge base and PYTHONPATH pointing to its source, pytest tests/test_list_performance.py::TestScanCounts::test_git_calls_per_other_branch fails with 0 != 2 ([15, 15]); the constant is 5.
3: pass - make check: 1514 passed, 823 subtests passed; ruff and pyright passed.

## Summary

List shows branch-change markers and JSON details using the cached index, with width and Git-call coverage. make check passes.

## History

- 2026-12-01T14:44:41Z plan-loop → planning
- 2026-12-01T14:45:07Z plan-loop: changed acceptance criteria
- 2026-12-01T14:45:22Z plan-loop: changed acceptance criteria
- 2026-12-01T14:45:26Z plan-loop planning → cold-read
- 2026-12-01T14:47:01Z plan-loop cold-read → planning
- 2026-12-01T14:47:03Z plan-loop: changed description, acceptance criteria
- 2026-12-01T14:47:19Z plan-loop planning → cold-read
- 2026-12-01T14:48:04Z plan-loop cold-read → to-approve
- 2026-12-01T14:48:19Z plan-loop: renumbered from TASK-JPQ67H
- 2026-12-01T16:29:12Z plan-loop: changed title, description, acceptance criteria
- 2026-12-01T16:29:40Z human: changed owner
- 2026-12-01T16:29:40Z human to-approve → todo
- 2026-12-01T18:02:46Z daring-umber-vole todo → doing
- 2026-12-01T18:04:56Z daring-umber-vole: wrote the plan
- 2026-12-01T18:10:17Z daring-umber-vole: changed notes, summary
- 2026-12-01T18:12:22Z daring-umber-vole doing → review
- 2026-12-01T18:18:12Z youthful-maroon-gannet: changed notes; ticked acceptance criteria
- 2026-12-01T18:18:12Z youthful-maroon-gannet review → done
- 2026-12-01T18:20:20Z youthful-maroon-gannet: changed notes
- 2026-12-01T18:20:20Z youthful-maroon-gannet done → error
- 2026-12-01T20:18:34Z vivid-white-heron: changed notes
- 2026-12-01T20:18:34Z vivid-white-heron error → review
- 2026-12-01T20:25:04Z sunny-teal-jay: changed notes
- 2026-12-01T20:25:04Z sunny-teal-jay review → done
