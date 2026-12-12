---
title: '`make thorough`: fix two failing property tests'
status: done
labels:
  - bug
  - epic:TASK-10152
priority: high
created: 2026-12-12
moved_from: TASK-MZRRKH
---

## Description

`make thorough` fails two property tests. Both are test bugs, not product bugs; `make test` misses them because its fixed examples never draw these inputs.

1. `tests/test_formatters.py::test_mdformat_leaves_generated_tickets_unchanged` builds `value` as a prefix plus a suffix drawn from an alphabet that includes `#`, then uses `value` as a label. With prefix `#` and a suffix starting with `#` it draws `##x`, which `parse_label` in `src/chitty/model.py` rightly rejects (`TaskError: invalid label '##x'`). Move the `value` strategy to a module-level name and change it so it never draws a label `parse_label` rejects, keeping the YAML-awkward characters it exists to test.
2. `tests/test_property_next.py::test_empty_queue_summary_properties`: the oracle counts an unfiltered `review` ticket owned by `untestable` as `untestable`. `empty_queue_summary` in `src/chitty/selection.py` counts it as `owned`, which is correct: `untestable` is no longer a special owner (`untestable_agent` was removed from config). Remove the oracle's `untestable` branch, and remove the dead `"untestable"` entry from the `labels` tuple in both `empty_queue_summary` and the oracle.

Run `make thorough` once at the end; report any failure in other tests in the review note rather than fixing it here.

Out of scope: other generators, and `untestable` as a label (kept by `tests/test_next.py::test_untestable_label_does_not_hold_review`).

## Acceptance Criteria

- [x] A new property test in `tests/test_formatters.py` draws from the formatter `value` strategy and checks `parse_label` accepts every value. `make test` runs Hypothesis derandomised, so give it enough examples (via `examples(...)` from `tests/__init__.py`) that it fails against the old strategy under `make test`.
- [x] `tests/test_property_next.py::test_empty_queue_summary_properties` gets an `@example` of one fact `TicketFacts("TASK-1", "work", "review", None, "untestable", False, False)` with no dependencies or conflicts, `modes=()`, `owner=None`, `order=PICK_ORDER`; it fails before the oracle fix and passes after (`empty_queue_summary` returns `1 owned`).

## Plan

Extract the formatter value strategy and add a deterministic property proving label validity; add the explicit queue-summary counterexample. Verify both fail before correcting the strategy and oracle, remove the dead summary label, then run checks and make thorough once.

## Notes

### 2026-12-12T17:13:57Z lively-bronze-quail

Before the fixes, the two focused tests failed as intended: formatter value ##x raised invalid label, and the explicit review ticket produced 1 owned versus oracle 1 untestable.

### 2026-12-12T17:37:50Z plucky-white-heron

Reviewed: The requested fixes are sound; `make check` passed. `make thorough` failed in unrelated `tests/test_property_sections.py::test_without_note` for `writes=[('0', ' ```')]` with `TaskError: Notes text changed section boundaries; use ### for headings and close code fences` (1978 passed, 759 subtests passed). Filed TASK-DDKC5X.
1: pass - `TEST_TIER=check uv run pytest -q tests/test_formatters.py::test_formatter_values_are_valid_labels` passes; in a detached base with the new test and old strategy it fails with `invalid label '##x'`.
2: pass - `TEST_TIER=check uv run pytest -q tests/test_property_next.py::test_empty_queue_summary_properties` passes; in a detached base with the new example and old oracle it fails with `1 owned` != `1 untestable`.

## Summary

Extracted and constrained formatter values to valid labels; corrected the queue-summary oracle and removed the dead category. Both new counterexamples failed before the fixes and pass afterward. make check passed; make thorough passed (1979 tests, 759 subtests).

## History

- 2026-12-12T11:17:57Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:57Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:17Z plucky-zinc-wren: changed title, labels, priority
- 2026-12-12T11:20:17Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-MZRRKH
- 2026-12-12T11:22:53Z plan-loop: changed owner
- 2026-12-12T11:22:53Z plan-loop to-plan → planning
- 2026-12-12T11:23:40Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-12T11:23:45Z plan-loop planning → cold-read
- 2026-12-12T11:24:07Z plan-loop: cold read
- 2026-12-12T11:24:08Z plan-loop cold-read → planning
- 2026-12-12T11:24:22Z plan-loop: changed description, acceptance criteria
- 2026-12-12T11:24:23Z plan-loop planning → cold-read
- 2026-12-12T11:24:44Z plan-loop: cold read
- 2026-12-12T11:24:44Z plan-loop cold-read → planning
- 2026-12-12T11:24:55Z plan-loop: changed acceptance criteria
- 2026-12-12T11:24:56Z plan-loop planning → cold-read
- 2026-12-12T11:25:17Z plan-loop: cold read
- 2026-12-12T11:25:18Z plan-loop cold-read → planning
- 2026-12-12T11:25:21Z plan-loop planning → to-approve
- 2026-12-12T12:50:29Z human to-approve → todo
- 2026-12-12T17:05:46Z lively-bronze-quail: changed owner
- 2026-12-12T17:10:38Z lively-bronze-quail todo → doing
- 2026-12-12T17:13:13Z lively-bronze-quail: ran work with agent_command
- 2026-12-12T17:13:25Z lively-bronze-quail: wrote the plan
- 2026-12-12T17:13:57Z lively-bronze-quail: changed notes
- 2026-12-12T17:22:12Z lively-bronze-quail: changed summary
- 2026-12-12T17:24:20Z lively-bronze-quail: changed owner
- 2026-12-12T17:24:20Z lively-bronze-quail doing → review
- 2026-12-12T17:27:31Z plucky-white-heron: ran review with agent_command
- 2026-12-12T17:37:50Z plucky-white-heron: changed notes; ticked acceptance criteria
- 2026-12-12T17:37:50Z plucky-white-heron review → done
