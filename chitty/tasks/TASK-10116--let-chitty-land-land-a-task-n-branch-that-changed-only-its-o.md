---
title: Let `chitty land` land a `task-<n>` branch that changed only its own ticket
status: done
labels:
  - bug
created: 2026-11-28
---

## Description

When a ticket's status changes on its `task-<n>` branch but the branch has no code, nothing lands it: the runner lands only after a passed review. Evidence: in echonomicon a worker returned `TASK-N82DP6` to `to-plan` on `task-n82dp6`, and the planner's `chitty edit TASK-N82DP6 -s planning` in the main checkout was refused ("latest committed version is on branch task-n82dp6"). In chitty, `TASK-551` was archived on its branch and stayed `todo` on `main` for six days. The follow-up ticket "Land a ticket-only `task-<n>` branch after a work session" makes the runner call this.

Change: `land` (`src/chitty/land.py`) also accepts a `task-<n>` branch, not only `plan/` branches. Decided with the person, 2026-11-28, because nobody reviews this change, it adds two guards on such a branch, checked after the rebase, renumbering and squash it already does:

- Every changed path (from the `--no-renames` diff `land` already computes, so a renamed file shows both paths) must be a ticket file whose `ids.parse_filename` ID equals `TaskId.parse(<branch>)`.
- `errors(check(repo, contexts, [<the ticket's current file>]))` (`src/chitty/check.py`) must be empty. Warnings do not block.

Otherwise it raises `ChittyError` naming the other paths or the errors, aborts, and leaves `main` unchanged. `plan/` branches keep today's rules.

## Acceptance Criteria

- [x] In `tests/test_land.py`: in a `task-1` worktree whose branch only moved `TASK-1` to `to-plan` with a note, `chitty land` puts that change on `main` as one commit, after which `chitty edit TASK-1 -s planning` in the main checkout succeeds; the same holds when the branch also retitled `TASK-1` (its file renamed). Fails today.
- [x] Same file: on a `task-1` branch whose change also touches `TASK-2`'s file, a non-ticket file, or leaves `TASK-1`'s file with a `chitty check` error, `chitty land` exits non-zero naming the problem and `main` is unchanged; each case beside a passing `task-1` land in the same test, so the refusal comes from the guard.

## Plan

Add CLI-level landing tests for ticket branches and refusal cases, demonstrate the existing failure, then extend landing to validate all changed paths and check the current ticket after rebasing. Keep planning-branch behavior unchanged, format, and run the full checks.

## Notes

Before the fix, the new landing tests failed because task branches were rejected; all refusal cases also reported the branch error instead of the actual problem. Decided: deleting the only ticket file -> refuse landing, because there is no current ticket to validate.

Reviewed: Full diff inspected; make check passed (1419 tests, 789 subtests).
1: pass - TestTaskLand.test_land_ticket_branch passes for both titles; applying the tests at merge base and running pytest with PYTHONPATH pointing at its src fails both with "landing requires a plan/ branch".
2: pass - TestTaskLand.test_task_land_guards passes all four cases; the same merge-base run fails the passing case and each refusal assertion with "landing requires a plan/ branch" instead of the named problem.

## Summary

Ticket-only task branches can now land after path and ticket validation; planning branches retain their existing rules. Added CLI coverage for retitles, subsequent planning edits, and refusal cases. The new tests failed against the old implementation; make check passes.

## History

- 2026-11-28T13:02:06Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:07Z mellow-pearl-adder: changed notes
- 2026-11-28T20:05:50Z mellow-pearl-adder backlog → planning
- 2026-11-28T20:05:53Z mellow-pearl-adder: replaced notes; changed title, labels, description, acceptance criteria
- 2026-11-28T20:06:02Z mellow-pearl-adder planning → cold-read
- 2026-11-28T20:06:53Z mellow-pearl-adder cold-read → planning
- 2026-11-28T20:06:55Z mellow-pearl-adder: changed description
- 2026-11-28T20:06:55Z mellow-pearl-adder planning → todo
- 2026-11-28T20:22:36Z mellow-pearl-adder: changed notes
- 2026-11-28T20:22:36Z mellow-pearl-adder todo → to-plan
- 2026-11-28T21:18:52Z mellow-pearl-adder to-plan → planning
- 2026-11-28T21:19:08Z mellow-pearl-adder: changed description, acceptance criteria
- 2026-11-28T21:19:08Z mellow-pearl-adder planning → cold-read
- 2026-11-28T21:23:01Z mellow-pearl-adder cold-read → planning
- 2026-11-28T21:23:03Z mellow-pearl-adder: replaced notes; changed title, description, acceptance criteria
- 2026-11-28T21:23:06Z mellow-pearl-adder: changed acceptance criteria
- 2026-11-28T21:23:12Z mellow-pearl-adder planning → todo
- 2026-11-28T21:29:27Z mellow-indigo-vole todo → doing
- 2026-11-28T21:32:29Z mellow-indigo-vole: wrote the plan
- 2026-11-28T21:33:36Z mellow-indigo-vole: changed notes
- 2026-11-28T21:38:06Z mellow-indigo-vole: changed summary; ticked acceptance criteria
- 2026-11-28T21:43:21Z mellow-indigo-vole doing → review
- 2026-11-28T21:51:08Z plucky-lilac-marten: changed notes
- 2026-11-28T21:51:08Z plucky-lilac-marten review → done
