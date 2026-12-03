---
title: Group `chitty list` by epic with `--by-epic`
status: planning
labels:
  - epic:TASK-10150
owner: plan-loop
created: 2026-11-30
moved_from: TASK-YAWNKY
---

## Description

Decided by the person, 2026-11-30: a `chitty list --by-epic` option. Today a group is visible only one at a time, with `chitty list -l epic:<ID>`, so a person cannot see how the backlog is grouped.

With `--by-epic`, list each parent (the ticket an `epic:<ID>` label names) followed by its children, indented, then the tickets with no epic. Other filters (`-s`, `-l`, `--search`) apply as usual. The default output is unchanged. Pairs with `TASK-261`, which shows an `epic:` label as one emoji. To settle when planning: whether `--json` nests children or adds a field, and how a child whose parent is filtered out is shown.

## History

- 2026-11-30T22:42:41Z sunny-bronze-yellowhammer → backlog
- 2026-11-30T22:42:43Z sunny-bronze-yellowhammer: renumbered from TASK-YAWNKY
- 2026-12-01T16:42:32Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T10:53:29Z plan-loop: changed owner
- 2026-12-03T10:53:29Z plan-loop to-plan → planning
