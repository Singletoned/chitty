---
title: Retry failed landings in `chitty run --errors` without an agent
status: todo
labels:
  - epic:TASK-10154
created: 2026-12-03
moved_from: TASK-Y3Y5N6
---

## Description

A ticket whose review passed but whose landing then failed for a reason outside it (a suspended Docker on 2026-12-05, a dirty main checkout for echonomicon `TASK-199`) sits in `error` with History ending `done → error`. Its error note says to run `chitty run --errors`, which starts a repair agent for a branch that needs no change. Setting the ticket back to `done` already works by hand: at the start of every `chitty run` without `--ticket`, `_land_pending` in `src/chitty/run.py` lands each `done` ticket that has a local branch, with no agent.

Make `chitty run --errors` do that step itself:

- Add `Task.only_failed_to_land() -> bool` in `src/chitty/model.py`, next to `transitions()`: true exactly when the last pair of `transitions()` is `("done", "error")`.
- Add an internal field `retry_landing: bool = False` to `Edit` in `src/chitty/store.py`, documented like `skip_verdicts` and not exposed in the CLI or MCP. Give `direct_done_refusal` a matching keyword argument: with it, `error → done` with a note is allowed for a non-human actor. Every other case is unchanged.
- Add `_reopen_failed_landings(main_repo: Repo) -> None` in `src/chitty/run.py`. For each unarchived `error` ticket with `only_failed_to_land()` true and a local branch named after it (the lower-case ID), get its worktree with `_worktree(main_repo.root, NextAction("review", task_id), main_repo.config.main_branch)` and edit it there: `Repo(worktree, main_repo.config).edit(task_id, Edit(status="done", note=..., retry_landing=True, skip_verdicts=True, skip_current_version=True))`. The note is ``Landing retry: the review passed and only the landing failed, so `chitty run --errors` retries it without an agent.`` A ticket without a branch stays in `error` for the repair agent.
- In `run()`, call it just before `_land_pending(main_repo)`, only when `modes` contains `"errors"`. `_land_pending` then lands those tickets as it does today.
- In `_runner_error_note`, for the `landing` phase, end the note with ``Retry: fix the cause, then `chitty run --errors` retries the landing without an agent.`` instead of `ERROR_RETRY`.

Out of scope: `--ticket` and runs without `--errors`; limiting repeated retries; how `_land_pending` handles a landing that fails again; whether a bare move to `review` counts as review work.

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/test_model.py::test_only_failed_to_land`: over generated History sections mixing status transitions (any old and new statuses) with lines that are not transitions, `Task.only_failed_to_land()` is true exactly when the last pair of `transitions()` is `("done", "error")`.
- [ ] New test `tests/test_run_repair_mode.py::test_errors_lands_failed_landing_without_agent`, using the `runner` fixture with `setup = "true"` and `check = "true"` set in `chitty.toml`: a ticket gets a branch named after it with a commit ahead of `main`, and its copy on that branch is in `error` with History ending `done → error` (set with `chitty edit` in the branch worktree). After `chitty run --errors`, `runner.invocations_seen()` is empty, the branch commit is on `main`, and the ticket is `done` on `main`. Regression test: `tests/test_run_repair_mode.py::test_error_ticket_gets_repair_mode` passes.
- [ ] Update `tests/test_property_runner_error_note.py::test_note` and `tests/test_property_runner_error_note.py::test_extra_output_has_blank_line_before_fence` so that the expected note ends with the landing retry sentence from the Description when the phase is `landing`, and with `ERROR_RETRY` for every other phase.

## History

- 2026-12-03T08:11:41Z plan-loop → backlog
- 2026-12-03T08:13:04Z plan-loop: renumbered from TASK-Y3Y5N6
- 2026-12-05T09:03:47Z mellow-ginger-raven backlog → planning
- 2026-12-05T09:04:05Z mellow-ginger-raven: changed title, description, acceptance criteria
- 2026-12-05T09:04:05Z mellow-ginger-raven planning → cold-read
- 2026-12-05T09:04:14Z mellow-ginger-raven: changed description
- 2026-12-05T09:05:47Z mellow-ginger-raven: changed title, description, acceptance criteria
- 2026-12-05T09:05:47Z mellow-ginger-raven cold-read → planning
- 2026-12-05T09:06:01Z mellow-ginger-raven planning → cold-read
- 2026-12-05T09:07:22Z mellow-ginger-raven: changed description, acceptance criteria
- 2026-12-05T09:07:22Z mellow-ginger-raven cold-read → planning
- 2026-12-05T09:07:34Z mellow-ginger-raven: changed owner
- 2026-12-05T09:07:34Z mellow-ginger-raven planning → todo
