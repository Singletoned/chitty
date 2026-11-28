---
title: Type section names as a `Literal`, so pyright rejects a wrong one
status: done
labels:
  - epic:TASK-376
created: 2026-11-21
---

## Description

On 2026-11-21 a planner wrote a property using invented section names, which `parse` rejects as `unknown section`. `Task.section(name: str)` and `Task.with_section(name: str, text: str)` (`src/chitty/model.py`) accept any string, so nothing flagged it.

Decisions:

- In `src/chitty/model.py`, add `SectionName = Literal["Description", "Acceptance Criteria", "Plan", "Notes", "Summary", "History"]`. Annotate `DESCRIPTION`, `ACCEPTANCE_CRITERIA`, `PLAN`, `NOTES`, `SUMMARY` and `HISTORY` as `Final[SectionName]`, and `SECTION_ORDER` as `tuple[SectionName, ...]`.
- `Task.section` and `Task.with_section` take `name: SectionName`. Their runtime checks stay as they are.
- Run `.venv/bin/pyright` and fix every error the change causes; do not rely on a list. Sites found on 2026-11-21 include the parser's `name not in SECTION_ORDER` check on heading text (the main place for `section_name`), the private `model.py` helpers that take `name: str` (`_section_index`, `_verify_section_edit` and the one using `SECTION_ORDER.index(name)`), `MARKDOWN_FIELDS` in `src/chitty/check.py` (annotate it `tuple[SectionName, ...]`), and callers in `cli.py`, `import_backlog.py` and `inbox.py`. Callers that pass a name only known at run time either pass one of the constants, or iterate `SECTION_ORDER` or another tuple typed `tuple[SectionName, ...]`. Where a name truly comes from outside (user input or a file), convert it with a new `section_name(text: str) -> SectionName` in `model.py`, which raises `TaskError("unknown section: <text>")` for anything else, including names that differ only by case or surrounding whitespace (`"notes"`, `"Notes "`). Do not use `cast`.
- No behaviour change.

Tests: a new `tests/test_section_name_types.py`. One test writes a small Python file in a temporary directory under the repository root (and removes it), so pyright applies the project's `[tool.pyright]` settings and `.venv`, that imports `chitty.model` and calls `parse(...).with_section("Bogus", "x")`, runs `.venv/bin/pyright` on it (`subprocess.run`, `cwd` the repository root, so the project configuration applies), and asserts a non-zero exit with `"Bogus"` in the output. A second test does the same with `"Notes"` and asserts exit 0. A third checks that `section_name` returns each name in `SECTION_ORDER` unchanged and raises `TaskError` for `"Bogus"`, `"notes"` and `"Notes "`. A fourth asserts `set(typing.get_args(SectionName)) == set(SECTION_ORDER)`, so the two cannot drift apart. Before the change, the first test fails, because pyright accepts any `str` (record this in a note).

## Acceptance Criteria

- [x] The `"Bogus"` pyright test fails before the change and passes after (recorded in a note); the `"Notes"` test and the `section_name` test pass
- [x] `.venv/bin/pyright` reports 0 errors; `Task.section` and `Task.with_section` take `name: SectionName`; no `cast` is added; the `get_args` sync test passes; `make check` passes

## Plan

Add the specified pyright regression tests and demonstrate the invalid literal is accepted before the change. Introduce the section literal type and strict conversion at the parser boundary while preserving existing parse diagnostics, propagate typed names through helpers and callers, then run formatting, Chitty repair and the full checks before handoff.

## Notes

Before implementation, `.venv/bin/python -m unittest tests.test_section_name_types.SectionNameTypesTest.test_bogus_literal_is_rejected` failed as expected: pyright returned 0 errors for `"Bogus"`.

Reviewed:
1: pass - The earlier Notes record the bogus literal test failing before implementation because pyright returned 0 errors; `.venv/bin/python -m unittest tests.test_section_name_types -v` now reports all four tests OK, including Bogus, Notes and exact validation.
2: pass - `.venv/bin/pyright` reports 0 errors; the type sync test reports OK; `make check` reports 965 tests OK and 0 pyright errors. Diff inspection confirms both signatures use `SectionName` and no cast was added.

## Summary

Added typed section names, exact external-name validation and typed parser/import paths without changing parsing diagnostics. Added pyright literal, validation and type/order synchronization tests; the invalid literal test failed before the implementation as recorded in Notes. `make check` passed (965 tests, pyright 0 errors). No follow-ups.

## History

- 2026-11-21T14:32:29Z sunny-ebony-kestrel → planning
- 2026-11-21T14:32:31Z sunny-ebony-kestrel: changed acceptance criteria
- 2026-11-21T14:32:31Z sunny-ebony-kestrel planning → cold-read
- 2026-11-21T14:34:36Z sunny-ebony-kestrel: changed description, acceptance criteria
- 2026-11-21T14:34:36Z sunny-ebony-kestrel cold-read → todo
- 2026-11-21T14:37:03Z open-teal-badger todo → doing
- 2026-11-21T14:38:38Z open-teal-badger: wrote the plan
- 2026-11-21T14:38:53Z open-teal-badger: changed notes
- 2026-11-21T14:41:20Z open-teal-badger: changed summary; ticked acceptance criteria
- 2026-11-21T14:41:22Z open-teal-badger doing → review
- 2026-11-21T14:45:25Z rosy-maroon-quail: changed notes
- 2026-11-21T14:45:25Z rosy-maroon-quail review → done
