---
title: Say before work starts that plan worktrees take ticket files only
status: dropped
created: 2026-12-07
moved_from: TASK-FD9MPF
---

## Description

In tiro on 7 Dec 2026, an agent made a `chitty worktree plan` worktree for a doc change (rename `docs/weekly-update.md`, edit `AGENTS.md` and `README.md`, plus two `chitty edit` ticket updates). `chitty land` then failed with `Error: not a ticket file: AGENTS.md`, and the agent had to make a hotfix worktree, cherry-pick three commits and delete the plan worktree. The project guidance says "Outside ticket work, create a worktree with `chitty worktree plan <name>` or `chitty worktree hotfix <name>`" without saying that plan is for ticket files only. Possible fixes: say so in that managed paragraph and in `chitty worktree plan --help`, and have the error name the fix (use `chitty worktree hotfix`).

## Notes

### 2026-12-07T21:40:19Z kind-ochre-toad

Suggestion origin: tiro

## Summary

Duplicate of TASK-10391.

## History

- 2026-12-07T21:40:18Z kind-ochre-toad → backlog
- 2026-12-07T21:40:19Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-FD9MPF
- 2026-12-07T22:17:50Z kind-ochre-toad: changed summary
- 2026-12-07T22:17:50Z kind-ochre-toad backlog → dropped
