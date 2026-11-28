---
title: Allow blocking a ticket with a dirty worktree
status: done
created: 2026-11-28
---

## Description

### Why

In `Repo._edit_stored` (`src/chitty/store.py`), the `leaving_doing` guard refuses any move out of `doing` on the ticket's own branch while the worktree has uncommitted changes. When an external obstacle dirties the worktree (for example, a pre-existing or formatter-driven change to `chitty.toml` that the agent must not commit or revert), the agent cannot move the ticket to `blocked` to ask a human for help. `review` → `blocked` already allows a dirty worktree; `doing` → `blocked` should match.

### Change

In `Repo._edit_stored` (`src/chitty/store.py`, the `leaving_doing` check), add `"blocked"` to the excluded target statuses:

```python
and edit.status not in ("doing", "review", "blocked")
```

With `autocommit = true`, `git.commit` (`src/chitty/git.py`) already uses `git commit --only -- <task_paths>`, so moving `doing` → `blocked` commits only the task file and leaves unrelated untracked, unstaged, and staged changes in the worktree untouched. Both `chitty edit` and MCP `edit` pass through `Repo._edit_stored`, so they share this behaviour.

Every other status leaving `doing` (`backlog`, `to-plan`, `planning`, `cold-read`, `todo`, `error`, `dropped`) keeps the clean-worktree check, and `doing` → `review` keeps its own clean-worktree check.

No property test: `STATUSES` is a small fixed set tested exhaustively in `tests/test_leave_doing_clean.py` over real Git worktrees, with no pure core.

### Out of scope

Relaxing the dirty-worktree check for `doing` → `review` or any status other than `blocked`; detecting when `check` dirties the worktree (`TASK-10102`); guide wording changes.

## Acceptance Criteria

- [x] In `tests/test_leave_doing_clean.py::TestLeaveDoingClean::test_blocks_when_dirty_preserving_unrelated_changes`, on branch `task-1` with an untracked file (`left.py`), an unstaged comment edit to tracked `chitty.toml`, and a staged unrelated file (`staged.txt`), `chitty edit TASK-1 -s blocked --note "External obstacle"` exits 0, sets `status: blocked` and records `"External obstacle"` in `chitty show TASK-1`, commits only the task file (`git show --name-only --format= HEAD`), and leaves `left.py` untracked, `chitty.toml` modified unstaged, and `staged.txt` staged in the index. Fails without the change.
- [x] In `tests/test_leave_doing_clean.py::TestLeaveDoingClean::test_refuses_dirty_transition`, exclude `"blocked"` alongside `"doing"`, `"review"`, and `"done"` so every other status in `STATUSES` still refuses a dirty worktree. Regression tests: `tests/test_leave_doing_clean.py::TestLeaveDoingClean::test_refuses_dirty_transition`, `tests/test_leave_doing_clean.py::TestLeaveDoingClean::test_clean_transition`, and `tests/test_review_check.py::TestReviewCheck::test_dirty` pass. `make check` passes.

## Plan

Add a real-worktree regression test for blocking with untracked, unstaged and staged changes; verify it fails, then exempt blocked from the leaving-doing guard and run formatting and checks.

## Notes

Regression test failed before the fix: the leaving-doing guard rejected blocked with all three unrelated changes present.

Reviewed: The dirty-worktree exception is limited to blocked and preserves unrelated changes.
1: pass - The new test passes in make check; on the merge base with the test applied, PYTHONPATH pointing at its src and pytest targeting the test produced exit 1: cannot move TASK-1 to blocked; the worktree has uncommitted changes.
2: pass - The status loop excludes blocked as specified; make check passed (1434 tests), including the specified regression tests.

## Summary

Allowed doing to blocked with a dirty worktree while preserving unrelated staged, unstaged and untracked changes. Regression test failed before the fix; focused tests and make check pass.

## History

- 2026-11-28T13:02:09Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:09Z mellow-pearl-adder: changed notes
- 2026-11-28T19:43:26Z witty-white-ibis backlog → planning
- 2026-11-28T19:44:12Z witty-white-ibis: replaced notes; changed description, acceptance criteria
- 2026-11-28T19:44:12Z witty-white-ibis planning → cold-read
- 2026-11-28T19:45:37Z witty-white-ibis cold-read → todo
- 2026-11-28T23:13:48Z intrepid-white-newt todo → doing
- 2026-11-28T23:15:58Z intrepid-white-newt: wrote the plan
- 2026-11-28T23:16:16Z intrepid-white-newt: changed notes
- 2026-11-28T23:18:40Z intrepid-white-newt: changed summary
- 2026-11-28T23:20:33Z intrepid-white-newt doing → review
- 2026-11-28T23:25:48Z mellow-umber-badger: changed notes; ticked acceptance criteria
- 2026-11-28T23:25:48Z mellow-umber-badger review → done
