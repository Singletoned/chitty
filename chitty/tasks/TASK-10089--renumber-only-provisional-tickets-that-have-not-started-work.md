---
title: Renumber only provisional tickets that have not started work
status: done
labels:
  - bug
created: 2026-11-28
---

## Description

Decided with the person, 2026-11-28: renumbering never changes the ID of a ticket in `doing`, `blocked`, `error`, `review`, `done` or `dropped`. From `doing` onward the ID is in branch names, logs, notes and conversations. Only `backlog`, `to-plan`, `planning`, `cold-read` and `todo` tickets are renumbered, on `main` and on branches.

Evidence: on 2026-11-27 (commit `1a0f760c4`) a planner ran bare `chitty renumber` on `main`, which renumbers every provisional ticket there, and `TASK-FER4EB`, already `done`, became `TASK-10082`. Its old ID stopped resolving everywhere it had been cited.

Change, in `Repo._plan_provisional_renumbering` (`src/chitty/store.py`):

- Add `RENUMBERABLE_STATUSES` to `src/chitty/model.py`: the `STATUSES` before `doing`.
- Bare renumber (`candidates is None`) leaves out a ticket whose status is not in `RENUMBERABLE_STATUSES`. It is not added to `skipped`, because `chitty land` (`src/chitty/land.py`) and the runner refuse when anything is skipped, and such a ticket keeps its provisional ID on purpose.
- An explicit candidate (`chitty renumber <path>`) in another status raises ``ChittyError("cannot renumber <id>: status <status>; only tickets before `doing` are renumbered")``, and nothing is written.
- A left-out ticket keeps its ID, file name and `provisional: true`, but mentions of renumbered tickets in it are still rewritten, as for any other ticket, so its links stay valid.

Out of scope: accepting an ID instead of a path (`TASK-10097` follow-up), explaining a skipped number (`TASK-10123`).

## Acceptance Criteria

- [x] Property in `tests/test_renumber_provisional.py` (Hypothesis): on `main` with provisional tickets in drawn statuses (each drawn from all of `STATUSES`), some of which mention others, bare `chitty renumber` renumbers exactly the tickets whose status is in `RENUMBERABLE_STATUSES`. Every other ticket keeps its file name and `provisional: true`, changes only where it mentions a renumbered ID, and none appears in stderr as `not renumbered`.
- [x] In `tests/test_renumber_provisional.py`: `chitty renumber <path>` of a provisional `done` ticket exits non-zero with `cannot renumber <id>: status done`, and no file or commit changes.
- [x] Regression tests: `tests/test_renumber_provisional.py`, `tests/test_land.py` and `tests/test_landing.py` pass.

## Plan

Add status-filtering property and explicit refusal tests, verify they fail, then filter provisional candidates while retaining all writable references. Update the CLI design and run formatting and checks.

## Notes

Before the fix, both new tests failed: bare renumber changed a done ticket and explicit renumber succeeded instead of refusing.

Reviewed: Status filtering and explicit refusal meet the requirements.
1: pass - make check passes the Hypothesis property; applying the test and model constant to the merge base and running pytest -q tests/test_renumber_provisional.py -k only_unstarted_provisional_tickets_are_renumbered fails on the todo/done example because the done ID is renumbered.
2: pass - make check passes the explicit refusal test; the same merge-base pytest run with -k explicit_done_provisional_is_refused_without_changes fails with exit code 0 instead of 1.
3: pass - make check passes the full suite, including all three requested regression files (1406 passed).

## Summary

Renumber only provisional tickets before doing; refuse explicit later-status candidates while updating references in retained tickets. Added status property and refusal tests, verified both fail before the fix, and passed the requested regression tests and make check.

## History

- 2026-11-28T13:02:00Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:00Z mellow-pearl-adder: changed notes
- 2026-11-28T19:41:26Z mellow-pearl-adder backlog → planning
- 2026-11-28T19:41:28Z mellow-pearl-adder: replaced notes; changed title, labels, description
- 2026-11-28T19:41:36Z mellow-pearl-adder: changed acceptance criteria
- 2026-11-28T19:41:36Z mellow-pearl-adder planning → cold-read
- 2026-11-28T19:42:48Z mellow-pearl-adder cold-read → planning
- 2026-11-28T19:42:50Z mellow-pearl-adder: changed description, acceptance criteria
- 2026-11-28T19:42:50Z mellow-pearl-adder planning → todo
- 2026-11-28T19:46:13Z zesty-ochre-lapwing todo → doing
- 2026-11-28T19:48:23Z zesty-ochre-lapwing: wrote the plan
- 2026-11-28T19:48:52Z zesty-ochre-lapwing: changed notes
- 2026-11-28T19:52:20Z zesty-ochre-lapwing: changed summary
- 2026-11-28T19:54:15Z zesty-ochre-lapwing doing → review
- 2026-11-28T20:02:26Z upbeat-hazel-newt: changed notes; ticked acceptance criteria
- 2026-11-28T20:02:26Z upbeat-hazel-newt review → done
- 2026-12-06T13:26:58Z plan-loop: changed description
