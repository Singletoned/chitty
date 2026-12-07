---
title: Resolve ticket-file conflicts when landing, and never leave a worktree mid-rebase
status: dropped
labels:
  - epic:TASK-10154
  - owner:plan-loop
created: 2026-11-21
---

## Description

On 2026-11-20 the review loop rebased `task-384` onto `main` to land it, hit a conflict in `chitty/tasks/TASK-384--*.md` (the runner had claimed the ticket on `main` while the branch existed, and the branch had its own ticket commits), and exited with `duplicate section 'Notes'`, leaving the worktree in an interactive rebase with 13 commits remaining. Nobody was told; the loop just stopped. A planner aborted the rebase and rebuilt the branch by hand as `main` + one code commit + the branch ticket file (TASK-378 needed the same by hand earlier). Since the ticket branch copy is authoritative while the branch exists (`docs/plan/ticket-state.md` on `plan/ticket-state`), landing could take the branch copy for that ticket file on conflict, or squash the branch to `main` + code + final ticket before rebasing. Either way a failed rebase should be aborted, the ticket marked with the conflicting paths, and the loop should continue.

## Notes

Suggestion origin: chitty

## Summary

I suggest dropping this ticket: the code already does what it asks.
Every rebase the runner and `chitty land` start now aborts on conflict
(`_land_locked`, `_prepare_review` and `land.land` call `git.abort_rebase`).
When landing conflicts, the ticket goes to `error` with the conflicting
paths in its note, and the loop moves on.
A review that hits a conflict gets its own rebase session to resolve it,
and since TASK-497 was written the ticket file on the branch is the copy
Chitty uses, so `main` no longer edits a ticket while its branch exists.
The ticket file has not caused a landing conflict since.

## History

- 2026-11-21T07:58:01Z nimble-umber-gannet → backlog
- 2026-11-21T07:58:02Z nimble-umber-gannet: changed notes
- 2026-11-30T20:29:41Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:26Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:18Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T00:07:44Z plan-loop: changed owner
- 2026-12-02T00:07:44Z plan-loop to-plan → planning
- 2026-12-02T22:42:31Z human: changed summary
- 2026-12-02T22:42:31Z human planning → dropped
