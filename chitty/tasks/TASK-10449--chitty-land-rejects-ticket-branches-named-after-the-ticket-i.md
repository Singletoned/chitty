---
title: chitty land rejects ticket branches named after the ticket ID
status: planning
created: 2026-12-09
moved_from: TASK-CG8C53
---

## Description

In circuitry, ticket worktrees are on branches named like `circuit-113` (created by chitty for ticket work), but `chitty land` in that worktree fails with 'landing requires a plan/ or task- branch'. The project AGENTS.md tells hand-started reviewers to run `chitty land` after a pass, so the documented path fails. I fast-forwarded main by hand with git merge --ff-only. Fix: let land accept the branch chitty itself assigns to a ticket (from the ticket's branch: field), or make ticket branches use the task- prefix land expects.

## Notes

### 2026-12-09T21:08:17Z quick-white-gannet

Suggestion origin: circuitry

## History

- 2026-12-09T21:08:17Z quick-white-gannet → backlog
- 2026-12-09T21:08:17Z quick-white-gannet: changed notes
- 2026-12-09T21:18:29Z quick-white-gannet backlog → to-plan
- 2026-12-09T21:20:51Z quick-white-gannet: renumbered from TASK-CG8C53
- 2026-12-09T21:21:13Z quick-white-gannet to-plan → planning
