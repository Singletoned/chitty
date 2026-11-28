---
title: Show each priority glyph from `priorities` in `chitty list`
status: done
labels:
  - epic:TASK-607
depends_on:
  - TASK-633
created: 2026-11-27
moved_from: TASK-HWARM3
---

## Description

Part of TASK-607. `TASK-633` adds `split_priority` and `RepoConfig.priority_glyphs` (priority name to the glyph from its `priorities` entry, `""` for none) in `src/chitty/config.py`, and changes the default to `["⏫high", "➖medium", "", "⏬low"]`. This ticket makes `chitty list` use those glyphs instead of the fixed `PRIORITY_GLYPHS`.

- `src/chitty/cli.py` (`list`, the priority column): show `repo.config.priority_glyphs.get(fm.priority or "", "")`, so no priority, a name with no glyph and an unconfigured name all show an empty column.
- Remove `PRIORITY_GLYPHS` from `src/chitty/model.py` and its import in `cli.py`; keep `PRIORITIES` (`tests/ticket_strategies.py` uses it).
- `tests/test_list_glyphs.py`: drop the `PRIORITY_GLYPHS` import and check instead `split_priority(entry)[0]` for each entry of `RepoConfig.model_fields["priorities"].default` (keeping the skip for empty glyphs), so the default stays natively wide.
- `tests/test_priorities_config.py`, `test_custom_priorities_list_and_next`: the unconfigured `high` ticket (`TASK-5`) now shows no glyph, so assert that `⏫` is not in its line.

Test: add `test_list_shows_configured_glyphs` to `tests/test_priority_glyphs.py` (created by `TASK-633`). In a `RepoTestCase` repository whose config is `CONFIG` (`tests/support.py`) with `priorities = ["🔥now", "⬆️soon", "", "later"]` before its first table, list tickets added with `-p now`, `-p soon`, `-p later` and none, plus one written by hand with `priority: high` (unconfigured). The `now` line contains `🔥`, the `soon` line `⬆️`, and the other three lines contain neither, nor any of `⏫➖⏬`.

No property: a small fixed set of cases, listed above.

Out of scope: checking that user-configured glyphs are natively wide; a glyph wider than two columns may misalign the list.

## Acceptance Criteria

- [x] `test_list_shows_configured_glyphs` in `tests/test_priority_glyphs.py` passes, and fails before the change (record both runs in a note)
- [x] Regression tests: `test_list_orders_and_displays_priority` in `tests/test_cli.py`, `tests/test_list_glyphs.py` and `test_custom_priorities_list_and_next` in `tests/test_priorities_config.py` (changed as above) pass; `make check` passes

## Plan

Add the configured-glyph list test and confirm it fails, then use the config mapping in list, update existing glyph regressions, format and run checks.

## Notes

Before the fix, .venv/bin/pytest -q tests/test_priority_glyphs.py::GlyphPriorityCliTests::test_list_shows_configured_glyphs failed: TASK-1 lacked the configured fire glyph.

After the fix, the new configured-glyph test and the requested regression tests passed: 5 passed, 20 subtests passed. make check passed: 1392 tests and 747 subtests.

Reviewed: configured glyphs replace the fixed mapping; the requested tests pass.
1: pass - `.venv/bin/pytest -q tests/test_priority_glyphs.py::GlyphPriorityCliTests::test_list_shows_configured_glyphs` passed; in a merge-base worktree with the test patch applied, the same test failed with `AssertionError: '🔥' not found in 'TASK-1  📋 todo       now'`.
2: pass - `make check` passed (1392 tests, 747 subtests), including the requested regression tests.

## Summary

List now displays configured priority glyphs and leaves unset, glyphless and unconfigured priorities blank. Updated glyph regressions and CLI design notes; make check passes.

## History

- 2026-11-27T10:13:39Z mellow-umber-urchin → planning
- 2026-11-27T10:14:03Z mellow-umber-urchin planning → cold-read
- 2026-11-27T10:15:43Z mellow-umber-urchin: changed description, acceptance criteria
- 2026-11-27T10:15:43Z mellow-umber-urchin cold-read → planning
- 2026-11-27T10:16:01Z mellow-umber-urchin planning → todo
- 2026-11-27T10:16:25Z mellow-umber-urchin: renumbered from TASK-HWARM3
- 2026-11-28T01:12:10Z daring-ebony-adder todo → doing
- 2026-11-28T01:14:07Z daring-ebony-adder: wrote the plan
- 2026-11-28T01:14:31Z daring-ebony-adder: changed notes
- 2026-11-28T01:16:38Z daring-ebony-adder: changed notes, summary
- 2026-11-28T01:18:25Z daring-ebony-adder doing → review
- 2026-11-28T01:23:21Z friendly-pearl-heron: changed notes; ticked acceptance criteria
- 2026-11-28T01:23:21Z friendly-pearl-heron review → done
