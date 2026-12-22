---
title: '`chitty land`: print renumbered IDs'
status: done
priority: medium
created: 2026-12-21
moved_from: TASK-F84NGH
---

## Description

A ticket created on a branch has a provisional ID, such as `TASK-C3XX56`. `chitty land` gives it its final number but prints only `landed <commit or branch>`. In echonomicon on 2026-12-19, an agent went on using `TASK-C3XX56` after landing, so the owner could not find the ticket and another project's note kept the dead ID.

Change: when landing gives a ticket a new ID, print one line on stdout for it, before the `landed` line:

`renumbered TASK-C3XX56 -> TASK-292`

Two functions renumber, and between them they cover every landing:

- `land` in `src/chitty/land.py`, for `plan/` branches, and ticket branches with only ticket files. It undoes the renumbering when it refuses, so print the lines straight after `main` moves. The steps after that can fail when the ticket has already landed.
- `_renumber_and_fast_forward` in `src/chitty/run.py`, for `hotfix/` branches and for ticket branches with code, whether landed by `chitty land` or `chitty run`. It keeps the renumbering on the branch even if the fast-forward fails, so print the lines straight after renumbering.

Add the new output to the `renumber` entry in `docs/plan/cli.md`, which already describes what the runner prints.

Out of scope:

- Warning about old IDs cited on the same branch: landing already rewrites them, including in notes.
- Old IDs in other projects or in messages already sent. Commands given an old ID already name the new one.
- The output of `chitty renumber`.

No property test: the line is fixed text built from pairs that existing code already produces, and landing runs real Git processes.

## Acceptance Criteria

- [x] New test `tests/test_land.py::test_land_prints_renumbered_ids`: `chitty land` on a `plan/` branch with two provisional tickets and an edit to an existing ticket prints exactly two `renumbered <old ID> -> <new ID>` lines on stdout, then the `landed` line. Each new ID is the one that ticket has on `main`.
- [x] New test `tests/test_land.py::test_land_prints_renumbered_ids_on_failure`: when renaming planning records fails after `main` has moved, the `renumbered` line is still printed. When `land` refuses because a planning record already exists under the new ID, no `renumbered` line is printed.
- [x] Landing one provisional ticket prints its `renumbered` line once on stdout in both of these: `chitty land` on a `hotfix/` branch (new test `tests/test_land.py::test_land_hotfix_prints_renumbered_id`), and a ticket branch with code landed through `_land`, which `chitty run` uses (`tests/test_landing.py::test_landing_renumbers_provisional_ticket`, extended).

## Plan

Add stdout reporting at the two specified renumbering commit points; exercise planning success and failure, hotfix landing, and runner landing with real Git fixtures, then document and run checks.

## Notes

### 2026-12-22T09:56:50Z sunny-jade-yellowhammer

Before the fix, all four focused landing tests failed on missing renumbered stdout lines (pytest, 4 failed).

### 2026-12-22T10:19:54Z mellow-teal-badger

Reviewed: make check and make test passed (2325 tests). Applied the branch test diff to detached merge base 2a4dbe55 and ran the four named tests with uv run pytest -q; all four failed on missing output, as expected.
1: pass - test_land_prints_renumbered_ids passes and verifies both mappings against main and the final landed line; it failed at the mapping assertion on the base.
2: pass - test_land_prints_renumbered_ids_on_failure passes for retained mapping after rename failure and no output on collision; it failed on missing retained mapping on the base.
3: pass - test_land_hotfix_prints_renumbered_id and test_landing_renumbers_provisional_ticket pass; both failed on missing mapping on the base.

## Summary

Landing now reports retained provisional-to-final ID mappings on stdout. Added planning, failure, hotfix and runner coverage; make check and make test pass (2323 tests).

## History

- 2026-12-21T20:41:49Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:49Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:48Z quick-zinc-ibis: changed title, priority
- 2026-12-21T20:47:48Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-F84NGH
- 2026-12-21T22:01:48Z plan-loop to-plan → planning
- 2026-12-21T22:03:26Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-21T22:03:33Z plan-loop planning → cold-read
- 2026-12-21T22:04:02Z plan-loop: cold read
- 2026-12-21T22:04:08Z plan-loop cold-read → planning
- 2026-12-21T22:04:25Z plan-loop: changed description, acceptance criteria
- 2026-12-21T22:04:27Z plan-loop: changed acceptance criteria
- 2026-12-21T22:04:35Z plan-loop planning → cold-read
- 2026-12-21T22:05:10Z plan-loop: cold read
- 2026-12-21T22:05:12Z plan-loop cold-read → planning
- 2026-12-21T22:05:34Z plan-loop: changed description, acceptance criteria
- 2026-12-21T22:05:41Z plan-loop planning → cold-read
- 2026-12-21T22:06:03Z plan-loop: cold read
- 2026-12-21T22:06:05Z plan-loop cold-read → planning
- 2026-12-21T22:06:11Z plan-loop: changed description
- 2026-12-21T22:06:11Z plan-loop planning → to-approve
- 2026-12-21T23:23:48Z human to-approve → todo
- 2026-12-22T09:50:19Z sunny-jade-yellowhammer todo → doing
- 2026-12-22T09:55:48Z sunny-jade-yellowhammer: ran work with agent_command
- 2026-12-22T09:56:00Z sunny-jade-yellowhammer: wrote the plan
- 2026-12-22T09:56:50Z sunny-jade-yellowhammer: changed notes
- 2026-12-22T10:02:28Z sunny-jade-yellowhammer: changed summary
- 2026-12-22T10:06:11Z sunny-jade-yellowhammer: changed owner
- 2026-12-22T10:06:11Z sunny-jade-yellowhammer doing → review
- 2026-12-22T10:13:44Z mellow-teal-badger: ran review with agent_command
- 2026-12-22T10:19:54Z mellow-teal-badger: changed notes; ticked acceptance criteria
- 2026-12-22T10:19:54Z mellow-teal-badger review → done
