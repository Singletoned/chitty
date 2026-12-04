---
title: 'Check warns: blocked ticket with all dependencies done'
status: done
labels:
  - epic:TASK-70
created: 2026-11-13
---

## Description

A ticket set to `blocked` while it waits on other tickets stays blocked after they finish, because nothing reports it. In circuitry two tickets sat idle like this until a person asked why. Make `chitty check` warn about such tickets so the person or a planner moves them on.

Add a helper `_blocked_warnings` in `src/chitty/check.py`, beside `_unfinished_landed_warnings`, and call it from `check()`. It returns one `warning` for each ticket whose status is `blocked`, whose `depends_on` is not empty, and whose every dependency is finished, with exactly this message:

`blocked, but every depends_on ticket is done; move it on or drop the dependencies`

A dependency is finished when its single parsed file, among the tickets `check()` has already scanned (all contexts, live and archived), has status `done` or is archived (an archived ticket counts whatever its status). A dependency that does not resolve, does not parse or is used by more than one file is not finished. Do not read other branches. Add one line to `docs/plan/dependencies.md` describing the warning.

Out of scope:

- `epic:<name>` labels. Chitty no longer has parent tickets, and an epic name need not be a ticket ID.
- Moving tickets automatically, and changes to `chitty list` or `chitty next`.
- A blocked ticket with no `depends_on`: its obstacle is outside Chitty.

## Acceptance Criteria

- [x] New property test `tests/test_check_blocked_dependencies.py::TestBlockedDependencies::test_warns_only_when_every_dependency_is_done`, using Hypothesis: for a ticket with a varied status and 0 to 3 dependencies, each with a varied status and archived or not, `check()` returns a `warning` with the exact message above for that ticket exactly when it is `blocked`, has at least one dependency, and every dependency is `done` or archived. Set `blocked` through `Repo.edit` with a note.

## Plan

Add a property test and resolution edge cases, verify the warning test fails before implementation, then derive warnings from the existing scanned task and ID maps, document the behavior, and run checks and tests.

## Notes

### 2026-12-02T20:21:33Z sunny-zinc-heron

Before the fix, the property test fails on a blocked ticket with one done dependency: expected one warning, got none.

### 2026-12-02T20:28:28Z lively-russet-stoat

Reviewed: implementation and complete diff checked; make check and make test pass (1490 tests).
1: pass - Hypothesis property covers varied statuses, zero to three dependencies and archived states; blocked is set via Repo.edit with a note. The property passes in make test and fails at the merge base with the branch test applied: pytest reports expected 1 warning, got 0 for blocked with one done dependency.

## Summary

Added blocked dependency warnings using scanned tickets, with property and resolution tests. The property test failed before the fix and passes after it; make check and make test pass.

## History

- 2026-11-13T14:02:38Z zesty-umber-puffin → backlog
- 2026-11-13T14:02:39Z zesty-umber-puffin: changed notes
- 2026-11-30T20:30:56Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:40:54Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:10:10Z plan-loop: changed owner
- 2026-12-01T23:10:10Z plan-loop to-plan → planning
- 2026-12-01T23:11:03Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-01T23:11:03Z plan-loop planning → cold-read
- 2026-12-01T23:11:47Z plan-loop: changed description, acceptance criteria
- 2026-12-01T23:11:47Z plan-loop cold-read → to-approve
- 2026-12-02T20:00:21Z human: changed owner
- 2026-12-02T20:00:21Z human to-approve → todo
- 2026-12-02T20:20:43Z sunny-zinc-heron todo → doing
- 2026-12-02T20:21:04Z sunny-zinc-heron: wrote the plan
- 2026-12-02T20:21:33Z sunny-zinc-heron: changed notes
- 2026-12-02T20:24:46Z sunny-zinc-heron: changed summary; ticked acceptance criteria
- 2026-12-02T20:24:53Z sunny-zinc-heron doing → review
- 2026-12-02T20:28:28Z lively-russet-stoat: changed notes
- 2026-12-02T20:28:28Z lively-russet-stoat review → done
