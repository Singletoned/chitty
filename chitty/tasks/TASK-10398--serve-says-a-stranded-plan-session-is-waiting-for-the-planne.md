---
title: Serve says a stranded plan session is waiting for the planner
status: planning
labels:
  - owner:plan-loop
created: 2026-12-07
moved_from: TASK-F7HFNE
---

## Description

TASK-10365 had feedback from the person, but its planning record's `cwd` was `.worktrees/task-331`, a task worktree that was removed when TASK-331 landed. `resume_answered` in `src/chitty/planning.py` skips such records with a warning (TASK-10385), so the planner never picks it up. Meanwhile `chitty serve` showed "Waiting for the planner" with "Resume: `chitty join TASK-10365`". `join_session` calls the same `restore_cwd`, so that command fails too. The person saw a ticket that looked queued, a planner saying there was nothing to do, and no working way to resume.

Suggested change: when `restore_cwd` would refuse a record, serve should say the session can't be resumed automatically and show how to recover it: `git worktree add -b plan/<name> <saved cwd> main`. After that the loop resumes the session, because `restore_cwd` returns early when the directory exists. That recovery fixed it this time.

## Notes

### 2026-12-07T21:40:23Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:22Z kind-ochre-toad → backlog
- 2026-12-07T21:40:23Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-F7HFNE
- 2026-12-07T22:21:02Z kind-ochre-toad backlog → to-plan
- 2026-12-07T22:57:27Z plan-loop: changed owner
- 2026-12-07T22:57:27Z plan-loop to-plan → planning
