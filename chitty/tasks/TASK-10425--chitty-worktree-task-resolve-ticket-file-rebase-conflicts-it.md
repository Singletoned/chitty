---
title: '`chitty worktree task`: resolve ticket-file rebase conflicts itself'
status: dropped
created: 2026-12-07
moved_from: TASK-VH22ZC
---

## Description

`chitty run --mode plan` picked branch ticket TASK-10185 (partial work from 2026-12-04). `chitty worktree task TASK-10185` rebased the branch onto `main` and stopped: the only conflict was the ticket file's frontmatter, where `main`'s mdformat reformat (7a26d3ae9) changed title quoting and the branch had edited status. Resolving by taking the branch's ticket file at each step rebased cleanly. On a branch ticket the branch owns the ticket, so the rebase could take the branch's ticket file automatically (or Chitty could merge the ticket frontmatter) instead of stopping.

## Notes

### 2026-12-07T21:40:21Z kind-ochre-toad

Suggestion origin: chitty

## Summary

Obsolete for the plan loop: TASK-10375 no longer plans on ticket branches. Branch rebase conflicts in general belong to TASK-374 and TASK-223.

## History

- 2026-12-07T21:40:20Z kind-ochre-toad → backlog
- 2026-12-07T21:40:21Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-VH22ZC
- 2026-12-07T22:17:09Z kind-ochre-toad: changed summary
- 2026-12-07T22:17:09Z kind-ochre-toad backlog → dropped
