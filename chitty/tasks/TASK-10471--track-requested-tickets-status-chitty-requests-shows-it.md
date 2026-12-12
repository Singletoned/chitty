---
title: Track requested tickets' status; `chitty requests` shows it
status: todo
labels:
  - epic:cross-project
priority: high
depends_on:
  - TASK-10462
created: 2026-12-11
moved_from: TASK-FD7JEX
---

## Description

A ticket created from a request (label `request:REQ-<n>`, `TASK-10462`) is tracked: shared state (`src/chitty/shared_state.py`) keeps its ID, status and Summary as committed on its repository's main branch, so the requesting project can see them without reading that repository.

**Recording.** New `record_request_ticket(request_id, ticket_id, status, summary)` replaces the request's ticket record. It is called, for every ticket carrying a `request:` label that the commit changed, using the ticket as committed:

- after `Repo._commit` (`src/chitty/store.py`) makes a commit while the checkout is on the main branch (`_current_branch() == _main_branch()`); without autocommit nothing is committed, so nothing is recorded;
- after a plan or hotfix branch lands (`chitty land`: `land_branch` in `src/chitty/run.py` delegates to `land()` in `src/chitty/land.py`, which calls `git.fast_forward`), and after the runner lands a ticket (`git.fast_forward` in `_renumber_and_fast_forward`, `src/chitty/run.py`): for each ticket the landed commits changed, as it is on main after renumbering, so the final ID is recorded.

Pulling (`TASK-10462`) only marks the request `pulled`; branch commits are never recorded.

**Querying.** New `request_status(request_id) -> dict` returns `{"id", "from", "to", "title", "state", "ticket"}`: `state` is `waiting`, `pulled` (imported, not yet landed) or `tracked` (a ticket record exists); `ticket` is `null` or `{"id", "status", "summary"}`, `summary` being `null` when the ticket has none. New command `chitty requests [REQ-ID...] [--json]`: with no IDs, every request the current project sent, newest first; with IDs, those. Text lines: `REQ-41 plinth waiting <title>`, `REQ-41 plinth pulled <title>`, `REQ-41 plinth PLTH-812 todo <title>`, and when the ticket has a Summary, a second line `  summary: <Summary>`. `--json` prints the list of `request_status` values. An unknown ID is refused: `no request REQ-99`.

## Acceptance Criteria

- [ ] `tests/test_requests.py::test_request_status_follows_main`: projects `app` and `plinth` (temporary `XDG_DATA_HOME`); after `app` sends a request, `chitty requests` in `app` shows it `waiting`; after `plinth` pulls it in a plan worktree it shows `pulled`; after that branch lands, the landed ticket ID and `to-plan`; setting the ticket to `todo` in another `plinth` plan worktree changes nothing until that branch lands, then shows `todo`; after a landed `chitty edit <ID> -s dropped --summary "Not ours"` it shows `dropped` and `  summary: Not ours`; `chitty requests REQ-1 --json` matches the shape above.
- [ ] `tests/test_requests.py::test_runner_landing_records_status`: when `chitty run` works and lands the requested ticket in `plinth` (with a stub agent command, as other runner tests do), `chitty requests` in `app` shows it `done`.
- [ ] `tests/test_requests.py::test_requests_unknown_id`: `chitty requests REQ-99` exits non-zero with `no request REQ-99`.
- [ ] `tests/test_requests.py::test_main_commit_records_status`: with autocommit on, `chitty edit <ID> -s todo` in `plinth`'s main checkout records `todo`; with autocommit off the same edit records nothing.
- [ ] `tests/test_requests.py::test_landing_records_every_requested_ticket`: one plan branch that pulls two requests (provisional IDs) and lands records both final IDs and statuses.

## History

- 2026-12-11T23:46:07Z youthful-russet-wren → planning
- 2026-12-11T23:46:14Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T23:49:06Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:49:38Z youthful-russet-wren: cold read
- 2026-12-11T23:49:39Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:51:35Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T23:54:00Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:54:29Z youthful-russet-wren: cold read
- 2026-12-11T23:54:30Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:56:32Z youthful-russet-wren: changed description
- 2026-12-11T23:56:37Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T23:56:51Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T23:58:27Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:58:55Z youthful-russet-wren: cold read
- 2026-12-11T23:58:56Z youthful-russet-wren cold-read → planning
- 2026-12-12T00:02:17Z youthful-russet-wren planning → todo
- 2026-12-12T00:02:21Z youthful-russet-wren: renumbered from TASK-FD7JEX
