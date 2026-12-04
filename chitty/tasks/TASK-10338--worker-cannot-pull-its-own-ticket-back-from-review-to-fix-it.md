---
title: Worker cannot pull its own ticket back from review to fix it
status: planning
created: 2026-12-04
---

## Description

In shelfpath, TASK-1 (docs) was in review with no reviewer started. The user then changed two product decisions, so the worker needed to update the docs before review. 'chitty edit TASK-1 -s doing --note ...' by the worker failed: 'jolly-indigo-puffin cannot review this task: wrote the plan, wrote the plan, moved the task to review; leave the review to another agent'. The worker was not reviewing; review -> doing by the worker is a withdrawal, not a review verdict. Workaround: commit to the ticket branch while it stays in review and add a note, which leaves the review-status history misleading. Suggested fix: allow the actor who moved a ticket to review to move it back to doing (with --note) while no reviewer has claimed it, and word the refusal as being about review verdicts only. (The refusal also repeats 'wrote the plan' twice.)

## Notes

### 2026-12-04T20:05:31Z sunny-fawn-kestrel

Suggestion origin: shelfpath

## History

- 2026-12-04T20:05:31Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:31Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:16Z sunny-fawn-kestrel backlog → planning
