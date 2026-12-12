---
title: Move parent tickets out of `backlog` when they get a proper home
status: dropped
created: 2026-12-12
moved_from: TASK-KDZSMK
---

## Description

Follow-up to the suggestion "Parent tickets need a home other than `backlog`". Whoever builds that home for parent tickets must, in the same change or right after it lands, move every existing parent ticket (label `#parent`) out of `backlog` into it. In this repository, as of 2026-12-12: TASK-10151, TASK-10152, TASK-10153 and TASK-10260. Other repositories using Chitty may have the same, so the upgrade path (`chitty init`) or a one-off step should handle it there too. Otherwise the parents stay in `backlog`, which the person says is where things go to be forgotten.

## Notes

### 2026-12-12T21:48:27Z golden-jade-jay

Suggestion origin: chitty

## Summary

No change needed (decided with the person, 2026-12-12): a ticket that really waits for others says so with `depends_on`, set when the tickets are planned, which `chitty next` already honours. A `#parent` ticket with no work of its own is only a heading for its `epic:` label; it is harmless in `backlog` and needs no special handling.

## History

- 2026-12-12T21:48:26Z golden-jade-jay → backlog
- 2026-12-12T21:48:27Z golden-jade-jay: changed notes
- 2026-12-12T21:50:57Z golden-jade-jay: renumbered from TASK-KDZSMK
- 2026-12-12T22:27:18Z golden-jade-jay: changed summary
- 2026-12-12T22:27:18Z golden-jade-jay backlog → dropped
