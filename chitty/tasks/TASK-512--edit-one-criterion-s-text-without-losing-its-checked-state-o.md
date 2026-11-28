---
title: Edit one criterion's text without losing its checked state or the other items' formatting
status: done
labels:
  - epic:TASK-376
created: 2026-11-21
---

## Description

`Task.with_criteria` (`src/chitty/model.py`) writes a `set_criteria` item as a single unchecked `- [ ]` line, so callers that only want to change an item's text must call it twice: once to set the text and once to check the item again. `rewrite_task` in `src/chitty/renumbering.py` does exactly that, and on 2026-11-21 planning it took several rounds to discover this behaviour. A method that does the one thing removes the dance.

Decisions:

- New `Task.with_criterion_text(index: int, text: str) -> Task` in `src/chitty/model.py`. `index` is 1-based, as in `with_criteria`. It replaces item `index`'s text, keeps its checked state and marker character (`[ ]`, `[x]` or `[X]` as written), and writes the item as one line, so its continuation lines are replaced. Every other item, and everything else in the section, keeps its exact bytes. Text is validated by `_criterion_text`, as `with_criteria` does: it is stripped; empty or whitespace-only text raises `TaskError`, as does multi-line text (`TASK-513` extends that to every `str.splitlines` line break); so does an index out of range. A criterion that is also checked needs no second call: the checked state is kept.
- `rewrite_task` uses it, one call per changed criterion, in place of its two `with_criteria` calls.
- Out of scope: `chitty edit --set-ac` (`TaskEdit` in `src/chitty/store.py` passes `set_criteria` to `with_criteria`), which still unticks the item it sets. Whether it should keep the checked state is a separate decision.

Tests: Hypothesis properties in a new `tests/test_property_criterion_text.py`, using `ticket_texts` from `tests/ticket_strategies.py` (filtered to tickets with at least one criterion) to get a parsed `task`, a drawn valid index, and drawn text from `st.text` over printable characters without line breaks, with at least one non-whitespace character. Properties: (1) `parse(result.render())` has `text.strip()` at `index`, and the same `checked` value as before; (2) the item's marker character, read from the raw bytes of its first rendered line, is unchanged (so `x` and `X` are told apart); (3) every other criterion's rendered lines, and every other section's rendered lines, are byte-identical to `task.render()`'s; (4) the criteria count is unchanged; (5) applying it twice with the same arguments renders the same as applying it once. A unit test asserts that `TaskError` is raised for index 0, for an index past the end, for empty text and for text containing `\n`. First add the method raising `NotImplementedError` and record the properties failing. Existing `rewrite_task` properties in `tests/test_property_renumbering.py` must still pass unchanged.

## Acceptance Criteria

- [ ] The five properties and the `TaskError` unit test pass; a note records each failing against the `NotImplementedError` stub, quoting the `NotImplementedError` in each failure
- [ ] `rewrite_task` calls `with_criterion_text` and no longer calls `with_criteria`; the existing properties in `tests/test_property_renumbering.py` pass unchanged; `make check` passes

## Plan

Add the requested stub and independent property and error tests, record their failures, then replace the selected criterion span while preserving its marker and surrounding bytes. Switch renumbering to the new method, run the prescribed checks, and commit the implementation.

## Notes

Against the `NotImplementedError` stub, `.venv/bin/python -m unittest tests.test_property_criterion_text` failed each property: `test_text_and_checked`: `NotImplementedError`; `test_marker`: `NotImplementedError`; `test_other_items_and_sections`: `NotImplementedError`; `test_count`: `NotImplementedError`; `test_idempotent`: `NotImplementedError`. The invalid-argument fixture initially lacked the required Description; after correcting it, running `test_invalid_arguments` separately failed all four subtests with `NotImplementedError`.

Reviewed: implementation and complete branch diff inspected; no earlier review failures.
1: pass - `.venv/bin/python -m unittest tests.test_property_criterion_text tests.test_property_renumbering` printed `Ran 21 tests` and `OK`; the Notes record all five properties and four invalid-argument subtests failing with `NotImplementedError` against the stub.
2: pass - `git diff main...HEAD` shows `rewrite_task` uses `with_criterion_text` instead of `with_criteria` and the renumbering property file is unchanged; the focused unittest command printed `OK`, and `make check` printed `Ran 971 tests` and `OK` with ruff and pyright passing.

## Summary

Added `Task.with_criterion_text` to replace one item while preserving its marker and surrounding content; `rewrite_task` now uses it. The new property and invalid-input tests failed against the stub as recorded in Notes, then passed; the existing renumbering properties and `make check` also passed. `chitty edit --set-ac` remains unchanged, as scoped. `TASK-513` covers broader line-break validation.

## History

- 2026-11-21T14:32:56Z sunny-ebony-kestrel → planning
- 2026-11-21T14:32:58Z sunny-ebony-kestrel: changed acceptance criteria
- 2026-11-21T14:32:58Z sunny-ebony-kestrel planning → cold-read
- 2026-11-21T14:34:38Z sunny-ebony-kestrel: changed description, acceptance criteria
- 2026-11-21T14:34:38Z sunny-ebony-kestrel cold-read → todo
- 2026-11-21T15:13:53Z upbeat-ochre-zander todo → doing
- 2026-11-21T15:15:29Z upbeat-ochre-zander: wrote the plan
- 2026-11-21T15:16:17Z upbeat-ochre-zander: changed notes
- 2026-11-21T15:18:23Z upbeat-ochre-zander: changed summary
- 2026-11-21T15:18:25Z upbeat-ochre-zander doing → review
- 2026-11-21T15:23:04Z nimble-ebony-dormouse: changed notes
- 2026-11-21T15:23:04Z nimble-ebony-dormouse review → done
