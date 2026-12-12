---
title: 'Recall: `chitty run` takes the ticket back'
status: to-approve
labels:
  - epic:recall
depends_on:
  - TASK-10502
created: 2026-12-12
moved_from: TASK-P5ZXRR
---

## Description

`chitty edit --recall` (TASK-10502) marks a running ticket recalled and stops it moving on, but nothing yet takes it back. This makes `chitty run` do it automatically, so no agent or person has to.

Change: `chitty run` (`src/chitty/run.py`) looks in the `recalls/` folder at the start of each run and before and after every work or review session, successful or failed (before any failure handling), including between continuation sessions inside the session loop. Triage and rebase sessions are not included. For a recalled ticket with a branch, whatever the branch copy's status (an agent may have set it `blocked` or `to-plan` meanwhile), whose run lock it holds or can take (it leaves alone a ticket another run holds), it starts no further session and returns the ticket to `to-plan` through the existing return-to-planning path (`_return_to_planning`, as when a worker returns a ticket): the recall's note joins the ticket's notes, any code commits are listed in a note, the ticket file lands on `main`, and the branch and worktree are removed, so branch code never reaches `main`. This is not a failure: it never escalates to a human as repeated returns do. The runner deletes the mark only once the branch and worktree are gone; if removing them failed after the ticket reached `main`, a later run removes them (the code commits are already listed in the note) and then deletes the mark. Applying holds the same lock as recording a recall (TASK-10502), so a recall made meanwhile waits and is then refused, never silently lost.

If the worktree has uncommitted changes, applying the recall changes no ticket, branch or worktree, reports them as a run failure and keeps the mark, so a later run retries. Applying is safe to repeat: after an interruption between its committed steps, a later run reaches the same final state with exactly one recall note. A mark whose ticket has no branch is already applied, and is deleted. The planner drops the ticket from `to-plan` if needed, as usual. Landing needs no recall check: a recalled ticket cannot reach `done`.

## Acceptance Criteria

- [ ] `tests/test_recall.py::test_runner_applies_recall`: with a fake agent, for a recall made before a work session, after a successful and after a failed work session, between continuation sessions, and after a review session, `chitty run` leaves the ticket `to-plan` on `main` with the recall note, keeps branch code off `main`, removes the branch, worktree and mark, and starts no further session; the same holds when the agent set the ticket `blocked` first, and after earlier returns it does not escalate. Example-based: one case per runner path.
- [ ] `tests/test_recall.py::test_runner_recall_retries`: interrupted after each committed step of applying a recall (note committed on the branch, ticket file committed on `main`, worktree removed, branch removed), a fresh run reaches the same final state as an uninterrupted one, with exactly one recall note; with uncommitted changes in the worktree, applying reports them and changes no ticket, branch or worktree, and after they are committed a fresh run applies the recall.
- [ ] `tests/test_recall.py::test_runner_recall_locks`: a recalled ticket another run holds is left alone; a recall made while one is being applied waits and is then refused, and the first note is applied.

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
