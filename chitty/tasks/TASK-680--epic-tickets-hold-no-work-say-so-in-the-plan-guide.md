---
title: 'Epic tickets hold no work: say so in the plan guide'
status: dropped
labels:
  - untestable
  - guide
created: 2026-11-24
---

## Description

Add one rule to `src/chitty/roles/plan.md`: an epic ticket holds no work of its own. Anything its children need, such as a design decision in a doc, goes in a separate ticket that the children depend on (`depends_on`), so it lands on `main` before they start.

Why: in shelfpath, umbrella `TASK-1` adopted the Shelf design in `DOMAIN_MODEL.md` and other docs on its `task-1` branch. That branch could not land until the children were done. Workers start from `main`, so the worker on `TASK-7` found no Shelf design, sent the ticket back to planning, and wasted a run.

Where: extend the existing sentence "Group related tickets with an `epic:<name>` label." Suggested wording: "Group related tickets with an `epic:<name>` label; the epic ticket holds no work, so put anything the children need in its own ticket that they depend on." It adds about 15 words to a guide every planner reads. That is worth it: each miss costs a full worker run and a replan, and nothing else in the guide covers it.

Out of scope: warning about, or showing workers, unlanded commits on a parent's branch. Chitty has no parent link to follow: the `parent` field was replaced by `epic:` labels, and shelfpath's children carried `epic:shelf-model`, not a link to `TASK-1`.

## Summary

In shelfpath, umbrella `TASK-1` adopted a design in docs on its own branch, which could not land until its children were done. A child worker started from `main`, found no design, and sent its ticket back to planning, wasting a run.

The ticket now asks for one rule in `src/chitty/roles/plan.md`: an epic ticket holds no work of its own. Anything the children need goes in a separate ticket that they depend on, so it lands first. It is labelled `untestable` (guide wording only).

## History

- 2026-11-24T22:21:43Z zesty-coral-newt → backlog
- 2026-11-24T22:21:44Z zesty-coral-newt: changed notes
- 2026-11-30T20:30:48Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:12Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T08:13:27Z plan-loop: changed owner
- 2026-12-03T08:13:27Z plan-loop to-plan → planning
- 2026-12-03T08:14:16Z plan-loop: replaced notes; changed title, labels, owner, description
- 2026-12-03T08:14:16Z plan-loop planning → to-approve
- 2026-12-03T11:40:50Z human: changed summary
- 2026-12-03T11:40:50Z human to-approve → dropped
- 2026-12-07T21:37:31Z plucky-ebony-falcon: changed owner
