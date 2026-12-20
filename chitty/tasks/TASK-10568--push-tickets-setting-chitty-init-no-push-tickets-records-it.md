---
title: '`push_tickets` setting: `chitty init --no-push-tickets` records it'
status: todo
labels:
  - epic:mr-workflow
created: 2026-12-19
moved_from: TASK-T33CGZ
---

## Description

Design: `docs/plan/merge-requests.md`, "Pushing ticket files". Some projects
will not accept Chitty's files in a merge request. This ticket adds the
setting that says so; the push that leaves the files out is `TASK-10564`.

- New repository setting `push_tickets`, a boolean, default `true`.
- New flag `chitty init --no-push-tickets`. It writes
  `push_tickets = false` into `chitty.toml`, both when `init` creates the
  file and when it upgrades an existing one, and changes no other setting.
  Without the flag, `init` leaves any existing `push_tickets` value alone.
- `push_tickets = false` needs `chitty.toml`. A `[tool.chitty]` table in
  `pyproject.toml` cannot be removed cleanly from someone else's file, so
  loading `push_tickets = false` from `pyproject.toml` fails with an error
  that names the setting and says to move the settings to `chitty.toml`.
  `init --no-push-tickets` in such a repository fails the same way and
  writes nothing.
- Document the setting in the example in `docs/plan/config.md`.

Out of scope: anything that reads the setting (`TASK-10564`); a flag to turn
it back on (edit `chitty.toml`); moving settings out of `pyproject.toml`;
interactive questions in `init` (it has none).

## Acceptance Criteria

- [ ] Hypothesis property test `tests/test_push_tickets.py::test_push_tickets_loads_by_source`: for generated valid configs (`tests/config_strategies.py`) in either source, with `push_tickets` absent, `true` or `false`, loading gives the value written (absent gives `true`), except `false` in `pyproject.toml`, which raises `ChittyError` naming `push_tickets` and `chitty.toml`.
- [ ] Hypothesis property test `tests/test_push_tickets.py::test_init_no_push_tickets`: for a new repository and for generated valid existing `chitty.toml` configs with `push_tickets` absent, `true` or `false`, `chitty init --no-push-tickets` gives the same loaded settings as plain `chitty init` on an identical repository, except that `push_tickets` is false; plain `chitty init` keeps an existing `push_tickets` value; running `init --no-push-tickets` a second time leaves `chitty.toml` byte-for-byte unchanged.
- [ ] `tests/test_push_tickets.py::test_init_no_push_tickets_refuses_pyproject`: when the settings live in `pyproject.toml` (`[tool.chitty]`, no `chitty.toml`), `chitty init --no-push-tickets` exits non-zero with the error from criterion 1 and leaves every file unchanged.

## History

- 2026-12-19T20:52:50Z witty-umber-adder → to-plan
- 2026-12-19T20:55:09Z witty-umber-adder: renumbered from TASK-T33CGZ
- 2026-12-19T20:56:44Z plan-loop: changed owner
- 2026-12-19T20:56:44Z plan-loop to-plan → planning
- 2026-12-19T20:57:37Z plan-loop: changed title, description, acceptance criteria
- 2026-12-19T20:57:42Z plan-loop planning → cold-read
- 2026-12-19T20:58:08Z plan-loop: cold read
- 2026-12-19T20:58:10Z plan-loop cold-read → planning
- 2026-12-19T20:58:19Z plan-loop: changed acceptance criteria
- 2026-12-19T20:58:20Z plan-loop: changed acceptance criteria
- 2026-12-19T20:58:21Z plan-loop planning → cold-read
- 2026-12-19T20:58:38Z plan-loop: cold read
- 2026-12-19T20:58:39Z plan-loop cold-read → planning
- 2026-12-19T20:58:42Z plan-loop planning → to-approve
- 2026-12-19T20:59:03Z plan-loop: changed owner
- 2026-12-20T23:44:17Z human to-approve → todo
