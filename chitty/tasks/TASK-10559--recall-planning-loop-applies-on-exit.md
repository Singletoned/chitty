---
title: 'Recall: planning loop applies on exit'
status: done
labels:
  - epic:recall
depends_on:
  - TASK-10501
created: 2026-12-18
moved_from: TASK-SJZT23
---

## Description

While the planning loop (`src/chitty/planning.py`) plans a ticket, a recall only writes a mark (TASK-10502). The loop should hand the ticket to the recaller as soon as its agent stops, keeping the plan worktree for them.

Change: in each path where the loop runs a planning agent (a new session, `resume_interrupted` and `resume_answered`), after the agent exits, succeeding or not, if a mark exists for that ticket the loop stops handling it before reading the record: it skips record checks, `finish_deferred`, failure cleanup and `release_claim`, so it neither removes the plan worktree nor changes the ticket. It leaves `hold_session_lock` and applies the mark with TASK-10501's operation. Then:

- mark gone: end without error, saying the ticket was recalled, even if the agent exited non-zero;
- mark still there (another process took the ticket meanwhile, so the operation skipped it): end without error, saying the mark is left for the next run's start;
- the operation raised: let the error propagate.

Out of scope: `chitty join` sessions (the next run's start applies their marks); the runner (separate ticket).

## Acceptance Criteria

- [ ] `tests/test_recall.py::test_planning_applies_recall_on_exit` (parametrised): a fake planning agent records a recall of its ticket and writes no record, for a new, an interrupted-and-resumed and an answered-and-resumed session, each once succeeding and once exiting non-zero. The loop ends without error saying the ticket was recalled; the ticket is `planning` on `main`, claimed by the recaller, with the note and plan worktree path; worktree kept; the ticket's record, session file and mark gone; a split-off ticket's record written in the same session kept.
- [ ] `tests/test_recall.py::test_planning_recall_not_applied`: a fake planning agent records a recall in a new session; (a) with the ticket's run lock held by another process, the loop ends without error saying the mark is left for the next run, ticket, mark and worktree unchanged; (b) with the ticket also on a task branch whose worktree has an uncommitted change, the loop raises an error naming the path, mark and plan worktree kept.

## Plan

After each planning agent exits, detect a pending recall before interpreting its result or record. Unwind the session lock, apply the existing recall operation for that ticket, and report whether it was applied or deferred. Cover all three session paths and both lock and dirty-worktree obstacles with real Git fixtures.

## Notes

### 2026-12-19T23:26:04Z tidy-fawn-badger

Regression confirmed: test_planning_applies_recall_on_exit[0-new] fails on the unfixed loop with an invalid missing record after the agent records a recall.

### 2026-12-19T23:42:22Z lively-yellow-otter

Reviewed: Planning recall handoff passes the focused tests and checks.
1: pass - PYTHONPATH="$PWD/src" .venv/bin/python -m pytest tests/test_recall.py -k 'test_planning_applies_recall_on_exit or test_planning_recall_not_applied' -q: 8 passed. On the base implementation all six handoff cases failed with missing/unchanged records or agent exit errors.
2: pass - The same focused run passed both locked and dirty cases; disabling recall detection in a detached worktree made both fail with invalid missing records. make check passed.

## Summary

Planning now applies pending recalls after new or resumed agents exit, after releasing the session lock and before record or failure handling. Covers successful and failed agents, retained split-off records, lock contention and dirty task worktrees. make check and make test pass.

## History

- 2026-12-18T08:48:35Z plan-loop → planning
- 2026-12-18T08:51:44Z plan-loop planning → cold-read
- 2026-12-18T08:52:22Z plan-loop: cold read
- 2026-12-18T08:52:28Z plan-loop cold-read → planning
- 2026-12-18T08:53:31Z plan-loop: changed description, acceptance criteria
- 2026-12-18T08:56:14Z plan-loop planning → cold-read
- 2026-12-18T08:56:45Z plan-loop: cold read
- 2026-12-18T08:56:52Z plan-loop cold-read → planning
- 2026-12-18T08:57:41Z plan-loop: changed description, acceptance criteria
- 2026-12-18T08:59:47Z plan-loop planning → cold-read
- 2026-12-18T09:00:26Z plan-loop: cold read
- 2026-12-18T09:00:30Z plan-loop cold-read → planning
- 2026-12-18T09:01:14Z plan-loop: changed description, acceptance criteria
- 2026-12-18T09:02:38Z plan-loop planning → cold-read
- 2026-12-18T09:03:12Z plan-loop: cold read
- 2026-12-18T09:03:14Z plan-loop cold-read → planning
- 2026-12-18T09:08:41Z plan-loop planning → to-approve
- 2026-12-18T09:08:51Z plan-loop: renumbered from TASK-SJZT23
- 2026-12-18T15:14:22Z human to-approve → todo
- 2026-12-19T19:06:38Z tidy-yellow-vole: changed owner
- 2026-12-19T23:20:00Z tidy-fawn-badger todo → doing
- 2026-12-19T23:24:55Z tidy-fawn-badger: ran work with agent_command
- 2026-12-19T23:25:16Z tidy-fawn-badger: wrote the plan
- 2026-12-19T23:26:04Z tidy-fawn-badger: changed notes
- 2026-12-19T23:31:26Z tidy-fawn-badger: changed summary
- 2026-12-19T23:34:21Z tidy-fawn-badger: changed owner
- 2026-12-19T23:34:21Z tidy-fawn-badger doing → review
- 2026-12-19T23:40:57Z lively-yellow-otter: ran review with agent_command
- 2026-12-19T23:42:22Z lively-yellow-otter: changed notes
- 2026-12-19T23:42:22Z lively-yellow-otter review → done
