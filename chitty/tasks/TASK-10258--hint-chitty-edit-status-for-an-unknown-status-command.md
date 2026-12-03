---
title: Hint `chitty edit --status` for an unknown `status` command
status: todo
created: 2026-12-02
---

## Description

- An agent ran `chitty status TASK-70 to-plan` and got `No such command 'status'`, with no hint. This cost one wasted call per ticket in a loop of 8.
- In `src/chitty/cli.py`, add `"status": "edit ID --status STATUS"` to `COMMAND_HINTS`, beside `"update": "edit"`. `_Group.get_command` already prints the value, so the error names `chitty edit ID --status STATUS`. No other code changes.
- Out of scope: a `chitty status` command, hints for other guessed commands, and filling the caller's own ID and status into the hint.
- No property test: this is one fixed message.

## Acceptance Criteria

- [ ] New test `tests/test_cli_hints.py::test_status_points_to_edit_status`, using the existing `hints` fixture: `chitty status TASK-1 to-plan` exits 2 and its output contains `chitty edit ID --status STATUS`. It fails today, when the output has no hint.
- [ ] Regression tests (existing): `tests/test_cli_hints.py::test_update_points_to_edit`.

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
