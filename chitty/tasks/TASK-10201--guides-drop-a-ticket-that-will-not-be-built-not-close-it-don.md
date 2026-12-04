---
title: 'Guides: drop a ticket that will not be built, not close it `done`'
status: done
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

## Plan

Add the dropped-ticket rule to src/chitty/roles/plan.md near the rewriting-descriptions bullet and a one-line shortened version to src/chitty/roles/triage.md next to the covering-ticket note. Commit and hand off for review.

## Notes

### 2026-12-04T09:58:05Z jolly-ginger-quail

Reviewed: one bullet each in `plan.md` and `triage.md`.
1: pass - `plan.md` bullet after the rewrite-descriptions bullet: `chitty edit <ID> -s dropped --summary "<why>"`, names the replacement, never `done`, re-plan dependents. `chitty edit --help` has `-s dropped` and `--summary`; `store.py:3148` treats only `done`/archived as complete, so dependents of a dropped ticket do stay blocked.
2: pass - `triage.md` adds one line next to the covering-ticket note.
3: pass - wording general; `work.md`, `review.md` and the managed block untouched.

## Summary

Added the dropped-ticket rule to src/chitty/roles/plan.md near the rewriting-descriptions bullet and a one-line version to src/chitty/roles/triage.md next to the covering-ticket note.

## History

- 2026-12-02T14:47:20Z plan-loop → planning
- 2026-12-02T14:49:08Z plan-loop planning → to-approve
- 2026-12-02T14:49:10Z plan-loop: renumbered from TASK-CBN8MB
- 2026-12-03T09:48:52Z human: changed owner
- 2026-12-03T09:48:52Z human to-approve → todo
- 2026-12-03T23:04:51Z youthful-jade-puffin: wrote the plan
- 2026-12-03T23:04:51Z youthful-jade-puffin todo → doing
- 2026-12-03T23:09:15Z youthful-jade-puffin: changed summary
- 2026-12-03T23:09:15Z youthful-jade-puffin doing → review
- 2026-12-04T09:58:05Z jolly-ginger-quail: changed notes
- 2026-12-04T09:58:05Z jolly-ginger-quail review → done
