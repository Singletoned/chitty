---
title: Show `due` in `chitty list` and filter with `--due-before`
status: done
labels:
  - epic:TASK-619
created: 2026-11-23
---

## Description

`chitty list` shows each ticket's `due` date and marks overdue ones, and `chitty list --due-before DATE` keeps only tickets due before `DATE`. Part of the due-date epic (`TASK-619`); the `due` key and its JSON output already exist (`TASK-626`).

Behaviour:

- Terminal view (`list_` in `src/chitty/cli.py`): a ticket with `due` gets `  due YYYY-MM-DD` (two spaces first), or `  overdue YYYY-MM-DD` when the date is before today. Order: title, labels, due text, branch glyph. Subtract the due text's width from `room`, as `label_text` is, so lines stay within the width that `tests/test_list_terminal_width.py` checks. Tickets without `due` are unchanged.
- Plain view (`plain_list` in `src/chitty/cli.py`, used when stdout is not a terminal): a last field after labels, `| due: YYYY-MM-DD` or `| overdue: YYYY-MM-DD`. Give `plain_list` a `today: date` argument so tests can call it directly; `list_` passes `date.today()`.
- `--due-before DATE` takes an ISO date (`YYYY-MM-DD`) and keeps tickets whose `due` is strictly before it; tickets without `due` are left out. A malformed date is a usage error before anything is listed. Put the filter in `matches` in `src/chitty/store.py` as a `due_before: date | None` argument and update both callers, `list_` in `src/chitty/cli.py` and `list_` in `src/chitty/mcp.py`. The MCP tool takes `due_before` as an ISO string and raises `ChittyError` for a malformed one, which its `_tool` wrapper turns into a `ToolError`.

Decided while planning: default sorting does not change. Status, `bug` label and priority still order the list; `--due-before` is the way to see what is due. Sorting by due date can be a later ticket if wanted.

Tests give a ticket a due date by writing its file with a `due: YYYY-MM-DD` frontmatter line, as `TestDueCheck` in `tests/test_due_date.py` does; they must not depend on `TASK-628` (`chitty add --due`). Terminal-view tests patch `chitty.cli._terminal_columns`, as `tests/test_list_plain.py` does.

Out of scope: `chitty next` preferring overdue tickets, `--blockers` output, setting `due` from the CLI (`TASK-628`).

## Acceptance Criteria

- [x] A new Hypothesis property test `tests/test_due_date.py::TestDueList::test_due_before_keeps_exactly_earlier_due` passes: each example empties `chitty/tasks` (examples share one repository), writes 0–20 `todo` tickets, each with no `due` or a date in 2000–2099, and picks a `DATE` in the same range; the set of IDs from `chitty list --all --due-before DATE --json` and the set from the MCP `list` tool with `due_before` both equal the IDs of the tickets whose `due` is before `DATE`. Call the MCP tool through the `call` helper in `tests/test_mcp.py` (move it to `tests/support.py` rather than copying it).
- [x] New tests `tests/test_due_date.py::TestDueList::test_plain_list_shows_due_and_overdue` and `tests/test_due_date.py::TestDueList::test_terminal_list_shows_due_and_overdue` pass: with today fixed (plain) or with dates far in the past and future (terminal), a ticket due today or later shows `due <date>`, one due earlier shows `overdue <date>`, and one without `due` shows neither, in the places the Description gives.
- [x] A new test `tests/test_due_date.py::TestDueList::test_due_before_refuses_malformed_date` passes: `chitty list --due-before 01-12-2026` exits with a usage error naming the value, and the MCP `list` tool raises a `ToolError` for the same value.

## Plan

Add shared due-date filtering and boundary validation for CLI and MCP, render due dates in both list views, and cover filtering and display with focused and property tests. Run formatting, checks and tests before review.

## Notes

### 2026-12-03T01:30:16Z jolly-amber-quail

All four requested TestDueList tests failed against the unfixed implementation and pass with the change. The full suite passed (1506 tests); make check passed.

### 2026-12-03T01:37:56Z able-white-yellowhammer

Reviewed: checks and full suite pass; verified new tests against the merge base.
1: pass - TestDueList property passes for CLI and MCP; at merge base with test changes, pytest fails with No such option --due-before.
2: pass - both display tests and width test pass; at merge base plain_list rejects the today argument and terminal output lacks overdue text.
3: pass - malformed-date test passes for CLI and MCP; at merge base the CLI error does not name the supplied date.
Evidence: make check; make test (1507 passed); .venv/bin/pytest tests/test_due_date.py::TestDueList -q (5 passed); same tests with test changes applied to merge base (5 failed).

## Summary

Lists now show due and overdue dates and filter strictly earlier dates through CLI and MCP, with ISO date validation and property tests.

## History

- 2026-11-23T10:39:48Z witty-russet-gannet → backlog
- 2026-11-23T10:39:59Z witty-russet-gannet: changed dependencies
- 2026-12-01T16:41:52Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T14:49:44Z plan-loop: changed owner
- 2026-12-02T14:49:44Z plan-loop to-plan → planning
- 2026-12-02T14:50:35Z plan-loop: changed dependencies, description, acceptance criteria
- 2026-12-02T14:50:35Z plan-loop planning → cold-read
- 2026-12-02T14:51:36Z plan-loop: changed description, acceptance criteria
- 2026-12-02T14:51:36Z plan-loop cold-read → planning
- 2026-12-02T14:51:43Z plan-loop planning → cold-read
- 2026-12-02T14:52:48Z plan-loop: changed acceptance criteria
- 2026-12-02T14:52:48Z plan-loop cold-read → planning
- 2026-12-02T14:52:51Z plan-loop planning → to-approve
- 2026-12-02T22:49:17Z human: changed owner
- 2026-12-02T22:49:17Z human to-approve → todo
- 2026-12-03T01:24:02Z jolly-amber-quail todo → doing
- 2026-12-03T01:26:13Z jolly-amber-quail: wrote the plan
- 2026-12-03T01:30:16Z jolly-amber-quail: changed notes, summary; ticked acceptance criteria
- 2026-12-03T01:32:08Z jolly-amber-quail doing → review
- 2026-12-03T01:37:56Z able-white-yellowhammer: changed notes
- 2026-12-03T01:37:56Z able-white-yellowhammer review → done
