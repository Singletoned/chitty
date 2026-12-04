---
title: Check timeout on untouched `todo` ticket stops the run
status: todo
labels:
  - bug
created: 2026-12-02
---

## Description

When the check times out on a `todo` ticket with no work, `chitty run` sends the ticket to `error` and `--loop` moves on to the next one. In circuitry on 2026-11-29, `docker compose build` hung and six tickets in a row each lost an hour this way. No agent had started on any of them: their run logs are empty.

The check runs before the agent, so on a branch with no work the timeout is not the ticket's fault. TASK-583 already stops the run when that check exits non-zero, but left timeouts out. Handle a timeout the same way.

### Change

In `_run_check` (`src/chitty/run.py`), `run_logged` raises `CommandTimedOut` on a timeout. Treat it as a non-zero exit:

- When the mode is `work`, the selected status is `todo`, the worktree had no uncommitted changes and `_branch_has_work` is false: copy `.chitty/check.log` to the run log, set the branch copy back to `todo` with the note ``Not started: `main` fails the check: check timed out after N seconds; …``, and raise `MainCheckFailed`. Share this code with the non-zero exit; do not copy it.
- Otherwise, do as now, with the same note text.

`main_check_failure_message` takes `returncode: int` and writes `check exited with status N`. Replace that parameter with `reason: str`, which `_run_check` builds: `check exited with status N`, or `check timed out after N seconds` from its `timeout`. Nothing else in the message or note changes.

In `docs/plan/next-action-and-runner.md`, the `command_timeout` bullet ends "including continuing an unfinished work session." Add that a timeout on a `todo` ticket with no work stops the run, as a non-zero exit does.

### Out of scope

- Setup timeouts, a check command that is not found, review tickets, tickets with work (committed or uncommitted), and `doing` or `error` tickets keep today's handling.
- No reset command. A ticket this change covers stays `todo`, and the next run reuses its branch and worktree. An older `error` ticket is reset with `chitty edit <ID> -s todo` in its worktree.
- No change after a worker that commits nothing: the runner already restores the status and reports the exit status without another check (TASK-486, `tests/test_run_errors_on_branch.py`).

No property test for the routing: it needs real processes and Git.

`test_todo_setup_timeout` shares the helper `assert_todo_timeout` and must still expect `error`.

## Acceptance Criteria

- [ ] In `tests/test_command_timeout.py`, `test_todo_check_timeout` is replaced by `test_todo_check_timeout_stops_run`: `chitty run --mode work` on a fresh `todo` ticket with a slow check and `command_timeout = 1` exits 1; stderr says ``main fails the check`` and `check timed out after 1 seconds`; no agent starts; the branch ticket is `todo`, has ``Not started: `main` fails the check: check timed out after 1 seconds`` and has no `Runner error (check)`; the run log equals `.chitty/check.log`, which ends `# timed out after 1 seconds`; and `next_action` picks `TASK-1` again. It fails without the change.
- [ ] `tests/test_run_log.py::test_tail_and_paths` passes a generated `reason` string to `main_check_failure_message` and finds it in the first paragraph, instead of a generated exit status. It fails without the change.
- [ ] Regression tests: `tests/test_command_timeout.py::test_todo_setup_timeout`, `tests/test_command_timeout.py::test_doing_check_timeout_continues`, `tests/test_next.py::test_run_check_failure_on_todo_ticket_stops_run`, `tests/test_next.py::test_run_check_failure_on_todo_ticket_with_only_ticket_commits_stops_run`, `tests/test_next.py::test_run_check_command_not_found_on_doing_ticket_errors_without_agent`.

## History

- 2026-12-02T15:48:17Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:18Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:35Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:35Z kind-ebony-gannet backlog → dropped
- 2026-12-03T19:42:32Z kind-ebony-gannet: changed title, labels, description, notes, summary
- 2026-12-03T19:42:32Z kind-ebony-gannet dropped → to-plan
- 2026-12-03T19:58:45Z plan-loop: changed owner
- 2026-12-03T19:58:45Z plan-loop to-plan → planning
- 2026-12-03T20:00:58Z plan-loop: replaced notes; changed title, description, acceptance criteria, summary
- 2026-12-03T20:00:58Z plan-loop planning → cold-read
- 2026-12-03T20:01:56Z plan-loop cold-read → planning
- 2026-12-03T20:01:59Z plan-loop: changed description
- 2026-12-03T20:01:59Z plan-loop planning → to-approve
- 2026-12-04T09:00:02Z human: changed owner
- 2026-12-04T09:00:02Z human to-approve → todo
