---
title: Concurrent reviewers race creating Git worktrees
status: planning
labels:
  - owner:plan-loop
created: 2026-12-09
moved_from: TASK-D3QC69
---

## Description

During landing of the plan-loop skipped-ticket message, Linux integration test `tests/test_run_lock.py::test_concurrent_reviewers_take_different_tickets` failed: Git reported `fatal: could not open .git/worktrees/task-1/gitdir for writing: No such file or directory` while preparing `task-1`. The test passed on the ticket branch in a subsequent full macOS test run. Investigate concurrent worktree creation and cleanup for a race; the failed landing output is recorded in TASK-10402 review notes.

## Notes

### 2026-12-09T21:08:20Z quick-white-gannet

Suggestion origin: chitty

## History

- 2026-12-09T21:08:20Z quick-white-gannet → backlog
- 2026-12-09T21:08:20Z quick-white-gannet: changed notes
- 2026-12-09T21:18:40Z quick-white-gannet backlog → to-plan
- 2026-12-09T21:20:51Z quick-white-gannet: renumbered from TASK-D3QC69
- 2026-12-09T21:27:37Z plan-loop: changed owner
- 2026-12-09T21:27:37Z plan-loop to-plan → planning
