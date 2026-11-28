---
title: Split a leading emoji off each `priorities` entry as its glyph
status: done
labels:
  - epic:TASK-607
depends_on:
  - TASK-632
created: 2026-11-23
---

## Description

Part of TASK-607. Decided with the person on 2026-11-23: an entry in the `priorities` list (TASK-632, done) may start with an emoji, which is that priority's glyph. This ticket parses and validates it; `TASK-10081` shows it in `chitty list`. The default in `src/chitty/config.py` becomes `["⏫high", "➖medium", "", "⏬low"]`, matching `PRIORITY_GLYPHS` in `src/chitty/model.py`, which `chitty list` keeps using until `TASK-10081`. Update `test_default` in `tests/test_priorities_config.py` to the new default.

Parsing, in `src/chitty/config.py`: a pure function `split_priority(entry: str) -> tuple[str, str]` returns `(glyph, name)`. The glyph is the longest leading run of characters that are each either non-ASCII (`ord(c) > 0x7F`) and in Unicode category `So` or `Sk` (`unicodedata.category`), or U+FE0F or U+200D. ASCII `^` and `` ` `` are `Sk` but never part of a glyph. The name is the rest, with one optional space after a glyph removed. Examples:

- `⏫high` gives `("⏫", "high")`; `high` gives `("", "high")`.
- `🔥 urgent` gives `("🔥", "urgent")`; `👍🏽ok` gives `("👍🏽", "ok")`; `🏳️‍🌈pride` gives `("🏳️‍🌈", "pride")`; `🔥⬆️x` gives `("🔥⬆️", "x")`.
- `-1` gives `("", "-1")`; `^urgent` gives `("", "^urgent")`.

Validation, in the existing `_priorities` validator: the whitespace rule applies to the whole entry (` 🔥x` is refused), and all its rules (`""` exactly once, no repeats, no surrounding whitespace or line break) apply to the names after splitting (`🔥  x`, name ` x`, is refused with the existing whitespace message). An entry with a glyph but no name is refused: `priority '⬆️' has a glyph but no name`.

Everything else uses names only (`priority: high` in ticket files, `-p high`). Add `RepoConfig` properties `priority_names` (names in order, `""` kept in place) and `priority_glyphs` (name to glyph, `""` for none), and use `priority_names` at every current use of `config.priorities`: `src/chitty/store.py` (validation message and `choose`), `src/chitty/check.py` and `src/chitty/cli.py` (`ordered`).

Docs: in `docs/plan/config.md`, the `priorities` line shows the new default, and one sentence says a leading emoji is the glyph.

Tests, in a new `tests/test_priority_glyphs.py` (add an empty stub of `split_priority` first so the tests fail on assertions, not `ImportError`):

- `split_priority`: each example above; `⬆️` alone is refused through config validation with the message above.
- Property, with Hypothesis: for a glyph that is `""` or one to three values from `["⏫", "🔥", "👍🏽", "🏳️‍🌈", "⬆️"]` joined, a name of one or more characters from `string.ascii_lowercase + "^`-"`, and a separator of `""` or one space (only when the glyph is non-empty), `split_priority(glyph + sep + name) == (glyph, name)`.
- In a `RepoTestCase` repository whose config is `CONFIG` (`tests/support.py`) with `priorities = ["🔥now", "", "later"]` before its first table: `chitty add -p later` and `chitty add -p now` succeed, and `chitty list --json` lists the `now` ticket first.

Out of scope: showing the glyphs in `chitty list` (`TASK-10081`).

## Acceptance Criteria

- [x] The `split_priority`, property, validation and `chitty add`/`chitty list --json` tests in `tests/test_priority_glyphs.py` pass, and fail before the change (record both runs in a note)
- [x] Regression tests: the existing priority tests in `tests/test_cli.py` (for example `test_list_orders_and_displays_priority`) and `tests/test_priorities_config.py` pass, with `test_default` expecting the new default; `make check` passes

## Plan

Add failing parser, validation and CLI tests first, then implement glyph splitting and name-based configuration uses, update defaults and documentation, and run formatting and checks.

## Notes

Before implementation, pytest -q tests/test_priority_glyphs.py failed: parser examples and property, glyph-only validation, and CLI add all exposed the missing behavior (9 failed, 1 passed).

After implementation, pytest -q tests/test_priority_glyphs.py tests/test_priorities_config.py tests/test_cli.py passed (141 passed); make check passed (1332 passed).

Reviewed: implementation and complete diff checked.
1: pass - `.venv/bin/pytest -q tests/test_priority_glyphs.py tests/test_priorities_config.py tests/test_cli.py` passed (142 passed, 44 subtests). In a temporary merge-base worktree with the new tests and a no-op `split_priority` stub, `PYTHONPATH="$dir/src:$dir" <checkout>/.venv/bin/python -m pytest -q tests/test_priority_glyphs.py` failed (11 failed, 1 passed): examples, property, validation and CLI add exposed missing behavior.
2: pass - the same pytest command passed the existing priority regressions; `make check` passed (1368 passed, 740 subtests).

## Summary

Priority entries now split leading Unicode glyphs from names, validate both, and use names for selection, checking and ordering. Added parser, property, validation and CLI tests; display remains unchanged.

## History

- 2026-11-23T10:40:41Z witty-russet-gannet → backlog
- 2026-11-23T12:37:55Z witty-russet-gannet: changed title, description, notes
- 2026-11-23T12:54:58Z witty-russet-gannet: changed title, description, acceptance criteria
- 2026-11-23T12:54:58Z witty-russet-gannet backlog → planning
- 2026-11-23T12:57:12Z witty-russet-gannet: changed description, notes
- 2026-11-23T12:57:21Z witty-russet-gannet: changed description
- 2026-11-27T08:25:57Z chitty planning → to-plan
- 2026-11-27T10:11:15Z mellow-umber-urchin to-plan → planning
- 2026-11-27T10:12:23Z mellow-umber-urchin: replaced notes; changed description, acceptance criteria
- 2026-11-27T10:12:41Z mellow-umber-urchin planning → cold-read
- 2026-11-27T10:13:22Z mellow-umber-urchin: changed title, description, acceptance criteria
- 2026-11-27T10:13:22Z mellow-umber-urchin cold-read → planning
- 2026-11-27T10:13:59Z mellow-umber-urchin: changed description
- 2026-11-27T10:13:59Z mellow-umber-urchin planning → cold-read
- 2026-11-27T10:15:38Z mellow-umber-urchin: changed description, acceptance criteria
- 2026-11-27T10:15:38Z mellow-umber-urchin cold-read → planning
- 2026-11-27T10:15:55Z mellow-umber-urchin planning → todo
- 2026-11-27T10:16:54Z lively-yellow-jay todo → doing
- 2026-11-27T10:22:25Z lively-yellow-jay: wrote the plan
- 2026-11-27T10:23:14Z lively-yellow-jay: changed notes
- 2026-11-27T10:28:47Z lively-yellow-jay: changed notes, summary; ticked acceptance criteria
- 2026-11-27T10:33:51Z lively-yellow-jay doing → review
- 2026-11-27T23:04:32Z tidy-jade-eel: changed notes
- 2026-11-27T23:04:32Z tidy-jade-eel review → done
