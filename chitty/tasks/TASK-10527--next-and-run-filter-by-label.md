---
title: '`next` and `run` filter by label'
status: done
labels:
  - epic:TASK-10513
priority: medium
created: 2026-12-17
moved_from: TASK-X9ZC89
---

## Description

`chitty list` filters by `-l/--label`, but `chitty next` and `chitty run` cannot, so a person cannot ask for the next bug ticket or run only tickets in one epic. Give both the same option.

- `chitty next` and `chitty run` take `-l/--label` (repeatable), parsed as `chitty list -l` parses it: only tickets carrying every given label are chosen. Without it, choice is unchanged.
- The MCP `next` tool takes a `label` list with the same meaning.
- Filter the eligible queue without changing the order of the matching tickets. `next --count` counts only matching tickets. When nothing matches, `next` fails as it does today on an empty queue, and its message says how many eligible tickets the labels excluded.
- `run -l` is refused with `--ticket`, `--errors` or `--mode plan`, with a usage error, as `--owner` already is for the last two. `run --loop` passes the labels to each child run, as it already passes `--owner`.

Out of scope: positional tokens (another ticket under `epic:TASK-10513`), status filters on `next`.

## Acceptance Criteria

- [ ] Hypothesis property test in `tests/test_property_next.py`: for generated tickets (some with dependencies) and a generated label set of one or more labels, the queue with those labels equals the queue without labels with every ticket missing any of the labels removed, in the same order; when that is empty, `next` raises.
- [ ] New tests in `tests/test_next.py`: `chitty next -l x` names the highest-ranked ticket labelled `x` while a higher-ranked unlabelled ticket exists, and so does the MCP `next` tool with `label=["x"]`; with no eligible ticket labelled `x`, the message gives the number excluded.
- [ ] New `tests/test_run_label.py`, using the test agent commands of `tests/test_run_agent_owner.py`: `chitty run -l x` starts the ticket labelled `x`; `chitty run --loop -l x` passes `-l x` to the child run; `chitty run -l x --errors` exits with status 2.

## Plan

Filter the already ordered eligible queue by parsed labels, thread labels through CLI, MCP and runner including loop children, validate incompatible options, and cover queue properties and command behavior with tests.

## Notes

### 2026-12-17T13:00:05Z honest-amber-adder

The four new tests fail against the original implementation (missing label options and queue parameter) and pass with the change. Decided: use the long --label spelling for loop child arguments because it has the same Click semantics as -l.

### 2026-12-17T13:17:24Z witty-ginger-raven

Reviewed: Label filtering preserves queue order and reaches both front ends and runner children. `make check` and `make test` passed (2057 tests).
1: pass - `test_label_queue_is_order_preserving_filter` passes; on the merge base with the new tests applied it failed with `next_queue() got an unexpected keyword argument 'labels'`.
2: pass - `test_next_label_cli_and_mcp` passes for CLI, MCP and exclusion count; on the merge base it failed with `No such option '-l'`.
3: pass - `tests/test_run_label.py` passes for selection, loop forwarding and incompatible options; on the merge base both tests failed with `No such option '-l'`.

## Summary

Added repeatable label filters to next, run and MCP next, preserving eligible queue order and forwarding labels to loop children. Added property, CLI, MCP and runner tests; make check and make test pass. New tests also fail against the original implementation.

## History

- 2026-12-17T10:42:04Z golden-white-urchin → planning
- 2026-12-17T10:42:17Z golden-white-urchin planning → cold-read
- 2026-12-17T10:43:01Z golden-white-urchin: cold read
- 2026-12-17T10:43:02Z golden-white-urchin cold-read → planning
- 2026-12-17T10:43:53Z golden-white-urchin: changed description, acceptance criteria
- 2026-12-17T10:44:00Z golden-white-urchin planning → cold-read
- 2026-12-17T10:44:23Z golden-white-urchin: cold read
- 2026-12-17T10:44:24Z golden-white-urchin cold-read → planning
- 2026-12-17T10:45:39Z golden-white-urchin planning → todo
- 2026-12-17T10:45:44Z golden-white-urchin: renumbered from TASK-X9ZC89
- 2026-12-17T12:49:20Z honest-amber-adder todo → doing
- 2026-12-17T12:53:41Z honest-amber-adder: ran work with agent_command
- 2026-12-17T12:53:54Z honest-amber-adder: wrote the plan
- 2026-12-17T13:00:05Z honest-amber-adder: changed notes
- 2026-12-17T13:00:14Z honest-amber-adder: changed summary
- 2026-12-17T13:07:14Z honest-amber-adder: changed owner
- 2026-12-17T13:07:14Z honest-amber-adder doing → review
- 2026-12-17T13:12:21Z witty-ginger-raven: ran review with agent_command
- 2026-12-17T13:17:24Z witty-ginger-raven: changed notes
- 2026-12-17T13:17:24Z witty-ginger-raven review → done
