---
title: Rank `chitty next` by the priority of the tickets a ticket holds up
status: done
labels:
  - epic:TASK-70
created: 2026-11-22
---

## Description

`chitty next` (and so `chitty run`) orders candidates by status, `bug` label, priority and ID (`choose` in `src/chitty/selection.py`). Decided with the person, 2026-12-01: a ticket is as important as the most important ticket it holds up, and the number of tickets it holds up breaks ties.

Definitions, over `TicketFacts` as `_selection_facts` in `src/chitty/store.py` builds them (stopping at the first `broken` dependency):

- A ticket's \*held-up set\* is every ticket that waits on it, directly or through other tickets, each counted once. A waits on B when A is not archived, not `done`, and has a dependency fact for B with state `unfinished`: the rule `blocking_ids` uses. References compare as `str(TaskId.parse(reference))`. A ticket that also waits on something else still counts. A ticket is never in its own set, even in a dependency cycle.
- Its \*effective priority rank\* is the lowest `priority_rank` among itself and its held-up set.

Change:

- New pure functions in `src/chitty/selection.py`: `held_up(facts: Iterable[TicketFacts]) -> dict[str, frozenset[str]]`, mapping every given ticket ID to its held-up set (empty when nothing waits on it), and `effective_rank(fact: TicketFacts, held: Mapping[str, frozenset[str]], priority_of: Mapping[str, str | None], priorities: Sequence[str]) -> int`.
- `choose` gains required keyword parameters `held` (from `held_up`) and `priority_of` (ID to priority), both covering every active ticket, because dependents outside the mode or owner filter still count. It orders by status, `bug` label, effective priority rank, then larger held-up set first, then ID.
- `next_action` in `src/chitty/store.py` builds the map from facts with `dependencies=True` for every active ticket in `repo.all_tasks()`. Today it reads dependencies only for eligible `todo` tickets; drop that laziness and its comment. Reads are memoised, so Git calls should not grow with the number of tickets.
- Update the order in `docs/plan/next-action-and-runner.md` (lines 5 to 11).

Out of scope: `chitty list` order and display, the empty-queue summary, and inheriting the `bug` label.

Property tests with Hypothesis, in a new `tests/test_property_held_up.py`, over random sets of facts with random `done`, `unfinished` and `broken` dependencies (including cycles and lower-case references) and random priorities:

- `held_up` equals an independent reachability search over `unfinished` dependency facts of waiting tickets, and does not depend on the order of the facts;
- with no dependencies (so `held_up` gives only empty sets), `choose` picks what the old key `(status, bug, priority_rank, id)`, written inline in the test, picks;
- among candidates with the chosen ticket's status and `bug` label, none has a better effective rank, or an equal rank and a larger held-up set.

## Acceptance Criteria

- [x] New property test `tests/test_property_held_up.py::TestPropertyHeldUp::test_held_up_matches_reachability`: `held_up` equals an independent reachability search and ignores fact order, as described above
- [x] New property test `tests/test_property_held_up.py::TestPropertyHeldUp::test_choose_ranks_by_effective_priority`: the second and third properties above
- [x] New test `tests/test_next_held_up.py::TestNextHeldUp::test_low_blocker_of_high_ticket_comes_first`: with `todo` `TASK-1` at priority `low`, `todo` `TASK-2` at `medium`, and `planning` `TASK-3` at `high` depending on `TASK-1`, `chitty next` prints `work TASK-1`; with the dependency removed it prints `work TASK-2`
- [x] Regression tests: `tests/test_property_next.py` and `tests/test_priorities_config.py`, with `choose` callers passing `held` and `priority_of`; and new `tests/test_list_performance.py::TestListPerformance::test_next_git_trace_is_constant_in_task_count`, modelled on `test_list_git_trace_is_constant_in_task_count`, with tickets that have dependencies

## Plan

Build reverse unfinished dependency reachability for all active facts, rank candidates by inherited priority and downstream count, and add property, CLI and Git trace regression tests. Verify the new CLI regression fails before the fix, then format and run checks.

## Notes

### 2026-12-02T01:37:17Z plucky-amber-raven

Before the fix, the new CLI regression failed as expected: next selected TASK-2 rather than the low-priority blocker TASK-1.

### 2026-12-02T01:51:57Z tidy-zinc-dormouse

Reviewed: implementation and complete diff checked; make check passed (1556 tests).
1: pass - reachability and order property passed; in a temporary merge-base worktree, changing unfinished edges to done made test_held_up_matches_reachability fail.
2: pass - old-key and effective-rank properties passed; with TEST_TIER=thorough in a temporary merge-base worktree, replacing effective rank with own priority failed test_choose_ranks_by_effective_priority, as did removing the held-count tie-break.
3: pass - test_low_blocker_of_high_ticket_comes_first passed; reverting ranking to the old key in a temporary merge-base worktree failed with work TASK-2 instead of work TASK-1.
4: pass - make check passed the specified regression properties, priority tests and dependent-ticket Git trace test.

## Summary

Next ranks tickets by effective priority inherited from transitive unfinished dependents, then by dependent count. Added reachability and ordering properties, CLI regression and constant Git-call coverage. make check passed (1556 tests); the CLI regression failed before the fix.

## History

- 2026-11-22T09:47:35Z friendly-jade-stoat → backlog
- 2026-11-22T09:47:36Z friendly-jade-stoat: changed notes
- 2026-11-30T20:30:55Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:36Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T21:52:48Z plan-loop: replaced notes; changed title, owner, description
- 2026-12-01T21:52:48Z plan-loop to-plan → cold-read
- 2026-12-01T21:53:02Z plan-loop: changed acceptance criteria
- 2026-12-01T21:53:04Z plan-loop: changed acceptance criteria
- 2026-12-01T21:53:05Z plan-loop: changed acceptance criteria
- 2026-12-01T21:53:07Z plan-loop: changed acceptance criteria
- 2026-12-01T21:54:39Z plan-loop: changed description
- 2026-12-01T21:54:39Z plan-loop cold-read → planning
- 2026-12-01T21:54:42Z plan-loop: changed acceptance criteria
- 2026-12-01T21:55:18Z plan-loop planning → cold-read
- 2026-12-01T21:55:26Z plan-loop: changed description
- 2026-12-01T21:56:34Z plan-loop: changed description
- 2026-12-01T21:56:34Z plan-loop cold-read → planning
- 2026-12-01T21:56:41Z plan-loop: changed acceptance criteria
- 2026-12-01T21:56:44Z plan-loop: changed owner
- 2026-12-01T21:56:44Z plan-loop planning → to-approve
- 2026-12-01T21:56:52Z plan-loop: changed description
- 2026-12-01T22:02:25Z human: changed owner
- 2026-12-01T22:02:25Z human to-approve → todo
- 2026-12-02T01:34:38Z plucky-amber-raven todo → doing
- 2026-12-02T01:36:53Z plucky-amber-raven: wrote the plan
- 2026-12-02T01:37:17Z plucky-amber-raven: changed notes
- 2026-12-02T01:43:48Z plucky-amber-raven: changed summary; ticked acceptance criteria
- 2026-12-02T01:45:48Z plucky-amber-raven doing → review
- 2026-12-02T01:51:57Z tidy-zinc-dormouse: changed notes
- 2026-12-02T01:51:57Z tidy-zinc-dormouse review → done
