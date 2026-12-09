---
title: Owner migration misses tickets edited on main meanwhile
status: dropped
created: 2026-12-09
provisional: true
---

## Description

TASK-10388 (store owners as `owner:` labels) migrated every ticket file on its branch, but TASK-10386 and TASK-10435 were edited on `main` (21:27 to 21:55 on 2026-12-07) with the old `owner:` key while it was in progress. After it landed, `main` held two legacy files, and every `chitty land` failed with `unknown frontmatter key 'owner'`, the runner's included, until I ran `chitty fix` on them in a plan worktree (landed b0e243ffc). Cost: a failed land and some investigation. Possible fixes: have landing run the same migration (`chitty fix`) on ticket files after rebasing, or have `land` say to run `chitty fix` when it meets a legacy key. Also, `chitty fix` leaves a blank line inside the frontmatter after `- owner:<name>`.

## Notes

### 2026-12-09T21:08:16Z quick-white-gannet

Suggestion origin: chitty

## Summary

One-off migration already repaired; the blank line and the run chitty fix hint are in TASK-10452.

## History

- 2026-12-09T21:08:16Z quick-white-gannet → backlog
- 2026-12-09T21:08:16Z quick-white-gannet: changed notes
- 2026-12-09T21:18:16Z quick-white-gannet: changed summary
- 2026-12-09T21:18:16Z quick-white-gannet backlog → dropped
