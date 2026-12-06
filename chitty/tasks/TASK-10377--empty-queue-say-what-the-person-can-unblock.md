---
title: 'Empty queue: say what the person can unblock'
status: done
labels:
  - epic:empty-queue
created: 2026-12-06
moved_from: TASK-H4BYV7
---

## Description

When nothing is runnable, `chitty next` and `chitty run` print `empty_queue_summary` (`src/chitty/selection.py`). Two gaps hide where the person must act:

- Its `N waiting:` line names each waiting ticket's \*direct\* blocker, often another waiting `todo` ticket. On 2026-12-06 it said `TASK-10185 (todo) blocks 2`, when the real chain end was TASK-10372 (`to-approve`) holding up 6.
- It drops `to-approve` tickets entirely: it skips facts whose status is not in `order` (default `review, doing, todo`). 13 tickets waited for approval and the message did not say so.

Change `empty_queue_summary` only (callers in `store.py` pass every non-archived ticket in the configured contexts as `facts`; counts use those facts):

1. In the `N waiting:` line, name chain ends instead of direct blockers. A chain end is a ticket reached by walking forward from a waiting ticket through unfinished dependencies until one has no unfinished dependencies of its own, or is not among `facts`. A ticket already visited on the walk (a cycle, which `chitty check` reports) ends that path. Count, for each chain end, the distinct in-scope waiting tickets it holds up, and rank by that count, then `TaskId`, as now. Show the chain end's status from its fact; if the chain end is not among `facts`, fall back to the dependency's recorded status, as now. Keep `MAX_EMPTY_QUEUE_BLOCKERS` and the `and N more` tail. Chain ends that are running or owned are still listed.
2. Count `to-approve` facts regardless of `order`, `modes` and `owner` (approval is always the person's), and put `N to approve` first in the comma-separated counts line, before `running`. Omit it at zero.

Example:

```
No next ticket
5 waiting: TASK-10372 (to-approve) blocks 4, TASK-10346 (to-plan) blocks 1
13 to approve, 1 running, 2 human, 6 untestable
```

TASK-586 (backlog) also changes this function; whichever lands second rebases.

Out of scope: `chitty list --blockers`; ranking by priority.

## Acceptance Criteria

- [x] `tests/test_property_next.py::test_empty_queue_summary_properties` draws dependency references from the generated fact IDs so chains form, builds its expected `waiting` blockers as chain ends with each end's status taken from its fact (or the recorded dependency status when it is not a fact), and builds its expected counts line with `N to approve` first, counting every `to-approve` fact whatever the modes, owner and order; it fails on the current code.
- [x] A new test `tests/test_next.py::test_empty_queue_names_chain_end` builds a `todo` ticket waiting on a `todo` ticket that waits on a `to-approve` ticket, and checks `chitty next` stderr names the `to-approve` ticket with `(to-approve) blocks 2`, does not name the middle ticket, and includes `1 to approve`; it fails on the current code.

## Plan

Model dependency chain ends and approval counts in the property test, add a CLI chain regression, verify both fail, then implement traversal and run formatting and checks.

## Notes

### 2026-12-06T16:12:18Z rosy-umber-dormouse

Both requested tests failed before the fix: the CLI reported the middle blocker and the property reported no approval count. Both pass after the fix.

### 2026-12-06T16:18:51Z zesty-ochre-puffin

Reviewed:
1: pass - property test passes on branch; applying test diff at merge base and running with PYTHONPATH set to its src fails with None != 1 to approve. It models generated chains and approval counts.
2: pass - CLI test passes on branch; at merge base it fails with TASK-1 blocks 1 and TASK-2 blocks 1 rather than TASK-1 blocks 2. Both tests run with pytest -q; make check passes.

## Summary

Empty queues now name distinct dependency chain ends and count approvals independently of selection filters. Added CLI and property coverage; make check and make test pass.

## History

- 2026-12-06T11:30:36Z calm-indigo-vole → planning
- 2026-12-06T11:31:53Z calm-indigo-vole planning → cold-read
- 2026-12-06T11:33:13Z calm-indigo-vole: changed description, acceptance criteria
- 2026-12-06T11:33:13Z calm-indigo-vole cold-read → planning
- 2026-12-06T11:34:06Z calm-indigo-vole: changed acceptance criteria
- 2026-12-06T11:35:08Z calm-indigo-vole planning → cold-read
- 2026-12-06T11:36:05Z calm-indigo-vole: changed acceptance criteria
- 2026-12-06T11:36:43Z calm-indigo-vole: changed description, acceptance criteria
- 2026-12-06T11:36:43Z calm-indigo-vole cold-read → planning
- 2026-12-06T11:36:50Z calm-indigo-vole planning → todo
- 2026-12-06T11:37:16Z calm-indigo-vole: renumbered from TASK-H4BYV7
- 2026-12-06T16:06:36Z rosy-umber-dormouse todo → doing
- 2026-12-06T16:09:01Z rosy-umber-dormouse: wrote the plan
- 2026-12-06T16:12:18Z rosy-umber-dormouse: changed notes, summary
- 2026-12-06T16:14:16Z rosy-umber-dormouse: changed owner
- 2026-12-06T16:14:16Z rosy-umber-dormouse doing → review
- 2026-12-06T16:18:51Z zesty-ochre-puffin: changed notes; ticked acceptance criteria
- 2026-12-06T16:18:51Z zesty-ochre-puffin review → done
