---
title: Track requested tickets' status; `chitty requests` shows it
status: done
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

- [x] `tests/test_requests.py::test_request_status_follows_main`: projects `app` and `plinth` (temporary `XDG_DATA_HOME`); after `app` sends a request, `chitty requests` in `app` shows it `waiting`; after `plinth` pulls it in a plan worktree it shows `pulled`; after that branch lands, the landed ticket ID and `to-plan`; setting the ticket to `todo` in another `plinth` plan worktree changes nothing until that branch lands, then shows `todo`; after a landed `chitty edit <ID> -s dropped --summary "Not ours"` it shows `dropped` and `  summary: Not ours`; `chitty requests REQ-1 --json` matches the shape above.
- [x] `tests/test_requests.py::test_runner_landing_records_status`: when `chitty run` works and lands the requested ticket in `plinth` (with a stub agent command, as other runner tests do), `chitty requests` in `app` shows it `done`.
- [x] `tests/test_requests.py::test_requests_unknown_id`: `chitty requests REQ-99` exits non-zero with `no request REQ-99`.
- [x] `tests/test_requests.py::test_main_commit_records_status`: with autocommit on, `chitty edit <ID> -s todo` in `plinth`'s main checkout records `todo`; with autocommit off the same edit records nothing.
- [x] `tests/test_requests.py::test_landing_records_every_requested_ticket`: one plan branch that pulls two requests (provisional IDs) and lands records both final IDs and statuses.

## Plan

Strengthen the reviewed integration tests to exercise real cross-project plan and runner workflows and verify both final landed IDs; fix any defects exposed, then run checks and hand off.

## Notes

### 2026-12-12T01:22:02Z able-ginger-marten

Decided: preserve the existing pulled ticket ID separately from the landed snapshot, because a pulled provisional ID is not a tracked ticket and existing request records must remain readable.

### 2026-12-12T01:22:22Z able-ginger-marten

Baseline: new request-status and unknown-ID tests fail because the requests command does not exist.

### 2026-12-12T01:28:15Z able-ginger-marten

Baseline: main-commit, multi-ticket landing and runner-landing tests fail on the original tree because request_status is absent. An initial archive run accidentally loaded the current editable installation; setting PYTHONPATH to the archive src corrected the baseline. Full suite initially exposed test_land_edit using non-ticket text; tracking now ignores files without request labels.

### 2026-12-12T01:54:16Z able-ginger-marten

The full suite hung after 57%: inbox pull holds the shared request lock while finalizing an autocommit on main, which now attempts to acquire the same lock to record the committed ticket. Fixing the lock to be reentrant for nested calls in the same thread.

### 2026-12-12T03:35:57Z able-ginger-marten

Full test attempts timed out without a result: the first stopped at 57%, and subsequent four-worker and verbose runs also exceeded their command timeouts. Focused request/landing tests passed earlier; make check passed. No test failure was reported in these timed-out runs.

### 2026-12-12T08:05:52Z youthful-ochre-lapwing

Review failed (tests): The specified end-to-end scenarios and final-ID assertions are incomplete. `make check` passes; `.venv/bin/pytest -q tests/test_requests.py` passes (11 tests). In a detached merge-base worktree with the changed test file and `PYTHONPATH` set to its `src`, the five criterion tests all fail: the first two CLI tests report `No such command 'requests'`; the other three report `ImportError: cannot import name 'request_status'`.
1: fail - `test_request_status_follows_main` stops after pulling directly in the main checkout; it never pulls in a plan worktree or exercises either landing, branch isolation, dropped summary, or tracked JSON. Add the specified end-to-end scenario (some later behavior is separately exercised by the multi-ticket test).
2: fail - `test_runner_landing_records_status` manually labels an existing ticket and checks the shared-state helper, rather than pulling a request into plinth, running the worker and checking `chitty requests` in app. Exercise the requested workflow and user-visible output.
3: pass - `test_requests_unknown_id` passes and fails on the merge base with `No such command 'requests'`.
4: pass - `test_main_commit_records_status` passes and fails on the merge base with missing `request_status`; it verifies committed and uncommitted edits.
5: fail - `test_landing_records_every_requested_ticket` checks only that the two recorded IDs differ and the first has a short suffix, not that either is the corresponding final landed ticket ID. Assert both against the actual landed tickets, including renumbering.

### 2026-12-12T09:06:50Z lively-fawn-marten

Reviewed: make check and .venv/bin/pytest -q tests/test_requests.py pass (11 tests). In a detached merge-base worktree with the branch test file copied in, PYTHONPATH=<base>/src .venv/bin/pytest -q <base>/tests/test_requests.py -k 'test_request_status_follows_main or test_runner_landing_records_status or test_requests_unknown_id or test_main_commit_records_status or test_landing_records_every_requested_ticket' fails all five as expected.
1: pass - lifecycle test covers plan pull, landings, isolation, summary and JSON; base lacks requests command.
2: pass - runner integration shows done in app; base lacks requests command.
3: pass - unknown ID reports no request REQ-99; base lacks requests command.
4: pass - main autocommit and disabled autocommit tested; base lacks request_status.
5: pass - both renumbered IDs match landed ticket labels and statuses; base lacks request_status.

## Summary

Expanded integration coverage for cross-project request lifecycle, runner landing, and both renumbered ticket IDs. The request tests and make check pass; prior review confirmed all five criterion tests fail on the merge base.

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
- 2026-12-12T01:18:57Z able-ginger-marten todo → doing
- 2026-12-12T01:21:21Z able-ginger-marten: ran work with agent_command
- 2026-12-12T01:21:38Z able-ginger-marten: wrote the plan
- 2026-12-12T01:22:02Z able-ginger-marten: changed notes
- 2026-12-12T01:22:22Z able-ginger-marten: changed notes
- 2026-12-12T01:28:15Z able-ginger-marten: changed notes
- 2026-12-12T01:54:16Z able-ginger-marten: changed notes
- 2026-12-12T03:35:57Z able-ginger-marten: changed notes, summary
- 2026-12-12T05:10:51Z able-ginger-marten: changed owner
- 2026-12-12T05:10:51Z able-ginger-marten doing → review
- 2026-12-12T05:10:58Z able-ginger-marten: changed summary
- 2026-12-12T07:27:19Z youthful-ochre-lapwing: ran review with agent_command
- 2026-12-12T08:05:52Z youthful-ochre-lapwing: changed acceptance criteria, notes
- 2026-12-12T08:05:52Z youthful-ochre-lapwing review → doing
- 2026-12-12T08:55:08Z friendly-silver-otter: ran work with agent_command
- 2026-12-12T08:55:21Z friendly-silver-otter: wrote the plan
- 2026-12-12T08:57:52Z friendly-silver-otter: changed summary
- 2026-12-12T09:01:13Z friendly-silver-otter: changed owner
- 2026-12-12T09:01:13Z friendly-silver-otter doing → review
- 2026-12-12T09:05:43Z lively-fawn-marten: ran review with agent_command
- 2026-12-12T09:06:50Z lively-fawn-marten: changed notes; ticked acceptance criteria
- 2026-12-12T09:06:50Z lively-fawn-marten review → done
