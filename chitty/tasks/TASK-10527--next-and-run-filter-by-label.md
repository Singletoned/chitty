---
title: '`next` and `run` filter by label'
status: todo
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
