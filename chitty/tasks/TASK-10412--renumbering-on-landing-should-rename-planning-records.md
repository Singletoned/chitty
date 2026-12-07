---
title: Renumbering on landing should rename planning records
status: planning
labels:
  - owner:plan-loop
created: 2026-12-07
moved_from: TASK-NW39T6
---

## Description

TASK-QRRYRG was split off and planned on TASK-331's branch; its planning record was `.git/chitty/plan/TASK-QRRYRG.yaml`. When TASK-331 landed (10b91cbf4, renumber 315b8240f) the ticket became TASK-10365, but the record kept its provisional name and `id`, so `chitty serve` showed nothing for a `to-approve` ticket (fixed by hand 2026-12-06). When landing renumbers a provisional ID, rename `<id>.yaml` (and its `id` field, and references in other records) in the plan directory.

## Notes

### 2026-12-07T21:40:20Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:20Z kind-ochre-toad → backlog
- 2026-12-07T21:40:20Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-NW39T6
- 2026-12-07T22:20:59Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:15:53Z plan-loop: changed owner
- 2026-12-07T23:15:53Z plan-loop to-plan → planning
- 2026-12-07T23:16:11Z plan-loop: changed owner
- 2026-12-07T23:16:11Z plan-loop planning → to-plan
- 2026-12-07T23:25:51Z plan-loop: changed owner
- 2026-12-07T23:25:51Z plan-loop to-plan → planning
