---
title: Review parent tickets as complete change collections
status: dropped
labels:
  - workflow
  - parent
  - epic:TASK-10148
priority: high
created: 2026-11-13
---

## Description

Parent tickets group related child work and may have no code commits of their own. Reviewers need to evaluate the completed collection, not treat the last child as the parent review.

## Acceptance Criteria

- [ ] Planning, work, and review guides explain that a parent moves to review after its children are complete.
- [ ] Parent review verifies every child is done and checks the parent criteria against the complete collection of changes.
- [ ] Parent review explicitly considers whether the changes fit together, whether property tests are appropriate, and whether the result makes sense to users.
- [ ] chitty run can review a parent with no branch without blocking solely because the branch is absent.
- [ ] A passing branchless parent review completes the parent without requiring a merge of an empty branch.

## Notes

Planner, 2026-11-27: `parent` is being replaced by `epic:<name>` labels (decided with the person). Whether reviewing a whole collection of changes catches anything the reviews of its pieces miss is a question for the next retro (`TASK-112`), not settled yet. If it is wanted, it can be an ordinary last ticket that depends on the final pieces, rather than a parent review.

## Summary

Backlog triage 2026-12-11, agreed with the person: `parent` is replaced by `epic:` labels and the retro meant to decide this (`TASK-112`) was dropped. If wanted, add an ordinary last ticket that depends on the final pieces.

## History

- 2026-11-13T19:51:40Z zesty-umber-puffin → backlog
- 2026-11-27T11:29:00Z mellow-umber-urchin: changed notes
- 2026-11-30T20:30:16Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:40:51Z sunny-bronze-yellowhammer: changed labels
- 2026-12-12T00:09:06Z witty-amber-marten: changed summary
- 2026-12-12T00:09:06Z witty-amber-marten backlog → dropped
