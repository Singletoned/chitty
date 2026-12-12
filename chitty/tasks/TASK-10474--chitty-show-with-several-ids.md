---
title: '`chitty show` with several IDs'
status: todo
labels:
  - epic:ticket-reading
priority: medium
created: 2026-12-12
moved_from: TASK-JTDXAF
---

## Description

Agents loop over ticket files with shell tools to read several tickets, because `chitty show` takes one ID. Reading files directly gives stale text when a newer copy is on a ticket branch. `chitty show` already chooses the right copy.

Let `chitty show` take one or more IDs (`ID...`), in `src/chitty/cli.py`. It resolves every ID before printing anything, so an unknown ID exits non-zero with no output. It then prints each ticket's normal output in the order given, with one blank line between tickets. With `--json` and several IDs it prints a JSON list of the objects one ID gives; with one ID the output is unchanged.

Out of scope: the MCP `show` tool.

## Acceptance Criteria

- [ ] Property test in `tests/test_show_several.py` (Hypothesis): for a generated set of tickets and any list of two or more of their IDs, possibly repeated, with or without `--history`, `chitty show <IDs>` prints each single-ID output in order, joined by one blank line, and `--json` prints the list of each single-ID JSON object.
- [ ] Test `tests/test_show_several.py::test_unknown_id_prints_nothing`: `chitty show <known> TASK-99999`, with and without `--json`, exits non-zero, prints nothing on standard output, and its error names `TASK-99999`.
- [ ] Regression tests: `tests/test_show_history.py`, `tests/test_show_dependency_marker.py` and `tests/test_show_branch_changes.py` (single-ID output unchanged).

## History

- 2026-12-12T10:54:01Z plan-loop → planning
- 2026-12-12T10:54:22Z plan-loop planning → cold-read
- 2026-12-12T10:54:46Z plan-loop: cold read
- 2026-12-12T10:54:47Z plan-loop cold-read → planning
- 2026-12-12T10:54:59Z plan-loop: changed acceptance criteria
- 2026-12-12T10:55:04Z plan-loop planning → cold-read
- 2026-12-12T10:55:26Z plan-loop: cold read
- 2026-12-12T10:55:26Z plan-loop cold-read → planning
- 2026-12-12T10:55:46Z plan-loop: changed acceptance criteria
- 2026-12-12T10:55:48Z plan-loop planning → cold-read
- 2026-12-12T10:56:03Z plan-loop: cold read
- 2026-12-12T10:56:04Z plan-loop cold-read → planning
- 2026-12-12T10:56:33Z plan-loop: changed description, acceptance criteria
- 2026-12-12T10:57:03Z plan-loop planning → to-approve
- 2026-12-12T10:57:09Z plan-loop: renumbered from TASK-JTDXAF
- 2026-12-12T11:14:37Z human to-approve → todo
- 2026-12-12T17:05:50Z lively-bronze-quail: changed owner
