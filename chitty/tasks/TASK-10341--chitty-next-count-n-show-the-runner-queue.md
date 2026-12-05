---
title: '`chitty next --count N`: show the runner queue'
status: done
created: 2026-12-04
---

## Description

A person cannot easily tell whether `chitty run` will pick anything up, or what it will take after the current ticket. `chitty list` shows every active ticket, including ones the runner skips, and `chitty next` shows only the first choice, as a bare ID.

Add `--count N` (N ≥ 1) to `chitty next`, listing up to N tickets, with titles, in the order the runner would take them now.

- `src/chitty/selection.py`: add `ranked(...)`, taking the same arguments as `choose` (including the caller's `held` from `held_up` and `priority_of`) and returning every eligible ticket sorted by `choose`'s key. `choose` returns the first item of `ranked`, or `None`, so the two cannot drift apart.
- `src/chitty/store.py`: add a frozen dataclass `QueuedTicket(action: NextAction, title: str)` whose `as_dict()` is `action.as_dict()` plus `"title"`, and `next_queue(repo, *, modes, owner, count) -> list[QueuedTicket]`, holding the body of today's `next_action`; the title is `stored.task.frontmatter.title`. `next_action` keeps its signature and returns `next_queue(..., count=1)[0].action`. `NextAction` does not change. With no eligible ticket, the existing `NoNextTicket` error and empty-queue summary are unchanged.
- `src/chitty/cli.py`: without `--count`, `chitty next` output (text and `--json`) is exactly as now. With `--count`, it calls `next_queue` and prints one line per ticket, `<mode> <ID> <title>`, or with `--json` a list of `QueuedTicket.as_dict()`. Refuse N < 1 with `click.IntRange(min=1)`.

So `run.py`, `mcp.py` and existing tests need no change.

Out of scope: predicting tickets that later become eligible (for example dependents of the first); the MCP `next` tool.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_property_next.py::test_ranked_matches_choose`, using the module's fact strategies and passing the real `held_up(facts)` and `priority_of` (not the empty `held` of the module's local `choose` helper): over generated facts, modes, owner and order, `ranked(...)` holds each eligible ticket once (those for which `selection.choose`, imported as `select`, returns the ticket when given it alone under the same arguments), is sorted by `select`'s key, and its first item is `select(...)`, or it is empty when `select` returns `None`.
- [x] New test `tests/test_next.py::test_next_count_lists_the_queue` using the `next_repo` fixture: with `todo` tickets A, B and C (IDs in that order) and `todo` ticket D depending on A, `chitty next --count 5` prints A, B, C in that order, each line `work <ID> <title>`, and not D; `chitty next --count 0` exits with code 2 (click usage error). Regression tests: `tests/test_next.py` passes unchanged.

## Plan

Extract ranked selection from choose, build titled queue in store while preserving next_action, and add the optional CLI count output. Verify ranking with generated facts and cover text, JSON, limits and empty queues, then update the next-action design and run checks.

## Notes

### 2026-12-05T07:41:45Z friendly-yellow-gannet

Reviewed: implementation and complete diff checked; make check and make test passed (1624 tests).
1: pass - test_ranked_matches_choose passes; applying the test to the merge base with PYTHONPATH set to its src fails collection with ImportError: cannot import name 'ranked'.
2: pass - test_next_count_lists_the_queue and tests/test_next.py pass in make test; the new test on the merge base fails with No such option '--count'.

## Summary

Added ranked selection and titled queue output for next --count, preserving existing next and MCP behavior. Verified make check, make test, and focused queue and ranking tests.

## History

- 2026-12-04T20:05:32Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:32Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:22Z sunny-fawn-kestrel backlog → planning
- 2026-12-04T21:09:01Z sunny-fawn-kestrel: changed title, description
- 2026-12-04T21:09:05Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:09:09Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:09:14Z sunny-fawn-kestrel: replaced notes
- 2026-12-04T21:09:14Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:09:24Z sunny-fawn-kestrel: changed labels
- 2026-12-04T21:10:21Z sunny-fawn-kestrel: changed description
- 2026-12-04T21:10:21Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T21:10:24Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:10:24Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:10:27Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:11:25Z sunny-fawn-kestrel: changed labels, description
- 2026-12-04T21:11:25Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T21:11:30Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:11:30Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:11:34Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:12:07Z sunny-fawn-kestrel cold-read → todo
- 2026-12-05T07:07:07Z rosy-silver-puffin todo → doing
- 2026-12-05T07:10:11Z rosy-silver-puffin: wrote the plan
- 2026-12-05T07:15:38Z rosy-silver-puffin: changed summary
- 2026-12-05T07:18:26Z rosy-silver-puffin: changed owner
- 2026-12-05T07:18:26Z rosy-silver-puffin doing → review
- 2026-12-05T07:41:45Z friendly-yellow-gannet: changed notes; ticked acceptance criteria
- 2026-12-05T07:41:45Z friendly-yellow-gannet review → done
