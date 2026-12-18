---
title: 'Recall: apply pending recalls automatically'
status: planning
labels:
  - epic:recall
  - owner:plan-loop
depends_on:
  - TASK-10502
created: 2026-12-12
moved_from: TASK-P5ZXRR
---

## Description

`chitty edit --recall` (TASK-10502) writes a recall mark when it cannot take a ticket back at once (a run or planning session holds it, or its newest copy is on a branch). This applies marks automatically, so neither agents nor the person have to.

Change: Chitty applies every pending mark whose ticket no run or planning session holds (taking the lock while it works). `chitty run` does this at the start of every run in every mode, before pending landings and ticket selection, and the runner and planning loop (`src/chitty/planning.py`) do it for their own ticket as soon as each agent session exits, before handling the result, after releasing that ticket's hold. Applying a mark, from whatever status:

- **Ticket branch exists:** take the ticket back through the existing return-to-planning path (`_return_to_planning`): code commits are listed in a note, the ticket file lands on `main`, and the branch and worktree are removed, so branch code never reaches `main`. Uncommitted changes there stop it: report them as a run failure, change nothing, keep the mark.
- **Plan worktree exists** (a planning session's): keep it, and note its path on the ticket so the person can look at, land or discard the plan; remove the ticket's planning record.
- Then, on `main`: the ticket becomes `planning`, claimed by the actor in the mark's note, with the note. It never escalates to a human as repeated returns do. The mark is deleted last. (TASK-10502 never replaces a pending mark, so no newer recall can be lost.)
- **Ticket already `done` on `main`:** it was not recalled. Report a run failure (through `error_reporter`) naming the ticket, who recalled it and why, and saying to revert the landed commit or add a ticket that replaces it; then delete the mark.

Applying is safe to repeat: after an interruption at any committed step, for a branch with code or a ticket-only branch, a later run reaches the same final state with exactly one recall note.

## Acceptance Criteria

- [ ] `tests/test_recall.py::test_apply_recalls_runner`: with a fake agent, a recall recorded during a work session, a failed work session, a continuation, or a review session ends with the ticket `planning` on `main`, claimed by the recaller, with the note; branch code off `main`; branch, worktree and mark removed; no further session started. A ticket the agent set `blocked` first is taken back the same way.
- [ ] `tests/test_recall.py::test_apply_recalls_planning`: with a fake planning agent, a recall recorded during a new, an interrupted-and-resumed, or an answered-and-resumed session (succeeding or exiting non-zero) ends with the ticket `planning` on `main`, claimed by the recaller, with the note and the plan worktree's path; its record and the mark removed; a split-off ticket's record kept.
- [ ] `tests/test_recall.py::test_apply_recalls_at_start`: with no session running, `chitty run` first applies pending marks for tickets in `doing`, `review`, `blocked` and `planning` (with a plan worktree), skips a ticket another run holds, and applies a mark before landing a `done`-on-branch ticket or selecting work.
- [ ] `tests/test_recall.py::test_apply_recalls_recovery`: interrupted after each committed step, for a branch with code and a ticket-only branch, a fresh `chitty run` completes the recall with one note; uncommitted changes in the ticket worktree are reported and kept, with the mark; a mark for a ticket `done` on `main` is reported as a failure naming revert or replace, then deleted.

## Plan

Trace run and planning session lifecycle and existing return-to-planning recovery, then implement locked, idempotent pending recall application at startup and session exit. Add integration tests for session outcomes, startup, recovery and failures; verify failing baseline, format and run checks.

## Notes

### 2026-12-18T02:16:35Z plucky-jade-badger

Investigation: no implementation changes yet. `_return_to_planning` in `src/chitty/run.py` commits a code-branch note before copying the ticket to main, and on retry rejects the already-copied ticket as changed on main; recall recovery needs to make both steps idempotent. Runner sessions are held inside the selection lock and continuations run inside `_agent_sessions`; planning sessions handle results inside `hold_session_lock` in all three paths. Recall must be applied after releasing those holds and before failure or continuation handling. Plan-only runs bypass `run.run`, so startup application also needs the plan entry point.

### 2026-12-18T02:18:38Z plucky-jade-badger

This ticket needs a split into independently testable changes rather than one session: (1) a crash-safe recall transaction covering both code and ticket-only branches, durable progress, duplicate notes and the landed-done case; (2) startup application with both run and planning locks and error reporting; (3) runner session-exit integration including failures and continuations; (4) planning session-exit integration for new and both resume paths, preserving plan worktrees and split records. The transaction must land before the three callers. Please split and specify how their integration is verified, keeping the end-to-end acceptance tests with the relevant caller tickets.

Partial work committed as cd1302172: returning a code branch to planning now resumes after the ticket has been copied to main without duplicating its code-commit note. The focused test failed before the fix with `ticket changed on main` and passes after it; `make check` passes. This does not implement pending recall application, and ticket-only branches and interruption after worktree removal still need recovery coverage.

### 2026-12-18T02:18:54Z plucky-jade-badger

Branch removed on return to planning. Earlier work, oldest first (git cherry-pick if useful):
cd13021723f492e6d40f9cf8948a3841cf4711fc

## History

- 2026-12-12T21:43:46Z plan-loop → planning
- 2026-12-12T21:46:25Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:47:24Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:52:07Z plan-loop planning → cold-read
- 2026-12-12T21:52:38Z plan-loop: cold read
- 2026-12-12T21:52:39Z plan-loop cold-read → planning
- 2026-12-12T21:52:53Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:52:55Z plan-loop planning → cold-read
- 2026-12-12T21:53:20Z plan-loop: cold read
- 2026-12-12T21:53:22Z plan-loop cold-read → planning
- 2026-12-12T21:53:34Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:53:36Z plan-loop planning → cold-read
- 2026-12-12T21:54:01Z plan-loop: cold read
- 2026-12-12T21:54:02Z plan-loop cold-read → planning
- 2026-12-12T21:54:10Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:54:11Z plan-loop planning → cold-read
- 2026-12-12T21:55:06Z plan-loop: cold read
- 2026-12-12T21:55:07Z plan-loop cold-read → planning
- 2026-12-12T22:16:29Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:16:31Z plan-loop planning → cold-read
- 2026-12-12T22:16:57Z plan-loop: cold read
- 2026-12-12T22:16:59Z plan-loop cold-read → planning
- 2026-12-12T22:17:07Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:17:08Z plan-loop planning → cold-read
- 2026-12-12T22:17:42Z plan-loop: cold read
- 2026-12-12T22:17:43Z plan-loop cold-read → planning
- 2026-12-12T22:17:50Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:17:51Z plan-loop planning → cold-read
- 2026-12-12T22:18:24Z plan-loop: cold read
- 2026-12-12T22:18:25Z plan-loop cold-read → planning
- 2026-12-12T22:18:40Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:18:48Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:18:51Z plan-loop planning → cold-read
- 2026-12-12T22:19:17Z plan-loop: cold read
- 2026-12-12T22:19:19Z plan-loop cold-read → planning
- 2026-12-12T22:19:26Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:19:27Z plan-loop planning → cold-read
- 2026-12-12T22:20:03Z plan-loop: cold read
- 2026-12-12T22:20:04Z plan-loop cold-read → planning
- 2026-12-12T22:20:12Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:20:13Z plan-loop planning → cold-read
- 2026-12-12T22:20:41Z plan-loop: cold read
- 2026-12-12T22:20:42Z plan-loop cold-read → planning
- 2026-12-12T22:20:56Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:20:59Z plan-loop planning → cold-read
- 2026-12-12T22:21:32Z plan-loop: cold read
- 2026-12-12T22:21:33Z plan-loop cold-read → planning
- 2026-12-12T22:21:39Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:21:41Z plan-loop planning → cold-read
- 2026-12-12T22:22:16Z plan-loop: cold read
- 2026-12-12T22:22:17Z plan-loop cold-read → planning
- 2026-12-12T22:23:03Z plan-loop: changed title, description, acceptance criteria
- 2026-12-12T22:23:10Z plan-loop planning → cold-read
- 2026-12-12T22:23:39Z plan-loop: cold read
- 2026-12-12T22:23:40Z plan-loop cold-read → planning
- 2026-12-12T22:23:59Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:24:00Z plan-loop planning → cold-read
- 2026-12-12T22:24:31Z plan-loop: cold read
- 2026-12-12T22:24:33Z plan-loop cold-read → planning
- 2026-12-12T22:25:14Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:25:15Z plan-loop planning → cold-read
- 2026-12-12T22:25:45Z plan-loop: cold read
- 2026-12-12T22:25:47Z plan-loop cold-read → planning
- 2026-12-12T22:26:11Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:26:13Z plan-loop planning → cold-read
- 2026-12-12T22:26:39Z plan-loop: cold read
- 2026-12-12T22:26:41Z plan-loop cold-read → planning
- 2026-12-12T22:27:06Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:27:07Z plan-loop planning → cold-read
- 2026-12-12T22:27:35Z plan-loop: cold read
- 2026-12-12T22:27:36Z plan-loop cold-read → planning
- 2026-12-12T22:28:09Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:28:10Z plan-loop planning → cold-read
- 2026-12-12T22:28:43Z plan-loop: cold read
- 2026-12-12T22:28:44Z plan-loop cold-read → planning
- 2026-12-12T22:29:03Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:29:05Z plan-loop planning → cold-read
- 2026-12-12T22:29:32Z plan-loop: cold read
- 2026-12-12T22:29:34Z plan-loop cold-read → planning
- 2026-12-12T22:29:56Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:29:58Z plan-loop planning → cold-read
- 2026-12-12T22:30:26Z plan-loop: cold read
- 2026-12-12T22:30:27Z plan-loop cold-read → planning
- 2026-12-12T22:37:07Z plan-loop: replaced notes
- 2026-12-12T22:37:07Z plan-loop planning → to-approve
- 2026-12-12T22:37:17Z plan-loop: renumbered from TASK-P5ZXRR
- 2026-12-12T23:39:56Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:40:54Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:40:54Z plan-loop to-approve → planning
- 2026-12-12T23:41:16Z plan-loop planning → cold-read
- 2026-12-12T23:41:48Z plan-loop: cold read
- 2026-12-12T23:41:49Z plan-loop cold-read → planning
- 2026-12-12T23:42:32Z plan-loop: changed title, description, acceptance criteria
- 2026-12-12T23:42:35Z plan-loop planning → cold-read
- 2026-12-12T23:43:04Z plan-loop: cold read
- 2026-12-12T23:43:05Z plan-loop cold-read → planning
- 2026-12-12T23:43:25Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:43:27Z plan-loop planning → cold-read
- 2026-12-12T23:44:02Z plan-loop: cold read
- 2026-12-12T23:44:03Z plan-loop cold-read → planning
- 2026-12-12T23:45:50Z plan-loop: replaced notes
- 2026-12-12T23:45:50Z plan-loop planning → to-approve
- 2026-12-17T17:35:00Z human to-approve → todo
- 2026-12-18T02:11:04Z plucky-jade-badger todo → doing
- 2026-12-18T02:15:04Z plucky-jade-badger: ran work with agent_command
- 2026-12-18T02:15:29Z plucky-jade-badger: wrote the plan
- 2026-12-18T02:16:35Z plucky-jade-badger: changed notes
- 2026-12-18T02:18:38Z plucky-jade-badger: changed owner, notes
- 2026-12-18T02:18:38Z plucky-jade-badger doing → to-plan
- 2026-12-18T02:18:54Z plucky-jade-badger: changed notes
- 2026-12-18T08:46:50Z plan-loop: changed owner
- 2026-12-18T08:46:50Z plan-loop to-plan → planning
