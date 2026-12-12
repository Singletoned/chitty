---
title: Move parent tickets out of `backlog` when they get a proper home
status: backlog
created: 2026-12-12
moved_from: TASK-KDZSMK
---

## Description

Follow-up to the suggestion "Parent tickets need a home other than `backlog`". Whoever builds that home for parent tickets must, in the same change or right after it lands, move every existing parent ticket (label `#parent`) out of `backlog` into it. In this repository, as of 2026-12-12: TASK-10151, TASK-10152, TASK-10153 and TASK-10260. Other repositories using Chitty may have the same, so the upgrade path (`chitty init`) or a one-off step should handle it there too. Otherwise the parents stay in `backlog`, which the person says is where things go to be forgotten.

## Notes

### 2026-12-12T21:48:27Z golden-jade-jay

Suggestion origin: chitty

## History

- 2026-12-12T21:48:26Z golden-jade-jay → backlog
- 2026-12-12T21:48:27Z golden-jade-jay: changed notes
- 2026-12-12T21:50:57Z golden-jade-jay: renumbered from TASK-KDZSMK
