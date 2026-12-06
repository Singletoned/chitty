---
title: '`chitty cold-read`: move status to cold-read and back'
status: done
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10214
created: 2026-12-03
moved_from: TASK-B4QQ26
---

## Description

The planning guide has the planner run `chitty edit <ID> -s cold-read`, then `chitty cold-read <ID>`, then `chitty edit <ID> -s planning`. `cold_read` in `src/chitty/run.py` only starts the reader. Make it do both moves, so a planner with `cold_read_command` set runs one command.

Change `cold_read` in `src/chitty/run.py` (`cli.py` stays a thin wrapper):

- Before anything else, read the ticket's status in this checkout. Refuse with a plain error naming the status unless it is `planning` or `cold-read`. This replaces the current lookup of other worktrees for this command; `chitty guide cold-read` keeps it.
- If the ticket is `planning`, move it to `cold-read` through `Repo.edit_current`, as `chitty edit -s` does, and print the move's warnings to stderr. If it is already `cold-read`, skip this move.
- Build the prompt and run the reader as today. Build it after the move: `guide("cold-read", ...)` refuses a ticket that is not `cold-read`.
- Exit 0: move the ticket to `planning` the same way. Non-zero: leave it in `cold-read`, print `<ID> stays in cold-read; rerun chitty cold-read <ID>, or move it to planning`, and return the reader's code. If the move back fails, the error exits 1 as usual and the ticket stays in `cold-read`. A rerun then does not count as a second read, because `chitty check` counts moves into `cold-read` (`TASK-10214`).

Guide, after `TASK-10214` lands: in `src/chitty/roles/plan.md`, the bullet about running a reader says `chitty cold-read` makes both moves, and that the hand route is `-s cold-read`, `chitty guide cold-read <ID>` with your doubts, then `-s planning`. Cut the matching words from the claim bullet that `TASK-10214` rewords, so the guide does not grow. No test for wording.

Tests in `tests/test_cold_read_command.py`: the fixture adds its ticket in `cold-read`; add it in `planning` instead. `test_runs_reader_with_prompt_and_checkout_executable_without_writes` asserts no ticket file changes; drop that assertion and the words "without writes", and move the ticket to `cold-read` before it takes the expected prompt from `chitty guide cold-read`.

Out of scope: the hand route, how `chitty check` counts reads, refusing to run in the main checkout, and MCP (it has no cold-read tool).

## Acceptance Criteria

- [x] New test `tests/test_cold_read_command.py::test_moves_ticket_around_a_passing_read`: `chitty cold-read TASK-1` exits 0, the reader runs, and the ticket ends in `planning`. Starting from `planning` adds exactly one move into `cold-read` to its History; starting from `cold-read` adds none.
- [x] `tests/test_cold_read_command.py::test_status_refusal_and_exit_code` asserts: for each of `backlog`, `to-plan`, `to-approve`, `todo`, `doing`, `blocked`, `error`, `review`, `done` and `dropped`, the command exits 1 naming the status, the reader does not run and the ticket is unchanged; when the reader exits 3, the command exits 3, the ticket stays in `cold-read` and stderr says so; a passing rerun ends in `planning` with one move into `cold-read` in total. No property test: the statuses are a small fixed set, all tested.
- [x] Regression tests: `tests/test_cold_read_command.py` (all tests) and `make check` pass.

## Plan

Validate the local status, transition through Repo.edit_current around the reader while preserving successful-read events, update the planning guide and CLI tests, then run formatting and checks.

## Notes

### 2026-12-06T17:43:25Z brisk-violet-toad

Decided: cold-read counting discrepancy -> preserve successful-read events from TASK-10214, because that landed change counts successful reads rather than status moves; failed retries therefore still do not add a read.

### 2026-12-06T17:44:34Z brisk-violet-toad

Before implementation the new passing-read and failed-reader tests failed against the original command: planning was refused instead of starting the reader.

### 2026-12-06T17:53:16Z intrepid-fawn-eel

Reviewed: implementation and complete diff checked.
1: pass - pytest test_moves_ticket_around_a_passing_read passes both starts; with branch tests applied at merge base and PYTHONPATH set to its src, both fail on status or return code.
2: pass - pytest test_status_refusal_and_exit_code passes all status subtests and retry; at merge base it fails because the reader returns 1 instead of 3.
3: pass - pytest -q tests/test_cold_read_command.py: 10 passed, 13 subtests passed; make check passes.

## Summary

Cold-read now validates the local ticket, moves it into cold-read and returns it to planning after a successful reader; failures retain cold-read for retry. Updated the planning guide and command tests. make check and the cold-read command tests pass.

## History

- 2026-12-03T20:26:21Z plan-loop → to-plan
- 2026-12-03T20:26:45Z plan-loop: renumbered from TASK-B4QQ26
- 2026-12-04T09:12:40Z plan-loop: changed owner
- 2026-12-04T09:12:40Z plan-loop to-plan → planning
- 2026-12-04T09:14:24Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-04T09:14:24Z plan-loop planning → cold-read
- 2026-12-04T09:15:52Z plan-loop: changed description, acceptance criteria
- 2026-12-04T09:15:52Z plan-loop cold-read → planning
- 2026-12-04T09:15:59Z plan-loop planning → to-approve
- 2026-12-06T17:29:37Z human: changed owner
- 2026-12-06T17:29:37Z human to-approve → todo
- 2026-12-06T17:41:04Z brisk-violet-toad todo → doing
- 2026-12-06T17:43:25Z brisk-violet-toad: changed notes; wrote the plan
- 2026-12-06T17:44:34Z brisk-violet-toad: changed notes
- 2026-12-06T17:45:11Z brisk-violet-toad: changed summary
- 2026-12-06T17:49:12Z brisk-violet-toad: changed owner
- 2026-12-06T17:49:12Z brisk-violet-toad doing → review
- 2026-12-06T17:53:16Z intrepid-fawn-eel: changed notes; ticked acceptance criteria
- 2026-12-06T17:53:16Z intrepid-fawn-eel review → done
