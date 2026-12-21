---
title: 'One lock per ticket: merge the planning session lock into the run lock'
status: planning
created: 2026-12-21
---

## Description

A ticket has two locks, and neither excludes the other:

- `run_lock` in `src/chitty/locks.py`, on `<git common dir>/chitty/run/<ID>.lock`, held by work, review and error runs.
- `hold_session_lock` in `src/chitty/planning.py`, on `<git common dir>/chitty/plan/<ID>.lock`, held by the plan loop and `chitty join`.

Both answer one question: is a process busy with this ticket? One lock per ticket should answer it.

### Why

- Only ticket status keeps a planner and a worker apart. If the status changes while a planning session is open, no lock stops a run from starting on the ticket.
- Callers must remember both locks. `edit` and recall in `src/chitty/store.py` check each one, and `apply_recalls` in `src/chitty/run.py` takes both. A caller that forgets one has a quiet bug.
- The run lock records the PID, actor, mode and start time, so a refusal can name the process. The session lock records nothing.
- Fixes are needed twice. `TASK-10603` makes the agent keep the run lock if its runner is killed, and `TASK-10605` asks for the same for planning.

This comes from reading the code on 2026-12-21; no clash between a planner and a worker has been seen. The split looks accidental: the session lock began in `scripts/plan_loop.py` (commit `b5abd48aa`), outside the package, and moved in later. `docs/plan/` gives no reason for it.

### Suggestions for the planner

These are ideas, not decisions:

- Keep `run_lock`, give it a `plan` mode, and remove `hold_session_lock`. Planning records and `.session` files can stay in `chitty/plan/`.
- `run_lock` raises `TicketLocked`, while `hold_session_lock` yields `False`. Each planning caller needs its present result when the ticket is locked: skip it, or stop with an error.
- `chitty join` would then stop runs on that ticket while the session is open. That seems right, but it is a change in behaviour.
- When a ticket has no planning record, `chitty join` opens its work session and takes no lock at all. Decide whether that belongs here or in its own ticket.
- Old and new processes would lock different files during an upgrade. Stopping the loops first is probably enough.
- Check the order against `TASK-10601` and `TASK-10603`, which change these locks and are waiting for approval. Doing this after both looks simplest. It may then cover the lock half of `TASK-10605`, but not stopping the agent on a signal.

Out of scope: the landing, triage, main-checkout and worktree locks, which protect shared resources and not a ticket.

## History

- 2026-12-21T21:54:42Z able-hazel-newt → to-plan
- 2026-12-21T23:00:41Z plan-loop to-plan → planning
