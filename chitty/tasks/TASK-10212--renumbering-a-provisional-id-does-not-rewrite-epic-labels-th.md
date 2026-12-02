---
title: Renumbering a provisional ID does not rewrite epic labels that name it
status: planning
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

Seen 2026-11-30: a planner created seven parent tickets on a plan/ branch (provisional IDs such as TASK-EDDJVK) and labelled 52 children epic:TASK-EDDJVK etc. chitty land renumbered the parents to TASK-10148..10154 and rewrote references in descriptions, but every epic:<provisional> label kept the old ID, leaving 52 dangling epic labels. Fixing it took a second plan branch and 52 edits. The plan guide recommends epic:<name> labels and planning on plan/ branches, so this will recur. Suggest: renumber rewrites labels of the form epic:<old ID>, and chitty check warns about an epic:<ID> label naming no ticket.

## Notes

### 2026-12-02T15:48:16Z kind-ebony-gannet

Suggestion origin: chitty

## History

- 2026-12-02T15:48:15Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:16Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:22Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:22Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T19:58:11Z plan-loop: changed owner
- 2026-12-02T19:58:11Z plan-loop to-plan → planning
