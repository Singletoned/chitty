---
title: Mark other branches' changes in `chitty list` on `main`
status: to-approve
labels:
  - epic:TASK-376
priority: next
owner: plan-loop
depends_on:
  - TASK-603
created: 2026-12-01
moved_from: TASK-JPQ67H
---

## Description

On `main`, `chitty list` should show which tickets other branches have changed, as `chitty show` does after TASK-603. It reuses `Repo.branch_changes` from TASK-603; the index is built once per command, so the cost is one `git diff` per unmerged ref, not per ticket.

Change, in `chitty list` (`list_` in `src/chitty/cli.py`):

- Text output: a ticket with any `Repo.branch_changes` entry (deletions included) gets ` 🌿 <first branch>` after its title and labels, plus ` +<n>` for the rest, where first means first in that method's sorted order. Count the marker in `room` as `label_text` is. The marker is never cut: on a narrow width the title shrinks, down to `…`, and the line may overflow. Add the glyph as `BRANCH_CHANGE_GLYPH` in `src/chitty/selection.py`. A remote-tracking twin such as `origin/plan/x` counts as its own branch.
- `--json`: each item gains `changed_on`, the same list `chitty show --json` gives.
- The status column keeps today's copy (the newer of `main` and `task-<n>`), so work in progress stays visible; the marker only adds information.

Off `main`, or outside Git, nothing changes.

Out of scope: `next`, `run` and the MCP `list` tool (add it there only when asked).

## Acceptance Criteria

- [ ] Tests in `tests/test_list_branch_changes.py`, class `ListBranchChanges`, on `main`, where each branch has a commit of its own: with `plan/x` changing `TASK-1`, its `chitty list` line ends with `🌿 plan/x` and `TASK-2` has no marker; with `plan/y` deleting it as well, the line ends with `🌿 plan/x +1`; at a narrow `list_width` the title is shortened and the marker kept whole; `--json` items carry `changed_on`; from a worktree on `plan/x`, no marker shows. They fail before the change
- [ ] In `tests/test_list_performance.py`, `GIT_CALLS_PER_TICKET_BRANCH` becomes 5 (the new diff), and a new test `TestScanCounts.test_git_calls_per_other_branch` shows that 3 unmerged `plan/` branches, each with a commit changing only a file outside `chitty/`, cost 2 more Git calls than 1 such branch. Regression tests: `TestListPerformance`, `tests/test_list_terminal_width.py`, `tests/test_list_glyphs.py`
- [ ] `make check` passes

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
