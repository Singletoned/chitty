---
title: Refuse archiving a `dropped` ticket
status: done
labels:
  - epic:TASK-599
priority: high
depends_on:
  - TASK-599
created: 2026-11-24
---

## Description

`TASK-599` added the `dropped` status. Decided with the person, 2026-11-22: dropped tickets stay visible, so we can see whether agents drop tickets that should have been built (when they may go, by age, is `TASK-600`). Today `chitty archive <id>` archives a dropped ticket.

Change, in `src/chitty/store.py`: `chitty archive <id>` on a `dropped` ticket raises `ChittyError` `<id> is dropped; dropped tickets are kept visible and cannot be archived` before any file is changed, in every `archive` mode. Check it in `Repo._set_archived` only when `archived` is true (restoring a dropped ticket archived before this change still works), after the existing planning-claim check, and before `_delete_done`'s `is not done` check, so `archive = "delete"` gives the same message.

`chitty archive` with no ID already archives only `done` tickets; the regression test pins that (extend `test_archive_all_done_tasks` in `tests/test_cli.py` with a `dropped` ticket, or add one beside it).

Tests: add to the existing `tests/test_status_dropped.py`, writing the `dropped` fixture by replacing `status:` in the file. For the delete mode, use the `tests/support.py` `CONFIG` with `archive = "delete"` added. No property: two fixed modes.

Out of scope: `chitty edit` rules for dropping (`TASK-652`), `chitty add` (`TASK-653`).

## Acceptance Criteria

- [x] `chitty archive TASK-1` on a `dropped` ticket is refused with `TASK-1 is dropped; dropped tickets are kept visible and cannot be archived`, the file byte-identical and still in `chitty/tasks/`, with `archive = "move"` and with `archive = "delete"`; both fail before the change
- [x] Regression tests: `chitty archive` with no ID archives a `done` ticket and leaves a `dropped` one in `chitty/tasks/`; `make check` passes

## Plan

Add a shared dropped-status refusal at the archive boundaries, preserving restore; test both modes before fixing and pin bulk archive behavior, then run checks.

## Notes

Before the fix, the focused test failed in both modes: move archived the ticket and delete reported not done.

The cleanup regression fixture archived every status, so it now constructs a previously archived dropped ticket directly; cleanup coverage remains intact.

Reviewed: implementation and complete diff checked.
1: pass - focused test passes in make check; applied test to merge base and ran pytest with PYTHONPATH pointing to its src: delete failed with not done, move failed because archive succeeded. Restore test also passes.
2: pass - test_archive_all_done_tasks verifies done tickets archived and dropped file unchanged; make check passed (1298 tests, 686 subtests).

Runner error (landing): cannot renumber TASK-SNYWDV: TASK-604 links to it in depends_on

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-654`

Error output:

```text
Resolve the landing problem in /Users/singletoned/src/singletoned/chitty/.worktrees/task-654 or the main checkout before retrying.
```

Waiting (decided by the person, 2026-11-27): this landing failure comes from `main`, not this branch. Landing renumbered provisional tickets already on `main`; `TASK-10068` fixes that. Once `TASK-10068` is `done`, retry with `chitty run --errors`.

Landing blocker resolved on main: TASK-10068 is done and commit `e7089f5dd` restricts branch renumbering to provisional tickets absent from main. The preserved implementation is commit `7384b4b0f`. Return to review for the runner to retry landing; no implementation changes were needed.

Reviewed: inspected the complete diff and archive boundaries.
1: pass - make check passed; applying the focused test to the merge base and running pytest produced failures in both modes: delete returned not done, and move archived successfully. Restore test passes.
2: pass - bulk archive regression passes in make check, which passed 1361 tests and 728 subtests.

## Summary

Refuse archiving dropped tickets in move and delete modes; preserve restoration and bulk archive behavior. Focused tests failed in both modes before the fix; make check passes.

## History

- 2026-11-24T08:45:30Z sunny-hazel-gannet → planning
- 2026-11-24T09:27:49Z sunny-hazel-gannet: changed dependencies
- 2026-11-24T22:32:19Z sunny-hazel-gannet: changed notes
- 2026-11-26T19:00:44Z zesty-ginger-newt: changed notes
- 2026-11-26T19:00:44Z zesty-ginger-newt planning → to-plan
- 2026-11-26T19:00:59Z zesty-ginger-newt: replaced notes; changed dependencies, description, acceptance criteria
- 2026-11-26T19:00:59Z zesty-ginger-newt to-plan → planning
- 2026-11-26T19:01:13Z zesty-ginger-newt planning → cold-read
- 2026-11-26T19:05:32Z zesty-ginger-newt: changed description
- 2026-11-26T19:05:32Z zesty-ginger-newt cold-read → planning
- 2026-11-26T19:05:43Z zesty-ginger-newt planning → todo
- 2026-11-26T22:48:45Z intrepid-fawn-falcon todo → doing
- 2026-11-26T22:52:46Z intrepid-fawn-falcon: wrote the plan
- 2026-11-26T22:53:18Z intrepid-fawn-falcon: changed notes
- 2026-11-26T22:59:30Z intrepid-fawn-falcon: changed notes, summary
- 2026-11-26T23:01:42Z intrepid-fawn-falcon doing → review
- 2026-11-26T23:07:59Z able-hazel-toad: changed notes; ticked acceptance criteria
- 2026-11-26T23:07:59Z able-hazel-toad review → done
- 2026-11-26T23:10:39Z able-hazel-toad: changed notes
- 2026-11-26T23:10:39Z able-hazel-toad done → error
- 2026-11-27T08:55:26Z mellow-amber-wren: changed notes
- 2026-11-27T11:08:42Z quick-pearl-yellowhammer: changed notes
- 2026-11-27T11:08:42Z quick-pearl-yellowhammer error → review
- 2026-11-27T22:32:33Z daring-quartz-falcon: changed notes
- 2026-11-27T22:32:33Z daring-quartz-falcon review → done
