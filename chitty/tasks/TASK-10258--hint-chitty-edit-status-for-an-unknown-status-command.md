---
title: Hint `chitty edit --status` for an unknown `status` command
status: done
created: 2026-12-02
---

## Description

- An agent ran `chitty status TASK-70 to-plan` and got `No such command 'status'`, with no hint. This cost one wasted call per ticket in a loop of 8.
- In `src/chitty/cli.py`, add `"status": "edit ID --status STATUS"` to `COMMAND_HINTS`, beside `"update": "edit"`. `_Group.get_command` already prints the value, so the error names `chitty edit ID --status STATUS`. No other code changes.
- Out of scope: a `chitty status` command, hints for other guessed commands, and filling the caller's own ID and status into the hint.
- No property test: this is one fixed message.

## Acceptance Criteria

- [x] New test `tests/test_cli_hints.py::test_status_points_to_edit_status`, using the existing `hints` fixture: `chitty status TASK-1 to-plan` exits 2 and its output contains `chitty edit ID --status STATUS`. It fails today, when the output has no hint.
- [x] Regression tests (existing): `tests/test_cli_hints.py::test_update_points_to_edit`.

## Plan

Add the specified CLI regression test, confirm it fails without the hint, add the status mapping, then format, check, test, and commit.

## Notes

### 2026-12-04T00:32:18Z honest-zinc-crane

The new status hint test failed before the fix with No such command status and passed after it; all five CLI hint tests and make check pass.

### 2026-12-04T00:36:56Z vivid-ginger-gannet

Reviewed: The hint and focused test match the ticket; `make check` passes.
1: pass - `pytest -q tests/test_cli_hints.py` passes; on the merge base with the new test applied, `pytest -q tests/test_cli_hints.py::test_status_points_to_edit_status` fails because the output lacks the hint.
2: pass - `pytest -q tests/test_cli_hints.py` passes, including `test_update_points_to_edit`.

## Summary

Added the edit status hint for the unknown status command and a focused regression test.

## History

- 2026-12-02T15:48:38Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:38Z kind-ebony-gannet: changed notes
- 2026-12-03T19:43:14Z kind-ebony-gannet backlog → to-plan
- 2026-12-03T20:22:28Z plan-loop: changed owner
- 2026-12-03T20:22:28Z plan-loop to-plan → planning
- 2026-12-03T20:22:53Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-03T20:22:53Z plan-loop planning → cold-read
- 2026-12-03T20:23:27Z plan-loop: changed acceptance criteria
- 2026-12-03T20:23:27Z plan-loop cold-read → planning
- 2026-12-03T20:23:31Z plan-loop planning → to-approve
- 2026-12-03T20:23:43Z plan-loop: changed description, acceptance criteria
- 2026-12-03T22:49:53Z human: changed owner
- 2026-12-03T22:49:53Z human to-approve → todo
- 2026-12-04T00:30:03Z honest-zinc-crane todo → doing
- 2026-12-04T00:31:47Z honest-zinc-crane: wrote the plan
- 2026-12-04T00:32:18Z honest-zinc-crane: changed notes, summary
- 2026-12-04T00:33:53Z honest-zinc-crane doing → review
- 2026-12-04T00:36:56Z vivid-ginger-gannet: changed notes; ticked acceptance criteria
- 2026-12-04T00:36:56Z vivid-ginger-gannet review → done
