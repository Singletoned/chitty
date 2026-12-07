---
title: Do not start a run on a ticket whose latest version is on another branch
status: dropped
labels:
  - epic:TASK-376
  - owner:plan-loop
depends_on:
  - TASK-386
created: 2026-11-19
---

## Description

On 2026-11-13 a hand-run session promoted `BACKLOG-93769170` to TASK-319, set it to `doing` and implemented it (`14670e2`), all on a branch it named `backlog-93769170` in `../chitty-review-completeness`, never on `main`. Two minutes later `chitty run` saw TASK-319 in `doing` (Chitty reads tickets across branches), made a fresh `task-319` from `main`, started an agent, and recorded `error`: "TASK-319 was unchanged". The planner merged the work in by hand on 2026-11-14. Chitty already detects this case for `chitty edit` ("latest committed version is on branch task-321; run Chitty in worktree ..."). Suggest: `chitty next`/`chitty run` skip, or refuse with that same message, any ticket whose latest version is on a branch other than `task-<id>`, instead of creating a new branch. Optionally the work guide could tell hand-run sessions to name their branch `task-<id>`.

## Notes

Suggestion origin: chitty

Planner, 2026-11-19: held, not planned. The ticket-state migration (`TASK-378`, `TASK-385`, `TASK-386`) reads each ticket only from `task-<n>` or `main`; `TASK-386` deletes `git.historical_files`, the cross-branch scan that let `chitty run` see `TASK-319` as `doing` from branch `backlog-93769170`. After that the runner cannot see a ticket on an unconventionally named branch, so this bug should disappear. Re-check once `TASK-386` is done, then archive or plan.

## Summary

The bug this ticket describes can no longer happen, so I recommend archiving it.
`chitty run` picked up TASK-319 because Chitty used to scan every branch's history and saw it as `doing` on a branch called `backlog-93769170`.
TASK-386 (done) deleted that scan. Chitty now reads a ticket only from `main` and its own `task-<id>` branch (`Repo._ref_files` in `src/chitty/store.py`).
The existing test `tests/test_ticket_reads.py::TestTicketReads::test_unrelated_branch_only` already shows that a ticket which exists only on a `feature` branch is not found.

## History

- 2026-11-19T20:55:19Z sunny-white-dormouse → backlog
- 2026-11-19T20:55:20Z sunny-white-dormouse: changed notes
- 2026-11-19T21:21:17Z sunny-white-dormouse: changed notes
- 2026-11-19T21:21:20Z sunny-white-dormouse: changed dependencies
- 2026-11-30T20:30:38Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:06Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:43:07Z plan-loop: changed owner
- 2026-12-01T23:43:07Z plan-loop to-plan → planning
- 2026-12-02T13:56:54Z human: changed summary
- 2026-12-02T13:56:54Z human planning → dropped
