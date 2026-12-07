---
title: 'Eventual queue: what the loop will run'
status: done
created: 2026-12-07
moved_from: TASK-JTMZGF
---

## Description

People cannot tell which tickets `chitty run --loop` will eventually run and which will sit until someone plans, unblocks or fixes them. `chitty next --count N` shows only tickets eligible right now. This ticket adds the logic; `chitty list --queue` (a separate ticket that depends on this one) shows it.

The eventual queue is the tickets a plain `chitty run --loop` (no `--mode`, `--owner` or `--agent`) will run with no more planning, error fixing or human action, in run order, assuming every run succeeds. A `todo` ticket waiting on dependencies counts when every dependency is `done` or is itself in the queue; `doing` and `review` tickets ignore dependencies, as the loop does (`skip_reason`). Tickets the loop skips stay out: an owner (including `human` and `untestable`, unless `untestable_agent` admits them), the `human` context, a `conflict`, or (for `todo`) an unfinished dependency outside the queue. Running (locked) tickets are included as if unlocked.

In `src/chitty/selection.py`, add `eventual_queue(facts, *, order, priorities, untestable_agent) -> list[TicketFacts]`. It simulates the loop: treat every fact as unlocked (a running ticket will finish); repeatedly call `ranked` with `owner=None`, no modes, the given `order`, `priorities` and `untestable_agent`, and `held_up` and `priority_of` recomputed from the current facts; take its first ticket and append it; set that fact's status to `done`, and set `state="done"` on every other fact's dependency whose `TaskId.parse(reference)` equals the ticket's ID (as `held_up` matches); stop when `ranked` returns nothing. A ticket taken at `todo` counts as done after one step.

In `src/chitty/store.py`, add `eventual_queue(repo) -> list[StoredTask]`, building facts, `order` and `untestable_agent` exactly as `next_queue` does; move that shared part into one helper both call.

Out of scope: any CLI (next ticket); `--mode`, `--owner` and `--agent` variants; the plan loop.

## Acceptance Criteria

- [x] Hypothesis property tests in `tests/test_property_next.py` for `selection.eventual_queue`, over generated ticket facts with statuses, owners, contexts, labels, priorities, locks, conflicts and dependencies among the generated tickets (references in mixed case), with `untestable_agent` drawn: every returned ticket appears once; each returned `todo` ticket's dependencies are `done` or appear earlier in the result; the first ticket is `ranked(...)[0]` with the same arguments on the facts with every lock cleared (or the result is empty when that returns nothing), so locked tickets are included; and after marking every returned ticket `done`, `ranked` returns nothing. Stub `eventual_queue` to return `[]` first so the tests fail on assertions.
- [x] New test `tests/test_next.py::test_eventual_queue_from_repo` (through `store.eventual_queue` on a real repository): ticket A `todo`, B `todo` depending on A, C `todo` depending on a `to-plan` ticket D, and E `todo` owned by `human`; the result is A then B.

## Plan

Add property tests against a stub and confirm failure, then implement the repeated ranking simulation and share repository selection inputs with next_queue. Add the real-repository scenario and run formatting, checks and tests.

## Notes

### 2026-12-07T23:18:57Z friendly-hazel-raven

The eventual queue property failed against the required empty stub: an eligible review ticket was omitted.

### 2026-12-07T23:31:41Z plucky-dusky-kestrel

Reviewed:
1: pass - make check and make test passed; in a detached HEAD with eventual_queue stubbed to return [], PYTHONPATH=src pytest tests/test_property_next.py::test_eventual_queue_properties failed with None != TASK-1.
2: pass - make test passed; with the same empty stub, PYTHONPATH=src pytest tests/test_next.py::test_eventual_queue_from_repo failed with [] != [TASK-1, TASK-2].

## Summary

Implemented eventual queue simulation and shared repository selection inputs. Property tests failed against the empty stub and pass with the implementation; repository scenario, make check and make test pass.

## History

- 2026-12-07T21:40:17Z kind-ochre-toad → backlog
- 2026-12-07T21:40:17Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-JTMZGF
- 2026-12-07T23:07:03Z kind-ochre-toad backlog → planning
- 2026-12-07T23:07:26Z kind-ochre-toad: changed title, description, acceptance criteria
- 2026-12-07T23:07:29Z kind-ochre-toad planning → cold-read
- 2026-12-07T23:08:33Z kind-ochre-toad cold-read → planning
- 2026-12-07T23:08:36Z kind-ochre-toad: changed title, description, acceptance criteria
- 2026-12-07T23:08:51Z kind-ochre-toad: changed acceptance criteria
- 2026-12-07T23:08:54Z kind-ochre-toad planning → cold-read
- 2026-12-07T23:09:53Z kind-ochre-toad cold-read → planning
- 2026-12-07T23:10:06Z kind-ochre-toad: replaced notes; changed acceptance criteria
- 2026-12-07T23:10:10Z kind-ochre-toad: changed acceptance criteria
- 2026-12-07T23:10:13Z kind-ochre-toad: changed description, acceptance criteria
- 2026-12-07T23:10:23Z kind-ochre-toad planning → todo
- 2026-12-07T23:16:00Z friendly-hazel-raven todo → doing
- 2026-12-07T23:18:18Z friendly-hazel-raven: wrote the plan
- 2026-12-07T23:18:57Z friendly-hazel-raven: changed notes
- 2026-12-07T23:22:06Z friendly-hazel-raven: changed summary
- 2026-12-07T23:24:10Z friendly-hazel-raven: changed owner
- 2026-12-07T23:24:10Z friendly-hazel-raven doing → review
- 2026-12-07T23:31:41Z plucky-dusky-kestrel: changed notes; ticked acceptance criteria
- 2026-12-07T23:31:41Z plucky-dusky-kestrel review → done
