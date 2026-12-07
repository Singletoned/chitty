---
title: 'Plan loop: split-off tickets from a branch ticket stay on its branch'
status: dropped
created: 2026-12-07
moved_from: TASK-BK9EH4
---

## Description

Planning branch ticket TASK-10185 in its own worktree, the session split off TASK-BWP8K5, TASK-CHNTY8, TASK-KN3AWN and TASK-VX88SN and created them on branch `task-10185`, then made TASK-10185 depend on three of them. They could only reach `main` when TASK-10185 itself landed, so it waited on tickets nobody could work: `main` warned `TASK-10185 depends on TASK-CHNTY8: no task TASK-CHNTY8`, and the page could not show their records. Fixed by hand on 2026-12-06: moved the four files to a plan worktree and landed them (now TASK-10370..10373), renamed their records, and removed the branch copies. The plan loop should land split-off tickets on `main` (a plan worktree, renumbered) when planning a branch ticket, or `plan_prompt.md` must tell the session to add them from a plan worktree and land it.

## Notes

### 2026-12-07T21:40:26Z kind-ochre-toad

Suggestion origin: chitty

## Summary

Obsolete: TASK-10375 plans every ticket from `main`, so no split-off tickets are made on a ticket branch.

## History

- 2026-12-07T21:40:26Z kind-ochre-toad → backlog
- 2026-12-07T21:40:26Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-BK9EH4
- 2026-12-07T22:17:06Z kind-ochre-toad: changed summary
- 2026-12-07T22:17:06Z kind-ochre-toad backlog → dropped
