---
title: Observations can be neither pulled nor dismissed
status: planning
labels:
  - owner:plan-loop
created: 2026-12-07
moved_from: TASK-PNMX8B
---

## Description

On 2026-12-04, turning a waiting observation into a ticket failed twice: `chitty inbox --pull --observations --id <id>` says "--observations cannot be combined with --pull", and `chitty inbox --observations --id <id> --dismiss <reason>` says "--dismiss requires --id and cannot be combined with --pull, --observations or PROJECT". So the ticket had to be made by hand with `chitty add` in a plan worktree, and the observation stays listed (15 are waiting, several already ticketed or duplicated). Suggest letting `--pull --id` and `--dismiss` accept observation IDs, or saying in the error how observations are meant to be cleared.

## Notes

### 2026-12-07T21:40:21Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:21Z kind-ochre-toad → backlog
- 2026-12-07T21:40:21Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-PNMX8B
- 2026-12-07T22:21:07Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:35:54Z plan-loop: changed owner
- 2026-12-07T23:35:54Z plan-loop to-plan → planning
