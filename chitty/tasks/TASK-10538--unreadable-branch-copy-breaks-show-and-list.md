---
title: Unreadable branch copy breaks `show` and `list`
status: done
labels:
  - bug
created: 2026-12-17
moved_from: TASK-H49J7J
---

## Description

`chitty show` and `chitty list` mark a ticket that another unmerged branch
changes (`changed on <branch>: <status>`, the 🌿 marker, and `changed_on` in
JSON and MCP `show`). To get that status, `Repo.branch_changes` in
`src/chitty/store.py` parses the ticket copy on every unmerged branch, of any
name. If one copy does not parse, the whole command fails.

Seen in taidy: 15 old `backup/task-*` branches hold tickets in an old format.
`chitty show TASK-4` and `chitty list --all --search release` both fail with
`Error: backup/task-4-pre-rebase:chitty/tasks/TASK-4--….md: unknown
frontmatter key 'owner'; parent was replaced by epic:<ID> labels; … on
another branch rebase onto the main branch`. The ticket on `main` is fine.

Change: a branch copy that fails to parse no longer fails the command.
`branch_changes` still reports that branch, with status `unreadable`:

- text `show`: `changed on <branch>: unreadable`;
- JSON and MCP `changed_on`: `{"branch": "<branch>", "status": "unreadable"}`;
- `list` keeps the 🌿 marker.

`null` keeps meaning deleted.

Why this design: the branch copy only supplies a status label here, so one
bad copy on an abandoned branch must not hide the ticket. Reporting it
instead of dropping it keeps the branch visible, so the person can delete it.
Rejected: skipping branches whose copy is older than `main`'s, because age is
hard to define and would still fail on a newer bad copy.

Out of scope: copies chosen as the ticket's source (`main`, the ticket's own
`task-N` branch, and the working tree) still fail loudly; changing the wording
of the parse error.

## Acceptance Criteria

- [x] `tests/test_show_branch_changes.py::test_branch_changes_property` also draws a branch action that writes a copy that fails to parse (for example an unknown frontmatter key). For every mix of actions, `branch_changes` does not raise, and reports each such branch with status `unreadable`, alongside the existing expectations.
- [x] A new test in `tests/test_show_branch_changes.py`: with a branch `backup/task-1-pre-rebase` whose `TASK-1` copy has the extra frontmatter keys `owner` and `parent`, `chitty show TASK-1` exits 0 and prints `changed on backup/task-1-pre-rebase: unreadable`; `chitty show TASK-1 --json` and MCP `show` give that branch status `unreadable`; and `chitty list --all --search` with a word from the title exits 0 and its `TASK-1` line ends with the 🌿 marker. Regression tests: the rest of `tests/test_show_branch_changes.py` and `tests/test_list_branch_changes.py`.

## Plan

Extend the branch-change property and add a CLI/MCP regression for malformed branch copies; verify they fail before the fix. Catch ticket parse errors only when reading branch-change status, report unreadable, then run formatting, checks and tests.

## Notes

### 2026-12-17T23:51:40Z able-dusky-otter

Before the fix both new tests failed: the property raised for unknown frontmatter; the legacy owner/parent copy was auto-migrated and reported backlog rather than unreadable. Branch-change status will parse the original copy without source migration, preserving migration for selected sources.

### 2026-12-18T00:03:42Z witty-lilac-badger

Reviewed: Branch status handling and regression coverage pass.
1: pass - targeted pytest passes; on the merge base with the test diff, `uv run --all-extras pytest -q tests/test_show_branch_changes.py::test_branch_changes_property` fails for `[(0, 'unreadable')]` with unknown frontmatter key.
2: pass - targeted show and list test files pass (11 tests); on the merge base with the test diff, `test_unreadable_branch_copy` fails because the branch reports backlog rather than unreadable. `make check` passes.

## Summary

Branch-change reporting now marks unparseable copies unreadable without affecting selected ticket sources. Added property and CLI/MCP regression coverage; make check and make test pass (2096 tests).

## History

- 2026-12-17T20:21:00Z able-zinc-jay → backlog
- 2026-12-17T20:21:00Z able-zinc-jay: changed notes
- 2026-12-17T20:22:20Z able-zinc-jay: changed labels
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-H49J7J
- 2026-12-17T20:29:49Z able-zinc-jay backlog → to-plan
- 2026-12-17T21:24:41Z plan-loop: changed owner
- 2026-12-17T21:24:41Z plan-loop to-plan → planning
- 2026-12-17T21:26:12Z plan-loop: replaced notes; changed title, description
- 2026-12-17T21:26:14Z plan-loop: changed acceptance criteria
- 2026-12-17T21:26:15Z plan-loop: changed acceptance criteria
- 2026-12-17T21:26:20Z plan-loop planning → cold-read
- 2026-12-17T21:26:41Z plan-loop: cold read
- 2026-12-17T21:26:42Z plan-loop cold-read → planning
- 2026-12-17T21:26:47Z plan-loop: changed acceptance criteria
- 2026-12-17T21:26:48Z plan-loop planning → cold-read
- 2026-12-17T21:27:04Z plan-loop: cold read
- 2026-12-17T21:27:06Z plan-loop cold-read → planning
- 2026-12-17T21:27:09Z plan-loop planning → to-approve
- 2026-12-17T21:28:19Z plan-loop: changed owner
- 2026-12-17T23:13:15Z human to-approve → todo
- 2026-12-17T23:48:21Z able-dusky-otter todo → doing
- 2026-12-17T23:50:57Z able-dusky-otter: ran work with agent_command
- 2026-12-17T23:51:09Z able-dusky-otter: wrote the plan
- 2026-12-17T23:51:40Z able-dusky-otter: changed notes
- 2026-12-17T23:57:20Z able-dusky-otter: changed owner, summary
- 2026-12-17T23:57:20Z able-dusky-otter doing → review
- 2026-12-18T00:02:19Z witty-lilac-badger: ran review with agent_command
- 2026-12-18T00:03:42Z witty-lilac-badger: changed notes; ticked acceptance criteria
- 2026-12-18T00:03:42Z witty-lilac-badger review → done
