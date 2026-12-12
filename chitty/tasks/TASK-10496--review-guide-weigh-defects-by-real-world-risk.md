---
title: 'Review guide: weigh defects by real-world risk'
status: planning
labels:
  - untestable
  - owner:plan-loop
priority: medium
created: 2026-12-12
moved_from: TASK-F6896G
---

## Description

`chitty init` deletes ignored `[contexts.*]` settings (TASK-10472) failed review three times and went to the person. Every round met all the acceptance criteria and failed on a new edge case in rare TOML layouts: an empty context table, a comment before the next table, context tables interleaved with other tables in `pyproject.toml`. Only about five repositories use Chitty, so a rare layout is cheaper to fix by hand than another round. The person accepted the ticket as it was.

The review guide (`src/chitty/roles/review.md`) says "Fail only for an unmet criterion or demonstrated defect" and "File a ticket for non-blocking improvements", but nothing says how serious a defect must be to fail.

Outcome: reviewers fail for defects that real users are likely to hit or that cost a lot when hit (data loss, crashes in common use). For a rare edge case outside the criteria, they pass and mention it in the review note, or file a ticket if it matters. Keep the guide the same length: say what this replaces.

Related: TASK-411 (retro on tickets reaching a third failed review).

## Notes

### 2026-12-12T21:48:22Z golden-jade-jay

Suggestion origin: chitty

## History

- 2026-12-12T21:48:22Z golden-jade-jay → backlog
- 2026-12-12T21:48:22Z golden-jade-jay: changed notes
- 2026-12-12T21:50:53Z golden-jade-jay: changed title, labels, priority, description
- 2026-12-12T21:50:53Z golden-jade-jay backlog → to-plan
- 2026-12-12T21:50:57Z golden-jade-jay: renumbered from TASK-F6896G
- 2026-12-12T23:06:52Z plan-loop: changed owner
- 2026-12-12T23:06:52Z plan-loop to-plan → planning
