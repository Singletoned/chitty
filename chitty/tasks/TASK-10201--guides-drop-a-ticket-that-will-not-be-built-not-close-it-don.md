---
title: "Guides: drop a ticket that will not be built, not close it `done`"
status: todo
labels:
  - untestable
  - epic:TASK-70
depends_on:
  - TASK-599
created: 2026-12-02
moved_from: TASK-CBN8MB
---

## Description

No guide mentions the `dropped` status (`TASK-599`), so an agent that finds a ticket superseded, duplicated or not worth building has no honest way to close it: `done` needs `-s review`, which means pretending it was reviewed.

Add one line to the planning guide, `src/chitty/roles/plan.md`, near the bullet about rewriting descriptions: close a ticket that will not be built (superseded, duplicate, or not worth it) with `chitty edit <ID> -s dropped --summary "<why>"`, naming any ticket that replaces it; never close it as `done`. Dependents of a dropped ticket stay blocked, so re-plan them or remove the dependency.

Add the same rule, shortened, to `src/chitty/roles/triage.md` next to "Note a covering ticket instead of creating one", only if it fits in one line.

Room: this adds one or two lines. Nothing is cut, because without it agents misuse `done`, which hides abandoned work from review and from release counts. Keep the wording general: the guides reach every repository that uses Chitty.

Out of scope: `src/chitty/roles/work.md` and `review.md` (workers and reviewers return tickets to `to-plan` or `doing`; deciding not to build is the planner's call), and the `chitty init` managed block.

## History

- 2026-12-02T14:47:20Z plan-loop → planning
- 2026-12-02T14:49:08Z plan-loop planning → to-approve
- 2026-12-02T14:49:10Z plan-loop: renumbered from TASK-CBN8MB
- 2026-12-03T09:48:52Z human: changed owner
- 2026-12-03T09:48:52Z human to-approve → todo
