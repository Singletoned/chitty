---
title: Require a Summary to drop a ticket, and refuse dropping a `done` one
status: done
labels:
  - needs-minor
  - epic:TASK-599
priority: high
depends_on:
  - TASK-599
created: 2026-11-24
---

## Description

`TASK-599` added the `dropped` status, so a ticket nobody will build can be closed without faking a review. Today `chitty edit <id> -s dropped` is accepted from any status with no reason. Decided with the person, 2026-11-22: dropping needs a reason, and a `done` ticket cannot be dropped.

Change, in `Repo._edit_stored` in `src/chitty/store.py`, checked on the task after the edit is applied, before anything is written:

- Resulting status `dropped` and previous status `done`: raise `ChittyError` `<id> is done; it cannot be dropped`.
- Resulting status `dropped` and the Summary section empty after `str.strip()` (missing, `--summary ""`, or whitespace only): raise `ChittyError` `dropping <id> needs a --summary saying why`. This applies to every edit of a dropped ticket, with or without `-s`, so `--note x` on a dropped ticket with no Summary is refused too.

Unchanged: leaving `dropped` for another status; `-s dropped` never needs `review`; no run-lock check.

Tests: add to the existing `tests/test_status_dropped.py` (`CliTestCase`; `RepoTestCase` config has review on). Write `done` and `dropped` fixtures by replacing `status:` in the file, as the existing tests do. Update its `test_edit_to_dropped`, which drops without a Summary. Summary refusals to cover, each asserting the message and a byte-identical file:

- `-s dropped` with no `--summary` on a ticket with no Summary (exits 0 if the ticket already has one);
- `-s dropped --summary ""` on a ticket with a Summary, and `--summary "   "` on one without;
- on a dropped ticket with a Summary: `--summary ""`; on a dropped ticket whose `## Summary` is only blank lines, and one with no Summary: `--note x`.

No property: a fixed set of statuses, all listed.

Out of scope: `chitty add -s dropped` (`TASK-653`), archiving (`TASK-654`), dependents (`TASK-600`).

## Acceptance Criteria

- [x] From each of `backlog`, `planning`, `cold-read`, `todo`, `doing`, `blocked`, `error` and `review`, `-s dropped --summary "Superseded by TASK-2."` exits 0 and the file has `status: dropped` and that Summary; from `done` it is refused with its message and the file is byte-identical; the `done` case fails before the change
- [x] Each Summary refusal listed in the Description gives `dropping TASK-1 needs a --summary saying why` and a byte-identical file, and fails before the change; `make check` passes

## Plan

Add CLI regression cases for all allowed source statuses and each refusal, verify they fail before the fix, then validate the resulting task before writing and run formatting and checks.

## Notes

Before the fix, pytest tests/test_status_dropped.py failed for the done case and all six summary refusal cases: each edit incorrectly exited 0.

Reviewed:
1: pass - make check passes; tests/test_status_dropped.py covers each source status and the done refusal with unchanged bytes. On merge-base with branch tests applied, python -m pytest tests/test_status_dropped.py -q fails the done test: expected exit 1, got 0.
2: pass - make check passes (1298 tests); the six summary refusal subtests check the message and unchanged bytes. On merge-base with branch tests applied, python -m pytest tests/test_status_dropped.py -q fails all six subtests: expected exit 1, got 0.

Runner error (landing): cannot renumber TASK-SNYWDV: TASK-604 links to it in depends_on

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-652`

Error output:

```text
Resolve the landing problem in /Users/singletoned/src/singletoned/chitty/.worktrees/task-652 or the main checkout before retrying.
```

Waiting (decided by the person, 2026-11-27): this landing failure comes from `main`, not this branch. Landing renumbered provisional tickets already on `main`; `TASK-10068` fixes that. Once `TASK-10068` is `done`, retry with `chitty run --errors`.

Landing blocker resolved by TASK-10068 on main. Bare chitty renumber in the preserved ticket worktree exits successfully with nothing to renumber; the implementation commit 4c61a39d5 remains intact.

Reviewed:
1: pass - make check passes; transition and done refusal tests pass. Applying branch tests at the merge base and running python -m pytest tests/test_status_dropped.py -q fails the done test with exit 0 instead of 1.
2: pass - make check passes (1351 tests); all six summary refusal cases pass, and on the merge base each fails with exit 0 instead of 1 using the same pytest command.

## Summary

Dropping now requires a nonblank Summary and cannot follow done; CLI regression tests cover allowed transitions and unchanged files on refusal. make check passes.

## History

- 2026-11-24T08:45:25Z sunny-hazel-gannet → planning
- 2026-11-24T08:45:42Z sunny-hazel-gannet: changed description
- 2026-11-26T18:59:24Z zesty-ginger-newt: changed notes
- 2026-11-26T18:59:24Z zesty-ginger-newt planning → to-plan
- 2026-11-26T18:59:33Z zesty-ginger-newt: replaced notes; changed description, acceptance criteria
- 2026-11-26T18:59:33Z zesty-ginger-newt to-plan → planning
- 2026-11-26T18:59:41Z zesty-ginger-newt planning → cold-read
- 2026-11-26T19:01:58Z zesty-ginger-newt cold-read → planning
- 2026-11-26T19:02:14Z zesty-ginger-newt planning → todo
- 2026-11-26T22:14:15Z brisk-amber-toad todo → doing
- 2026-11-26T22:18:00Z brisk-amber-toad: wrote the plan
- 2026-11-26T22:18:31Z brisk-amber-toad: changed notes
- 2026-11-26T22:21:59Z brisk-amber-toad: changed summary
- 2026-11-26T22:24:47Z brisk-amber-toad doing → review
- 2026-11-26T22:35:56Z rosy-coral-dormouse: changed notes; ticked acceptance criteria
- 2026-11-26T22:35:56Z rosy-coral-dormouse review → done
- 2026-11-26T22:40:42Z rosy-coral-dormouse: changed notes
- 2026-11-26T22:40:42Z rosy-coral-dormouse done → error
- 2026-11-27T08:55:21Z mellow-amber-wren: changed notes
- 2026-11-27T10:49:49Z youthful-ebony-toad: changed notes
- 2026-11-27T10:49:49Z youthful-ebony-toad error → review
- 2026-11-27T12:03:23Z quick-jade-raven: changed notes
- 2026-11-27T12:03:23Z quick-jade-raven review → done
