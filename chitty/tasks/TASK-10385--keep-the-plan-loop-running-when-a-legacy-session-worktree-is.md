---
title: Keep the plan loop running when a legacy session worktree is gone
status: done
labels:
  - bug
  - epic:plan-loop
difficulty: low
created: 2026-12-06
moved_from: TASK-RACSN6
---

## Description

On 2026-12-06 at 18:29:37 UTC, `chitty run --loop --mode plan` stopped with exit 1 (Sump event `175a24c1722843f3b72878e045093ba3`, matched to the runner terminal). The `TASK-10365` record had feedback and pointed to the removed `.worktrees/task-331` directory. `resume_answered` picked it up and `restore_cwd` raised `ValueError: Cannot restore cwd: …/task-331 is not a plan-loop worktree`. Every restart encounters the same record before looking for new work.

Keep the refusal introduced by `TASK-10375`: do not recreate missing legacy task worktrees or move their sessions to a different path. When the automatic resume hits that specific refusal, print a warning to stderr naming the ticket, record and saved path, explain that the old worktree cannot be recreated automatically, and continue looking for other resumable sessions or new tickets. Preserve the skipped record, including the feedback, and leave the ticket unchanged for manual recovery. Other restoration and resume failures still surface normally.

## Acceptance Criteria

- [x] Regression test: put an older resume-ready record pointing to a missing `task-*` worktree ahead of a newer resumable session. One plan pass warns with the older ticket ID, record and saved path, runs the newer session, and leaves the older record byte-for-byte unchanged. The test fails before the fix with the restoration error.

## Plan

Add a regression exercising a plan pass with an older missing legacy worktree and a newer resumable record, confirm it fails, then distinguish the specific restoration refusal and skip it with an actionable warning while preserving other failures.

## Notes

### 2026-12-06T20:03:27Z witty-russet-adder

Regression test failed before the fix with the expected Cannot restore cwd error; it passes after the fix.

### 2026-12-06T20:11:36Z lively-khaki-urchin

Reviewed: The missing legacy worktree is skipped without changing its record; other restoration errors still propagate.
1: pass - `.venv/bin/pytest tests/test_planning.py -q` passed 57 tests. The new regression run against the merge-base code failed with `ValueError: Cannot restore cwd: ... is not a plan-loop worktree`, and passes on this branch. `make check` passed.

## Summary

Automatic planning resume warns and skips missing non-plan worktrees without changing their records; other restoration failures still surface. Regression failed before the fix and passes afterward. make check and make test pass.

## History

- 2026-12-06T18:35:56Z lively-yellow-falcon → todo
- 2026-12-06T18:36:02Z lively-yellow-falcon: renumbered from TASK-RACSN6
- 2026-12-06T19:13:45Z witty-russet-adder todo → doing
- 2026-12-06T19:39:28Z witty-russet-adder: wrote the plan
- 2026-12-06T20:03:27Z witty-russet-adder: changed notes
- 2026-12-06T20:05:40Z witty-russet-adder: changed summary
- 2026-12-06T20:07:33Z witty-russet-adder: changed owner
- 2026-12-06T20:07:33Z witty-russet-adder doing → review
- 2026-12-06T20:11:36Z lively-khaki-urchin: changed notes; ticked acceptance criteria
- 2026-12-06T20:11:36Z lively-khaki-urchin review → done
