---
title: 'Plan worktrees: say they take ticket files only'
status: todo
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

- [ ] `tests/test_land.py::test_refusals`: capture the `ChittyError` and, for the `non-ticket` reason only, assert its message contains `plan/` branches land ticket files only and `chitty worktree hotfix`; add a `non-ticket-root` reason that commits `README.md` and asserts the same. Fails today because the message is only `not a ticket file`. No property: one fixed message, and `tests/test_property_landing_paths.py` already covers which paths count as ticket files.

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
