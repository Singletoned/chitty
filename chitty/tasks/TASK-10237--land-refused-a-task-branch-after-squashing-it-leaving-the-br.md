---
title: land refused a task branch after squashing it, leaving the branch reset and changes staged
status: planning
labels:
  - bug
  - epic:TASK-10154
owner: plan-loop
created: 2026-12-02
---

## Description

In echonomicon on 2026-12-02 (chitty 0.10.0), `chitty land` on branch task-22 (TASK-22 edits plus a new human ticket and an edit to TASK-T8MDTS) failed with "Error: changes outside TASK-22: ...". By then it had already reset the branch to main and staged the squashed diff. It did not restore the branch. Renaming the branch to plan/... and re-running land then failed with "uncommitted changes". Recovery: commit the staged diff by hand, then land. Expected: check scope before rewriting anything, or roll back on refusal. Also renumbering HUMAN-HF22MX to HUMAN-15 happened in that same staged state. Cost: confusing state and a manual recovery; a less careful agent might discard the staged work.

## Notes

### 2026-12-02T15:48:28Z kind-ebony-gannet

Suggestion origin: echonomicon

## History

- 2026-12-02T15:48:28Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:28Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:45Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:38Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T18:10:41Z kind-ebony-gannet: changed labels
- 2026-12-02T20:08:51Z plan-loop: changed owner
- 2026-12-02T20:08:51Z plan-loop to-plan → planning
