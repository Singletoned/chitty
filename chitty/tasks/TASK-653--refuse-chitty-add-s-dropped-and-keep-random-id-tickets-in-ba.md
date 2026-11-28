---
title: Refuse `chitty add -s dropped`, and keep random-ID tickets in `backlog`
status: done
labels:
  - epic:TASK-599
priority: high
depends_on:
  - TASK-599
created: 2026-11-24
---

## Description

`TASK-599` added the `dropped` status. Creating a ticket as `dropped` makes no sense (it is closed before anyone sees it, and `chitty add` has no `--summary` for the reason `TASK-652` requires), so refuse it.

Change, in `Repo.add` in `src/chitty/store.py`: when the requested status is `dropped`, raise `ChittyError` `create the ticket, then drop it with chitty edit -s dropped --summary` before anything is written. Put the check before the line that forces a random-ID context's ticket to `backlog`, so `chitty add -c backlog -s dropped` is refused too rather than silently creating a `backlog` ticket.

Random-ID contexts keep their rule that every ticket there is `backlog` (decided with the person, 2026-11-23; contexts are being removed by `TASK-262` and `TASK-267`): the existing check in `Repo._edit_stored` already refuses `-s dropped` there, and the regression test pins that.

Tests: add to the existing `tests/test_status_dropped.py`. For the random-ID cases, add the `BACKLOG` context table as `tests/test_backlog_context.py` does; the add refusal happens before an ID is drawn, so only the `edit` case needs its `_random_number` patch. The random-ID guard runs early in `_edit_stored`, before `TASK-652`'s post-edit Summary check, so the regression test keeps its message either way. No property: two fixed cases.

Out of scope: `chitty edit` rules for dropping (`TASK-652`), archiving (`TASK-654`).

## Acceptance Criteria

- [x] `chitty add T -d x -s dropped` and `chitty add Idea -c backlog -s dropped` are each refused with `create the ticket, then drop it with chitty edit -s dropped --summary` and create no file; both fail before the change
- [x] Regression tests: `chitty edit <id> -s dropped --summary x` on a `backlog`-context ticket is refused with a message containing `chitty move <id> tasks` and a byte-identical file; `make check` passes

## Plan

Add CLI tests for both refused creations and the random-ID edit guard, confirm creation tests fail, then validate dropped status before random-ID coercion in Repo.add and run formatting and checks.

## Notes

Before the fix, the focused creation test failed for both normal and random-ID contexts: both commands created a ticket instead of refusing. The edit regression passed.

The first make check exposed three existing tests that create every status directly; updated their fixtures to preserve dropped-status coverage using valid creation followed by a status change.

Review check first failed on unrelated timeout descendant cleanup test; the immediately preceding full make check passed. Reported the intermittent failure as a suggestion.

Reviewed: implementation and complete diff checked.
1: pass - creation tests pass in make check; at merge base both subtests failed with exit code 0 and created TASK and BACKLOG files when refusal was expected.
2: pass - backlog edit regression verifies the move message and identical bytes; make check passed (1298 tests).

Runner error (landing): cannot renumber TASK-SNYWDV: TASK-604 links to it in depends_on

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-653`

Error output:

```text
Resolve the landing problem in /Users/singletoned/src/singletoned/chitty/.worktrees/task-653 or the main checkout before retrying.
```

Waiting (decided by the person, 2026-11-27): this landing failure comes from `main`, not this branch. Landing renumbered provisional tickets already on `main`; `TASK-10068` fixes that. Once `TASK-10068` is `done`, retry with `chitty run --errors`.

Landing blocker resolved: TASK-10068 is done and its fix commit e7089f5dd is on main. Retry landing after review.

Reviewed: complete diff inspected.
1: pass - make check passes the creation tests; on the merge base with branch tests applied, pytest tests/test_status_dropped.py::TestDroppedStatus::test_add_dropped_is_refused failed both subtests (exit 0 instead of 1, creating TASK and BACKLOG files).
2: pass - backlog edit regression checks the move message and identical bytes; make check passed (1353 tests, 724 subtests).

## Summary

Refused dropped status before creating tickets, including random-ID contexts; retained backlog edit guard and updated existing all-status test fixtures. Both creation cases failed before the fix; make check passes.

## History

- 2026-11-24T08:45:27Z sunny-hazel-gannet → planning
- 2026-11-24T09:27:45Z sunny-hazel-gannet: changed dependencies
- 2026-11-24T22:32:17Z sunny-hazel-gannet: changed notes
- 2026-11-26T19:00:12Z zesty-ginger-newt: changed notes
- 2026-11-26T19:00:12Z zesty-ginger-newt planning → to-plan
- 2026-11-26T19:00:20Z zesty-ginger-newt: replaced notes; changed dependencies, description, acceptance criteria
- 2026-11-26T19:00:20Z zesty-ginger-newt to-plan → planning
- 2026-11-26T19:00:29Z zesty-ginger-newt planning → cold-read
- 2026-11-26T19:05:19Z zesty-ginger-newt: changed description
- 2026-11-26T19:05:19Z zesty-ginger-newt cold-read → planning
- 2026-11-26T19:05:25Z zesty-ginger-newt planning → todo
- 2026-11-26T22:25:59Z quick-ochre-dormouse todo → doing
- 2026-11-26T22:31:34Z quick-ochre-dormouse: wrote the plan
- 2026-11-26T22:31:58Z quick-ochre-dormouse: changed notes
- 2026-11-26T22:37:18Z quick-ochre-dormouse: changed notes
- 2026-11-26T22:41:39Z quick-ochre-dormouse: changed summary
- 2026-11-26T22:44:58Z quick-ochre-dormouse: changed notes
- 2026-11-26T22:47:30Z quick-ochre-dormouse doing → review
- 2026-11-26T22:54:19Z golden-teal-raven: changed notes; ticked acceptance criteria
- 2026-11-26T22:54:19Z golden-teal-raven review → done
- 2026-11-26T22:58:02Z golden-teal-raven: changed notes
- 2026-11-26T22:58:02Z golden-teal-raven done → error
- 2026-11-27T08:55:23Z mellow-amber-wren: changed notes
- 2026-11-27T10:54:06Z upbeat-hazel-adder: changed notes
- 2026-11-27T10:57:15Z upbeat-hazel-adder error → review
- 2026-11-27T12:34:23Z tidy-pearl-adder: changed notes
- 2026-11-27T12:34:23Z tidy-pearl-adder review → done
