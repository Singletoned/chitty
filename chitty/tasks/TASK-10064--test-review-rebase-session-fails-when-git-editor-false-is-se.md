---
title: test_review_rebase_session fails when GIT_EDITOR=false is set in environment
status: done
created: 2026-11-27
---

## Description

`tests/test_review_rebase_session.py` line 40 runs `git -c core.editor=true rebase --continue` in its fake rebase agent. Because Git lets `GIT_EDITOR` override `core.editor`, running `make check` in an agent shell that exports `GIT_EDITOR=false` (such as Antigravity) fails 4 tests (`test_successful_rebase_session_precedes_reviewer_and_logs_mode`, `test_exit_124_finish_True_dirty_False`, `test_exit_124_finish_True_dirty_True`, `test_exit_0_finish_True_dirty_True`) with `agent exited with status 1`.

Set `GIT_EDITOR=true` (or pop `GIT_EDITOR`) in the subprocess environment in `tests/test_review_rebase_session.py` so `make check` passes regardless of the caller's `GIT_EDITOR`.

## Notes

Suggestion origin: chitty

## Summary

Already fixed: the fake rebase agent sets GIT_EDITOR=true (tests/test_review_rebase_session.py line 41). Backlog triage, 2026-11-30, agreed with the person.

## History

- 2026-11-27T08:49:00Z mellow-amber-wren → backlog
- 2026-11-27T08:49:01Z mellow-amber-wren: changed notes
- 2026-11-30T19:13:48Z human: changed summary
- 2026-11-30T19:13:48Z human backlog → done
