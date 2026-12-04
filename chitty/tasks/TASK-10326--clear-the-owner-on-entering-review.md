---
title: Clear the owner on entering `review`
status: done
labels:
  - epic:TASK-10260
  - needs-minor
created: 2026-12-04
moved_from: TASK-D9WNXR
---

## Description

A plain `chitty run` skips every owned ticket, whatever its status (`skip_reason` in `src/chitty/selection.py`). So an owner left on a ticket in `review` stops the runner from reviewing it. `TASK-10305` gives hand-started work an owner, and the person decided (2026-12-04) that the store clears it when the ticket enters `review`.

Change `check_edit` in `src/chitty/store.py`: when an edit moves a ticket into `review` from any other status and does not set `owner` itself, clear the owner (`owner=""`). This is the same pattern as the rule above it that clears a `human` owner on unblocking. Because the rule lives in the store, `chitty edit`, MCP and the runner all get it.

Also correct `docs/plan/next-action-and-runner.md`, which says plain runs "still take owned `review` tickets". They skip them; owners are cleared on entering `review` instead.

Out of scope: changing selection; owners on other status changes.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_check_edit.py::test_entering_review_clears_owner`: over every previous status, new status, current owner (none, `human`, `untestable`, an agent) and edit owner (none, `""`, an agent), `check_edit(...).owner` is `""` exactly when `edit.owner is None` and either the edit enters `review` from another status or the existing unblocking condition holds (previous status `blocked`, current owner `human`, new status in `UNBLOCK_CLEAR_OWNER_STATUSES`); otherwise it equals `edit.owner`.
- [x] New test `tests/test_cli.py::test_review_clears_owner_for_runner`, using the `cli` fixture (as `tests/test_cli.py` already does for `doing` to `review`): a ticket set to `doing` with owner `agent-a` keeps that owner, then after `chitty edit -s review` it has no owner, and `chitty next --mode review` selects it.
- [x] Regression tests: `tests/test_check_edit.py::test_unblocking_clears_human_owner` passes.

## Plan

Add property and CLI tests covering owner clearing and explicit overrides, verify they fail before the fix, then update store transition logic and runner documentation. Run formatting, checks and tests, commit, and hand off for review.

## Notes

### 2026-12-04T20:32:57Z calm-navy-puffin

Before the fix both new tests fail: the property returns owner None rather than an explicit clear, and the CLI retains agent-a. Decided: forbidden doing/review to planning transitions in the all-status property -> assert their existing refusal, because check_edit cannot return an owner for a refused edit.

### 2026-12-04T20:40:33Z able-quartz-adder

Reviewed: The transition and documentation match the intended selection behavior; make check passes.
1: pass - test_entering_review_clears_owner passes; on the merge base with the branch tests and PYTHONPATH set to its src, pytest failed with None != '' for doing to review.
2: pass - test_review_clears_owner_for_runner passes; the same merge-base pytest run failed because owner remained agent-a.
3: pass - pytest tests/test_check_edit.py::test_unblocking_clears_human_owner passed.

## Summary

Clear an implicitly retained owner on entry to review while preserving explicit owner edits; corrected runner documentation and added property and CLI coverage. Both new tests failed before the fix; make check and make test pass.

## History

- 2026-12-04T11:58:25Z plan-loop → planning
- 2026-12-04T11:58:36Z plan-loop: changed acceptance criteria
- 2026-12-04T12:00:08Z plan-loop planning → cold-read
- 2026-12-04T12:02:13Z plan-loop: changed acceptance criteria
- 2026-12-04T12:02:23Z plan-loop cold-read → to-approve
- 2026-12-04T12:02:38Z plan-loop: renumbered from TASK-D9WNXR
- 2026-12-04T19:58:09Z human: changed owner
- 2026-12-04T19:58:09Z human to-approve → todo
- 2026-12-04T20:30:16Z calm-navy-puffin todo → doing
- 2026-12-04T20:32:18Z calm-navy-puffin: wrote the plan
- 2026-12-04T20:32:57Z calm-navy-puffin: changed notes
- 2026-12-04T20:35:11Z calm-navy-puffin: changed summary
- 2026-12-04T20:36:53Z calm-navy-puffin doing → review
- 2026-12-04T20:40:33Z able-quartz-adder: changed notes; ticked acceptance criteria
- 2026-12-04T20:40:33Z able-quartz-adder review → done
