---
title: Remove the `-c` context option from commands
status: planning
labels:
  - epic:TASK-262
  - needs-minor
owner: plan-loop
created: 2026-12-01
moved_from: TASK-CRTYHV
---

## Description

- First step of removing contexts (`TASK-262`). Every command works on the default context, so nobody can name a context any more.
- Remove the `-c`/`--context` option from `chitty add`, `chitty list`, `chitty check` and `chitty fix`, and `--context` from `chitty import backlog-md` (all in `src/chitty/cli.py`, with `context_option`; `_complete_context` stays while `chitty move` uses it). Remove the `context` parameter from the MCP `add`, `list`, `check` and `fix` tools in `src/chitty/mcp.py`. Drop the `name` argument of `resolve_add_target` in `src/chitty/store.py`.
- After this, `add` and `import backlog-md` always use `default_context`; `list`, `check` and `fix`, in the CLI and MCP, behave as they do today without a context. Keep the `random_ids` check in `chitty add` (`cli.py`), now against the default context; `TASK-10185` removes `random_ids`.
- A ticket for the person is made with `--owner human`, not `-c human`. Say so in `src/chitty/roles/plan.md` and `src/chitty/roles/review.md`, which tell agents to use `-c human`, and in the copy of that guide text in `tests/test_cli.py`.
- Tests that pass `-c` to Chitty: rewrite them. Where a test only needs a person's ticket, use `--owner human`; where it needs a ticket in another context, write the file directly. They include the `add` helper in `tests/test_next.py`, and tests in `tests/test_alphanumeric_ids.py`, `tests/test_autocommit.py`, `tests/test_backlog_context.py`, `tests/test_cli.py` and `tests/test_mcp.py`; `rg -- '"-c"' tests` finds them, among unrelated `git -c` and `python -c` uses.
- Update help and docs that mention `-c`: the `add` docstring and the top-level help in `cli.py`, `README.md` (the `add -c` comment and `repeat -c or -s` for `chitty list`) and `docs/plan/cli.md`.
- Out of scope: `chitty move` and its MCP tool (`TASK-10183`), config (`TASK-267`, `TASK-10185`), `chitty init`.
- No property test: the change is removing options from a small fixed set of commands, each listed and tested.

## Acceptance Criteria

- [ ] New test `tests/test_no_context_option.py::TestNoContextOption`: `chitty add -c tasks x -d y`, `chitty list -c tasks`, `chitty check -c tasks`, `chitty fix -c tasks` and `chitty import backlog-md --context tasks` each fail with Click's `No such option` error. It fails today.
- [ ] New test `tests/test_no_context_option.py::TestNoContextParameter`: the MCP `add`, `list`, `check` and `fix` tools have no `context` parameter, checked through the tool schemas the server publishes, as `tests/test_mcp.py` reads them. It fails today.
- [ ] Regression tests: `make check` passes, including `tests/test_mcp.py` and `tests/test_cli.py` after removing their `-c` cases.

## Plan

Add failing CLI and MCP schema tests, remove context selection at the specified boundaries while preserving default behavior, update affected tests and documentation, then format and run checks.

## Notes

### 2026-12-02T03:10:06Z friendly-violet-stoat

Before implementation, tests/test_no_context_option.py failed for all five CLI options and all four MCP schemas as expected.

### 2026-12-02T03:12:43Z friendly-violet-stoat

Planning blocker: removing these options breaks 63 tests across at least 13 test modules, including shared test setup and additional suites not listed in the ticket (status, provisional IDs, renumber, property tests and needs-human). This is too large for one focused implementation session. Split into a preparatory ticket migrating fixtures and tests away from context-selecting CLI/MCP calls while preserving existing behavior, then a removal ticket for the options, schemas and documentation. The new acceptance tests were verified to fail on all five CLI commands and four MCP schemas; no implementation changes were retained.

## History

- 2026-12-01T22:06:38Z plan-loop → planning
- 2026-12-01T22:06:46Z plan-loop: changed description
- 2026-12-01T22:07:47Z plan-loop: changed labels
- 2026-12-01T22:07:49Z plan-loop planning → cold-read
- 2026-12-01T22:09:41Z plan-loop: changed description
- 2026-12-01T22:11:49Z plan-loop: changed description
- 2026-12-01T22:13:22Z plan-loop cold-read → to-approve
- 2026-12-01T22:13:41Z plan-loop: renumbered from TASK-CRTYHV
- 2026-12-01T22:25:12Z human: changed owner
- 2026-12-01T22:25:12Z human to-approve → todo
- 2026-12-02T03:07:29Z friendly-violet-stoat todo → doing
- 2026-12-02T03:09:46Z friendly-violet-stoat: wrote the plan
- 2026-12-02T03:10:06Z friendly-violet-stoat: changed notes
- 2026-12-02T03:12:43Z friendly-violet-stoat: changed owner, notes
- 2026-12-02T03:12:43Z friendly-violet-stoat doing → to-plan
- 2026-12-03T12:54:47Z plan-loop: changed owner
- 2026-12-03T12:54:47Z plan-loop to-plan → planning
