---
title: "`chitty join ID`: join a planning session"
status: done
labels:
  - epic:plan-loop
priority: first
depends_on:
  - TASK-10353
created: 2026-12-05
moved_from: TASK-W579CE
---

## Description

Move `scripts/plan_loop.py resume ID` into Chitty as `chitty join ID` (parent `TASK-10157`): a person joins a planning session, for example one marked **Needs conversation** on the page. The name matches the `join` key of `[plan_commands]`; "resume" there means the loop resuming a session without a person.

Keep the script's behaviour: refuse while the loop holds that session's lock, read the record, recreate a missing worktree (`restore_cwd`), then run the session in the record's `cwd` with the terminal attached, and exit with its exit code.

- Code goes in `src/chitty/planning.py`; `cli.py` stays thin. Records and locks are where `TASK-10352` puts them (`<git common dir>/chitty/plan/<ID>.yaml` and `<ID>.lock`).
- It runs `plan_commands.join`, built with `plan_command` from `TASK-10353` (no prompt). Missing `join` is an error naming it.
- Recreating a missing worktree calls `create_worktree(Repo.open(main), "plan", f"loop-{id.lower()}", None)` from `src/chitty/run.py` (for a ticket-branch record, `"task"` and the ID, as `TASK-10336` decides), instead of running `chitty` as a subprocess. `restore_cwd` keeps raising `ValueError`.
- An ID that is not a plain file name (has a `/`, or is `.` or `..`), or has no record, fails with an error naming the record path.
- The page's hint (two places in the script's `render_page`) becomes `chitty join <ID>`; update the two page tests that assert it.
- Delete `resume` from the script and from `scripts/README.md`; describe `chitty join` in `docs/plan/cli.md`.

Out of scope: other page changes.

## Acceptance Criteria

- [x] New test `tests/test_planning.py::test_join_command`, a property test with Hypothesis: for generated `join` templates containing `{session}` and session IDs, the built argument list has `{session}` replaced in place, the session ID stays one argument, and no other word changes.
- [x] Regression tests: `tests/test_planning.py::test_restore_cwd` (moved from `tests/test_plan_loop.py`) and the two page tests asserting the hint, updated to `chitty join`.

## Plan

Implement join in planning using shared record and lock helpers, direct worktree creation and configured command; expose a thin CLI, remove script resume, update hints and docs, and cover command substitution and joining.

## Notes

### 2026-12-05T10:06:52Z vivid-ochre-stoat

Decided: the existing restore_cwd regression test was already moved to tests/test_planning.py, so retained it in place. The join property test fails when join_session is replaced by a no-op and passes with the implementation.

### 2026-12-05T10:14:25Z youthful-ebony-yellowhammer

Reviewed: Join implementation and complete diff checked; make check and make test passed (1639 tests).
1: pass - test_join_command passed; applying its test diff to the merge base and running pytest tests/test_planning.py::test_join_command failed with AttributeError: no join_session.
2: pass - test_restore_cwd, test_page_shows_every_record and test_page_shows_invalid_records passed.

## Summary

Added chitty join with configured command, session locking and worktree restoration; removed script resume and updated page hints and CLI documentation. make check and make test passed; focused tests passed after the final property-test update.

## History

- 2026-12-05T08:47:06Z witty-silver-jay → planning
- 2026-12-05T08:48:43Z witty-silver-jay planning → cold-read
- 2026-12-05T08:52:33Z witty-silver-jay: changed title, dependencies, description, acceptance criteria
- 2026-12-05T08:52:33Z witty-silver-jay cold-read → planning
- 2026-12-05T08:53:13Z witty-silver-jay planning → cold-read
- 2026-12-05T08:55:18Z witty-silver-jay: changed description
- 2026-12-05T08:55:57Z witty-silver-jay cold-read → planning
- 2026-12-05T08:56:00Z witty-silver-jay planning → todo
- 2026-12-05T08:56:46Z witty-silver-jay: renumbered from TASK-W579CE
- 2026-12-05T09:58:52Z witty-silver-jay: changed priority
- 2026-12-05T10:00:07Z vivid-ochre-stoat todo → doing
- 2026-12-05T10:02:25Z vivid-ochre-stoat: wrote the plan
- 2026-12-05T10:06:52Z vivid-ochre-stoat: changed notes, summary
- 2026-12-05T10:08:49Z vivid-ochre-stoat: changed owner
- 2026-12-05T10:08:49Z vivid-ochre-stoat doing → review
- 2026-12-05T10:14:25Z youthful-ebony-yellowhammer: changed notes; ticked acceptance criteria
- 2026-12-05T10:14:25Z youthful-ebony-yellowhammer review → done
