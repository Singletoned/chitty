---
title: 'Worker refusal: leave a note and stop, not `blocked`'
status: todo
labels:
  - epic:agent-refusals
  - untestable
  - owner:agy
priority: medium
created: 2026-12-21
moved_from: TASK-PGGPXX
---

## Description

A worker sometimes declines a ticket itself, for example because its model's policy stops it, and sets the ticket to `blocked`. `blocked` means an external obstacle, so the ticket looks as if it is waiting for something when another agent could do it.

This happened to echonomicon `TASK-280`. The worker's first session said it could not do the work and left the ticket in `doing`. The runner's continuation prompt then offered only `review`, `to-plan` or `blocked`, so the second session chose `blocked`. A different agent later finished the ticket.

Change the wording so that these are true:

- `src/chitty/roles/work.md`, beside "External obstacles": declining the work is not an external obstacle. A worker that will not do the work adds a `--note` saying that it declined and why, leaves the status unchanged, and stops.
- `continuation_prompt` in `src/chitty/run.py`, work prompt: gives the same way out, adding the note only if the ticket does not already have one saying so.
- `continuation_prompt`, review prompt: a reviewer that will not review the change leaves the ticket in `review`, says why in its reply, and stops. `src/chitty/roles/review.md` already says this, but the prompt offers `blocked` instead.

No other code changes. The runner already moves a work ticket to `error` when the agent only adds a note (`test_notes_are_not_progress` in `tests/test_run_continue.py`). The agent's note stays on the ticket, and `error_reporter` is told if it is set. The note matters: `chitty run` requires `autocommit = true`, so adding it makes a commit. When a worker commits nothing at all, the runner treats the agent as broken and stops the loop.

The guide grows by one sentence. No command can do this instead, because only the agent knows whether it declined or met a real obstacle.

Out of scope: retrying with another agent (TASK-10585 for reviewers; a separate ticket for workers); detecting refusal wording in agent output.

## History

- 2026-12-21T20:41:48Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:48Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:46Z quick-zinc-ibis: changed title, labels, priority
- 2026-12-21T20:47:46Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-PGGPXX
- 2026-12-21T22:30:25Z plan-loop to-plan → planning
- 2026-12-21T22:32:18Z plan-loop: replaced notes; changed title, labels, description
- 2026-12-21T22:32:27Z plan-loop planning → cold-read
- 2026-12-21T22:33:03Z plan-loop: cold read
- 2026-12-21T22:33:04Z plan-loop cold-read → planning
- 2026-12-21T22:33:54Z plan-loop: changed description
- 2026-12-21T22:33:59Z plan-loop planning → cold-read
- 2026-12-21T22:34:36Z plan-loop: cold read
- 2026-12-21T22:34:37Z plan-loop cold-read → planning
- 2026-12-21T22:36:34Z plan-loop planning → to-approve
- 2026-12-21T23:24:22Z human: changed owner
- 2026-12-21T23:24:22Z human to-approve → todo
