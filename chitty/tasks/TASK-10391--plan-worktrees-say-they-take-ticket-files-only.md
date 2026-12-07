---
title: 'Plan worktrees: say they take ticket files only'
status: done
created: 2026-12-07
moved_from: TASK-A3JS8X
---

## Description

`chitty land` on a `plan/` branch refuses any file outside `chitty/<context>/` with `not a ticket file: <path>` (`_ticket_id` in `src/chitty/land.py`). Nothing says so beforehand: the managed guidance in `src/chitty/guide.md` offers `chitty worktree plan` or `chitty worktree hotfix` for any work outside tickets. In tiro on 2026-12-04 and 2026-12-07 agents committed `README.md`, `AGENTS.md` and code changes on `plan/` branches, `land` refused them, and they had to move the commits to a hotfix branch by hand.

Keep the rule; make it visible:

- In `land` in `src/chitty/land.py`, the plan-branch loop (`for path in paths: _ticket_id(path)`) refuses two ways: a path outside `chitty/<context>/` (such as `README.md`) and a file in a context whose name is not a ticket ID (such as `chitty/tasks/notes.txt`). Both errors become ``not a ticket file: `<path>`; `plan/` branches land ticket files only: put other changes on a `chitty worktree hotfix <name>` branch``, for example by catching the `ChittyError` in that loop. Task branches call `_ticket_id` elsewhere, inside their own `try`, and keep the short message.
- `src/chitty/guide.md`: in the paragraph starting "Never commit your changes on `main`", say `chitty worktree plan <name>` is for ticket edits and `chitty worktree hotfix <name>` for any other change. Keep it general; it reaches every repository.
- Add to the `chitty worktree` docstring in `src/chitty/cli.py`: `Use plan for ticket edits only and hotfix for any other change.`

Out of scope: letting `plan/` branches land other files; `chitty.toml` on hotfix branches (`TASK-10407`).

## Acceptance Criteria

- [x] `tests/test_land.py::test_refusals`: capture the `ChittyError` and, for the `non-ticket` reason only, assert its message contains `plan/` branches land ticket files only and `chitty worktree hotfix`; add a `non-ticket-root` reason that commits `README.md` and asserts the same. Fails today because the message is only `not a ticket file`. No property: one fixed message, and `tests/test_property_landing_paths.py` already covers which paths count as ticket files.

## Plan

Add failing coverage for both invalid plan-branch paths, then improve the plan-only error and clarify worktree guidance; format, check and test.

## Notes

### 2026-12-07T22:50:43Z kind-bronze-badger

Both new refusal subtests failed against the original short errors and passed after the change.

### 2026-12-07T22:58:37Z kind-ochre-otter

Reviewed: Plan-only errors and worktree guidance match the requested changes.
1: pass - `make check` and `make test` passed (1794 tests, 757 subtests). Applying the test diff to base `a618952f1` and running `pytest tests/test_land.py::test_refusals -q` failed both non-ticket subtests on the original short errors.

## Summary

Clarified plan versus hotfix worktrees in guidance and help, and added actionable plan landing errors for both invalid path types. make check and make test pass.

## History

- 2026-12-07T21:40:26Z kind-ochre-toad → backlog
- 2026-12-07T21:40:26Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-A3JS8X
- 2026-12-07T22:20:29Z kind-ochre-toad: changed notes
- 2026-12-07T22:26:13Z kind-ochre-toad backlog → planning
- 2026-12-07T22:26:16Z kind-ochre-toad: replaced notes; changed title, description, acceptance criteria
- 2026-12-07T22:26:18Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:27:34Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:27:37Z kind-ochre-toad: changed description
- 2026-12-07T22:27:40Z kind-ochre-toad: changed acceptance criteria
- 2026-12-07T22:27:43Z kind-ochre-toad planning → todo
- 2026-12-07T22:45:45Z kind-bronze-badger todo → doing
- 2026-12-07T22:48:05Z kind-bronze-badger: wrote the plan
- 2026-12-07T22:50:43Z kind-bronze-badger: changed notes, summary
- 2026-12-07T22:52:47Z kind-bronze-badger: changed owner
- 2026-12-07T22:52:47Z kind-bronze-badger doing → review
- 2026-12-07T22:58:37Z kind-ochre-otter: changed notes; ticked acceptance criteria
- 2026-12-07T22:58:37Z kind-ochre-otter review → done
