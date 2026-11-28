---
title: Say when the check command left changes in the worktree
status: done
labels:
  - bug
created: 2026-11-28
---

## Description

Moving a ticket to `review` runs the configured `check` inside `chitty edit`, then calls `require_clean()` again (`src/chitty/store.py`, the second call in the `entering_review` branch). If the check itself rewrote files, for example a formatter re-aligning a hand-edited `chitty.toml` on `main`, the worker gets the generic "the worktree has uncommitted changes" and cannot tell the cause is upstream. In the circuitry project on 2026-11-27 five tickets stalled this way.

Change: only that second call gives its own message, with `<id>` and `<paths>` filled in as the first call does:

```text
cannot move <id> to review; the check command changed files: <paths>. They are probably unformatted or generated on main; fix them there.
```

The first call, before the check, is unchanged. `.chitty/check.log` is already ignored, so it is never listed.

Out of scope: running the check on `main` before starting tickets; letting `blocked` through with a dirty worktree (`TASK-10125`).

## Acceptance Criteria

- [x] In `tests/test_review_check.py`, `test_dirty` (its check script writes `made.txt`) asserts the new message with `made.txt` as the path list, and still refuses the move as `assert_refused_review` checks. A new case commits `tracked.txt` on `task-1` before the edit and has the check script rewrite it; the message lists `tracked.txt`. Both fail today.
- [x] Regression test: `test_already_dirty` in `tests/test_review_check.py` (dirty before the check runs) gains an assertion that the output still contains `the worktree has uncommitted changes`, and passes.

## Plan

Add failing tests for untracked and tracked files changed by the check and preserve the pre-check dirty-worktree assertion. Give only the post-check clean check the requested diagnostic, then format and run the full checks.

## Notes

Before the fix, the focused tests failed for both check-created made.txt and check-modified tracked.txt with the generic message; the already-dirty regression passed.

Reviewed: The review check diagnostic distinguishes changes made by the check from pre-existing changes.
1: pass - PYTHONPATH=src ../../.venv/bin/python -m pytest tests/test_review_check.py -q passed (14 tests). Applying the test diff to a temporary merge-base worktree and running pytest -q -k 'test_dirty or test_check_changes_tracked_file or test_already_dirty' produced two failures: both expected the new message but received the generic uncommitted-changes message.
2: pass - The same focused runs passed test_already_dirty, including its assertion of the original message.

## Summary

Report files changed by the review check separately from pre-existing worktree changes. Covered tracked and untracked files and verified the original dirty-worktree message; make check passed.

## History

- 2026-11-28T13:02:03Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:03Z mellow-pearl-adder: changed notes
- 2026-11-28T20:08:39Z mellow-pearl-adder backlog → planning
- 2026-11-28T20:09:05Z mellow-pearl-adder: replaced notes; changed title, labels, description, acceptance criteria
- 2026-11-28T20:09:06Z mellow-pearl-adder planning → cold-read
- 2026-11-28T20:10:39Z mellow-pearl-adder cold-read → planning
- 2026-11-28T20:10:41Z mellow-pearl-adder: changed description, acceptance criteria
- 2026-11-28T20:10:41Z mellow-pearl-adder planning → todo
- 2026-11-28T20:24:21Z jolly-teal-zander todo → doing
- 2026-11-28T20:26:31Z jolly-teal-zander: wrote the plan
- 2026-11-28T20:26:49Z jolly-teal-zander: changed notes
- 2026-11-28T20:28:56Z jolly-teal-zander: changed summary
- 2026-11-28T20:30:48Z jolly-teal-zander doing → review
- 2026-11-28T20:34:48Z zesty-bronze-adder: changed notes; ticked acceptance criteria
- 2026-11-28T20:34:48Z zesty-bronze-adder review → done
