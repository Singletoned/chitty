---
title: Say which number `renumber` passed over and why
status: done
created: 2026-11-28
---

## Description

`plan_renumbering` (`src/chitty/renumbering.py`) never gives out a number that any ticket text already mentions: `Repo._plan_provisional_renumbering` (`src/chitty/store.py`) collects these into `avoid`. That is deliberate, but silent. In sump the highest ticket was `TASK-31`; an agent had already written "TASK-32" into another ticket, guessing the next ID, so `chitty renumber` gave `TASK-33` and the agent was confused.

Change:

- New pure function `passed_over(used, avoid, mapping) -> dict[str, list[int]]` in `src/chitty/renumbering.py`, with the per-prefix `used` and `avoid` shapes of `plan_renumbering`: for each prefix of `mapping`'s new IDs, the numbers in `avoid` above `max(used.get(prefix, set()), default=0)` and below that prefix's highest new number, sorted.
- `_plan_provisional_renumbering` records which tickets mention each avoided number in the same loop that builds `avoid` (owner from `ids.parse_filename(path.name)`), and returns it as a fourth value. Update its unpacking callers: `_renumber_candidates` in `src/chitty/store.py` and the calls in `tests/test_provisional_link_guard.py`.
- `ProvisionalRenumbering` gains `passed_over: tuple[str, ...]`, one message per number: `<prefix>-<n>: mentioned in <id>, <id>`, using each mentioning ticket's ID after this renumbering, sorted and without repeats.
- Bare `chitty renumber` and `chitty renumber <path>` print `passed over <message>` on stderr for each. `--json` output and `chitty land` are unchanged.

## Acceptance Criteria

- [x] Property in `tests/test_property_renumbering.py` (Hypothesis), drawing per-prefix `used`, `avoid` and provisional IDs (including empty `used`): with `mapping = plan_renumbering(...)`, for each prefix every number from `max(used.get(prefix, set()), default=0) + 1` up to its highest new number is either a new number in `mapping` or in `passed_over(...)[prefix]`, never both, and `passed_over` lists no number outside that range.
- [x] In `tests/test_renumber_provisional.py`, on `main`: `TASK-1` (status `todo`, description mentions `TASK-2`) and one provisional ticket with status `todo`. Bare `chitty renumber` gives the provisional ticket `TASK-3` and stderr has `passed over TASK-2: mentioned in TASK-1`.

## Plan

Add a pure skipped-number calculation and property coverage; collect mention owners during planning, report their post-renumber IDs on CLI stderr, and cover the end-to-end case and existing callers. Verify regression tests before the fix, then format and run checks.

## Notes

Regression confirmed: the CLI test failed before the fix because stderr was empty; it passes with the implementation.

Reviewed: make check passed (1431 tests).
1: pass - Hypothesis partition property passes; in a merge-base worktree with the new test and a deliberately empty passed_over implementation, pytest failed with missing number 1 for used={} and avoid={'A': {1}}.
2: pass - CLI test passes; running the new test on the merge base failed because stderr was empty instead of the passed-over message. Both base checks used pytest on the named test methods with PYTHONPATH pointing to the worktree src.

## Summary

Renumber reports avoided numbers and their mentioning tickets on stderr, including post-renumber IDs; JSON and land remain unchanged. Added allocation property and CLI regression coverage. make check passed.

## History

- 2026-11-28T13:02:08Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:08Z mellow-pearl-adder: changed notes
- 2026-11-28T19:43:20Z mellow-pearl-adder backlog → planning
- 2026-11-28T19:43:21Z mellow-pearl-adder: replaced notes; changed title, description
- 2026-11-28T19:43:23Z mellow-pearl-adder: changed acceptance criteria
- 2026-11-28T19:43:23Z mellow-pearl-adder planning → cold-read
- 2026-11-28T19:43:34Z mellow-pearl-adder: changed acceptance criteria
- 2026-11-28T19:45:02Z mellow-pearl-adder cold-read → planning
- 2026-11-28T19:45:04Z mellow-pearl-adder: changed description, acceptance criteria
- 2026-11-28T19:45:04Z mellow-pearl-adder planning → todo
- 2026-11-28T22:57:22Z rosy-teal-badger todo → doing
- 2026-11-28T22:59:32Z rosy-teal-badger: wrote the plan
- 2026-11-28T23:03:28Z rosy-teal-badger: changed notes, summary
- 2026-11-28T23:05:23Z rosy-teal-badger doing → review
- 2026-11-28T23:10:50Z quick-ochre-zander: changed notes; ticked acceptance criteria
- 2026-11-28T23:10:50Z quick-ochre-zander review → done
