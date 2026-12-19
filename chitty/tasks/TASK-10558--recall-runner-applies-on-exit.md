---
title: 'Recall: runner applies on exit'
status: todo
labels:
  - epic:recall
depends_on:
  - TASK-10501
created: 2026-12-18
moved_from: TASK-B573TZ
---

## Description

While `chitty run` works or reviews a ticket, a recall only writes a mark (TASK-10502). The runner should give the ticket back as soon as its agent stops, instead of continuing, retrying or landing it.

Change: after every agent session the runner starts for a ticket (work, continuation, final stop-reason, review or rebase, whatever its exit code), if a mark exists for that ticket the runner stops handling it: no further session, no failure, status or landing handling. If a rebase is unfinished in the ticket worktree, it aborts it (the recall sets the branch's code aside anyway). It releases its hold and applies the mark with TASK-10501's operation. Then:

- mark gone: exit 0, saying the ticket was recalled;
- mark still there (another process took the ticket meanwhile, so the operation skipped it): exit 0, saying the mark is left for the next run's start;
- the operation raised: report it through `error_reporter` and exit non-zero.

How to release the hold (the selection `ExitStack` in `run()`) early is the worker's choice.

Out of scope: the planning loop and marks found at run start (separate tickets).

## Acceptance Criteria

- [ ] `tests/test_recall.py::test_runner_applies_recall_on_exit` (parametrised): a fake agent records a recall of its ticket and exits, for a work session that succeeds, one that exits non-zero, a continuation session, the final stop-reason session, a rebase session that leaves conflicts unresolved, a review session that commits `done` and then records the recall, and a work session that commits `blocked` and then records it. Each run exits 0 saying the ticket was recalled; the ticket is `planning` on `main`, claimed by the recaller, with the note; branch code off `main`; branch, worktree and mark gone; no session starts after the one that recorded the recall.
- [ ] `tests/test_recall.py::test_runner_recall_not_applied`: a fake work agent records a recall and exits successfully; (a) with the ticket's planning session lock held by another process, the run exits 0 saying the mark is left for the next run, the ticket and mark unchanged; (b) with an uncommitted change left in the worktree, the run exits non-zero and calls `error_reporter` naming the path, mark kept. Neither starts another session or lands.

## History

- 2026-12-18T08:48:33Z plan-loop → planning
- 2026-12-18T08:50:41Z plan-loop planning → cold-read
- 2026-12-18T08:51:30Z plan-loop: cold read
- 2026-12-18T08:51:36Z plan-loop cold-read → planning
- 2026-12-18T08:53:29Z plan-loop: changed description, acceptance criteria
- 2026-12-18T08:55:16Z plan-loop planning → cold-read
- 2026-12-18T08:56:00Z plan-loop: cold read
- 2026-12-18T08:56:05Z plan-loop cold-read → planning
- 2026-12-18T08:57:39Z plan-loop: changed description, acceptance criteria
- 2026-12-18T08:59:13Z plan-loop planning → cold-read
- 2026-12-18T08:59:42Z plan-loop: cold read
- 2026-12-18T08:59:44Z plan-loop cold-read → planning
- 2026-12-18T09:01:11Z plan-loop: changed description, acceptance criteria
- 2026-12-18T09:02:05Z plan-loop planning → cold-read
- 2026-12-18T09:02:35Z plan-loop: cold read
- 2026-12-18T09:02:36Z plan-loop cold-read → planning
- 2026-12-18T09:03:56Z plan-loop: changed description, acceptance criteria
- 2026-12-18T09:04:57Z plan-loop planning → cold-read
- 2026-12-18T09:05:40Z plan-loop: cold read
- 2026-12-18T09:05:46Z plan-loop cold-read → planning
- 2026-12-18T09:08:39Z plan-loop planning → to-approve
- 2026-12-18T09:08:51Z plan-loop: renumbered from TASK-B573TZ
- 2026-12-18T15:13:58Z human to-approve → todo
- 2026-12-19T19:06:38Z tidy-yellow-vole: changed owner
