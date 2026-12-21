---
title: 'Parent tickets: close when all children are done'
status: to-approve
labels:
  - needs-minor
priority: medium
created: 2026-12-21
moved_from: TASK-J9G6KR
---

## Description

A parent ticket only groups other tickets: it has the label `parent`, lists its children in `depends_on`, and has no work of its own. Nothing closes one when its children finish, so someone must notice and do it by hand. If it is `to-plan`, the plan loop starts a planning session on it instead. If a child is dropped, the parent waits for ever.

`chitty run` closes finished parents itself, before it chooses a ticket to work, review or plan (including `--mode plan` alone). A run with `--ticket` may do it or not, whichever is simpler.

A parent is finished when all of these are true:

- it has the label `parent` and no acceptance criteria (criteria mean it has work of its own);
- its status is `backlog`, `to-plan` or `todo`, and it is not archived;
- its owner is not `human`;
- no run or planning session holds it, and it has no ticket branch;
- it has at least one child, and every child is either done by the dependency check that ticket selection already uses, or `dropped` on the main branch.

A finished parent becomes `done`, or `dropped` if every child is `dropped`. The run writes a Summary naming each child and its status, records the change in History, commits it on the main branch, and prints one line naming the parent. No agent or review is involved. One pass per run is enough: a parent of parents may close on a later run.

Selection rules do not change. A `parent` ticket that does not meet these rules, such as one with criteria or no children yet, is planned or worked as it is today.

Update `docs/plan/next-action-and-runner.md`.

Out of scope: children linked only by an `epic:<ID>` label; closing parents from `chitty edit` or `chitty land`; dropped `REQ-` requests, which keep a parent waiting as now; guide wording (a separate ticket).

## Acceptance Criteria

- [ ] `tests/test_close_parents.py::test_parent_outcome`: a Hypothesis property test, without Git, that a ticket closes as `done`, closes as `dropped` or stays exactly as the description's rules say, whatever the order of its children. It varies labels, status, owner, criteria, archived, held, branch and child states (including none and unreadable).
- [ ] `tests/test_close_parents.py::test_run_closes_parent`: `chitty run --mode work` closes a `backlog` parent with one `done` and one `dropped` child, with the Summary, History, commit and printed line described, then works the next `todo` ticket. Three other parents are unchanged: one whose child is `done` only on an unlanded ticket branch, one held by a real run lock, and one with its own ticket branch. Example test: it checks Git and process wiring.
- [ ] `tests/test_close_parents.py::test_plan_run_closes_parent`: `chitty run --mode plan` moves a `to-plan` parent whose children are all finished to `done`, commits it, and starts no planning session for it. Example test: it checks process wiring.

## History

- 2026-12-21T20:41:54Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:54Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:51Z quick-zinc-ibis: changed title, priority
- 2026-12-21T20:47:51Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-J9G6KR
- 2026-12-21T22:13:58Z plan-loop to-plan → planning
- 2026-12-21T22:15:40Z plan-loop: replaced notes; changed labels, description, acceptance criteria
- 2026-12-21T22:15:47Z plan-loop planning → cold-read
- 2026-12-21T22:16:33Z plan-loop: cold read
- 2026-12-21T22:16:39Z plan-loop cold-read → planning
- 2026-12-21T22:17:01Z plan-loop: changed description, acceptance criteria
- 2026-12-21T22:17:22Z plan-loop planning → cold-read
- 2026-12-21T22:17:55Z plan-loop: cold read
- 2026-12-21T22:17:57Z plan-loop cold-read → planning
- 2026-12-21T22:18:16Z plan-loop: changed description, acceptance criteria
- 2026-12-21T22:18:20Z plan-loop planning → cold-read
- 2026-12-21T22:18:57Z plan-loop: cold read
- 2026-12-21T22:18:59Z plan-loop cold-read → planning
- 2026-12-21T22:19:09Z plan-loop: changed description, acceptance criteria
- 2026-12-21T22:19:13Z plan-loop planning → cold-read
- 2026-12-21T22:19:39Z plan-loop: cold read
- 2026-12-21T22:19:41Z plan-loop cold-read → planning
- 2026-12-21T22:19:55Z plan-loop planning → to-approve
