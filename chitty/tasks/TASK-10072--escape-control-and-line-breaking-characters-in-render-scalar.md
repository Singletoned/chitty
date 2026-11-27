---
title: Escape control and line-breaking characters in `render_scalar`
status: done
labels:
  - bug
created: 2026-11-27
---

## Description

`Frontmatter` (`src/chitty/model.py`) validates `title`, `owner`, and each item in `labels` with `_check_single_line`, which accepts any non-blank string without `\n`. `render_scalar` (called by `_render_field` for `new_task` and `Task.with_field`) fails to round-trip several characters that `_check_single_line` accepts:

1. `json.dumps(value, ensure_ascii=False)` leaves DEL (`\x7f`), C1 controls (`\x80`–`\x9f`, including NEL `\x85`), Unicode line/paragraph separators (`\u2028`, `\u2029`), and non-characters (`\ufffe`, `\uffff`) unescaped. PyYAML rejects `\x7f`, `\x80`–`\x84`, `\x86`–`\x9f`, `\ufffe`, and `\uffff`, and `parse` splits rendered frontmatter lines on `\x85`, `\u2028`, and `\u2029` (via `splitlines(keepends=True)`).
2. The single-quote branch (`if '"' in value and "'" not in value: return f"'{value}'"`) emits raw control and line-breaking characters (`\x00`–`\x1f` including `\r`, `\x7f`–`\x9f`, `\u2028`, `\u2029`, `\ufffe`, `\uffff`), which YAML single-quoted scalars cannot escape and which fail `parse`.

Change `render_scalar` in `src/chitty/model.py`:

- Never take the plain or single-quoted branch when `value` contains any character in `\x00`–`\x1f`, `\x7f`–`\x9f`, `\u2028`, `\u2029`, `\ufffe`, or `\uffff`.
- In the double-quoted (`json.dumps(value, ensure_ascii=False)`) branch, escape any remaining character from `\x7f`–`\x9f`, `\u2028`, `\u2029`, `\ufffe`, `\uffff` using valid YAML double-quoted escapes (such as `\uXXXX`) so rendered frontmatter stays single-line and valid YAML.
- Keep existing behaviour for all other strings: plain scalars stay plain, `'"quoted" title'` stays single-quoted, printable non-ASCII characters (such as emojis) stay unescaped in double-quoted output, and `"\n"` still raises `TaskError`.

Tests in `tests/test_model.py`:

- Widen `SINGLE_LINE` to drop the `str.isprintable` restriction (any non-blank string without `\n`, excluding surrogates via `st.text()`), and pass `unique=True` to `st.lists(SINGLE_LINE, ...)` for `labels` in `TestFrontmatterLoaders.test_rendered_frontmatter_matches_safe_loader`.
- Assert in that Hypothesis property test that `parse(task.render())` round-trips `title`, `owner`, and `labels` identically alongside loader equivalence (`model._StringLoader` vs `ReferenceStringLoader`), with explicit examples covering `\x7f`, `\x85`, `\u2028`, `\u2029`, `\ufffe`, `\uffff`, and `"` combined with `\r`, `\x00`, `\x0b`, `\x7f`, and `\x85` so the fixed `check` tier exercises every failure mode.

Suggestions (`src/chitty/inbox.py`): once `render_scalar` accepts these characters, `suggest` accepts titles such as `0\x85`, but it writes the suggestion frontmatter with `yaml.safe_dump`, whose emitter folds `\x85`, `\u2028` and `\u2029` inside single quotes, so `pull` reads `0\x85` back as `0 ` and fails on `0\u2028\x85`. Make `suggest` write each frontmatter line as `f"{key}: {render_scalar(value)}"` instead of `yaml.safe_dump` (so `created` is now written quoted, which `_read_suggestion` already reads back as a string); `_read_suggestion` and its `yaml` import stay as they are (a rendered line holds no raw line breaks).

The `render_scalar` change and model tests are already committed on branch `task-10072` (`7cdab06d`); keep them.

Out of scope: changing `_check_single_line` to reject control characters, unpaired surrogates, Markdown body sections, and external formatters (`tests/test_formatters.py`).

## Acceptance Criteria

- [x] `tests/test_model.py` widens `SINGLE_LINE` beyond `str.isprintable` (with unique `labels`) and checks both `parse(task.render())` round-trip and loader equivalence in `TestFrontmatterLoaders.test_rendered_frontmatter_matches_safe_loader` (including explicit examples for `\x7f`, `\x85`, `\u2028`, `\u2029`, `\ufffe`, `\uffff`, and `"` combined with `\r`, `\x00`, `\x0b`, `\x7f`, `\x85`); the updated test fails before the `render_scalar` change and passes after it
- [x] `TestInboxProperties.test_accepted_suggestion_pulls_with_the_same_title_and_description` in `tests/test_property_inbox.py` gains explicit `@example`s with titles `0\x85` and `0\u2028\x85`; it fails with the `render_scalar` change alone and passes once `suggest` uses `render_scalar`
- [x] Regression tests: `TestFieldEdits.test_quoting` (including checking printable non-ASCII such as `"yes 🎉"` stays unescaped in double-quoted output), `TestFieldEdits.test_quoted_values_round_trip`, and `make check` pass

## Plan

Keep the committed scalar fix and model tests; add explicit inbox regression examples and confirm they fail, render suggestion frontmatter using render_scalar, then format, check and hand off for review.

## Notes

Check failed before this session: check exited with status 2; output in `.chitty/check.log`

Inbox regression test failed before the fix: 0 followed by NEL pulled as 0 and a space; 0 followed by line separator and NEL raised TaskError during pull.

Reviewed: complete diff inspected; checks pass.
1: pass - model property passes in make check; in a temporary merge-base worktree with test changes, PYTHONPATH=src python -m pytest tests/test_model.py::TestFrontmatterLoaders::test_rendered_frontmatter_matches_safe_loader -q failed on raw DEL and CR.
2: pass - inbox property passes in make check; with only the scalar fix and test changes in the temporary merge-base worktree, PYTHONPATH=src python -m pytest tests/test_property_inbox.py::TestInboxProperties::test_accepted_suggestion_pulls_with_the_same_title_and_description -q failed with title mismatch for NEL and TaskError for separator plus NEL.
3: pass - make check passed, including both named regression tests; 1359 tests passed.

## Summary

Kept the committed scalar escaping and model property tests; suggestion frontmatter now uses the same scalar renderer. Both explicit inbox regressions failed before the fix and pass afterward. Targeted model regressions and make check pass (1359 tests).

## History

- 2026-11-27T08:49:10Z mellow-amber-wren → backlog
- 2026-11-27T08:49:11Z mellow-amber-wren: changed notes
- 2026-11-27T10:37:09Z eager-bronze-dormouse backlog → planning
- 2026-11-27T10:43:28Z eager-bronze-dormouse: changed title, labels, description, acceptance criteria
- 2026-11-27T10:43:28Z eager-bronze-dormouse planning → cold-read
- 2026-11-27T10:48:34Z eager-bronze-dormouse: replaced notes; changed description, acceptance criteria
- 2026-11-27T10:48:34Z eager-bronze-dormouse cold-read → planning
- 2026-11-27T10:48:50Z eager-bronze-dormouse planning → todo
- 2026-11-27T11:58:20Z mellow-teal-wren todo → doing
- 2026-11-27T12:01:56Z mellow-teal-wren: wrote the plan
- 2026-11-27T12:02:25Z mellow-teal-wren: changed notes
- 2026-11-27T12:08:13Z mellow-teal-wren: changed owner, notes
- 2026-11-27T12:08:13Z mellow-teal-wren doing → to-plan
- 2026-11-27T12:35:14Z youthful-ebony-adder to-plan → planning
- 2026-11-27T12:36:01Z youthful-ebony-adder: replaced notes; changed description, acceptance criteria; wrote the plan
- 2026-11-27T12:36:01Z youthful-ebony-adder planning → cold-read
- 2026-11-27T12:39:31Z youthful-ebony-adder: changed description, acceptance criteria
- 2026-11-27T12:39:48Z youthful-ebony-adder: changed acceptance criteria
- 2026-11-27T12:40:18Z youthful-ebony-adder: changed acceptance criteria
- 2026-11-27T12:40:43Z youthful-ebony-adder: changed acceptance criteria
- 2026-11-27T12:41:03Z youthful-ebony-adder cold-read → todo
- 2026-11-27T13:34:09Z brisk-teal-otter todo → doing
- 2026-11-27T13:37:46Z brisk-teal-otter: changed notes
- 2026-11-27T13:38:06Z brisk-teal-otter: wrote the plan
- 2026-11-27T13:38:17Z brisk-teal-otter: changed notes
- 2026-11-27T13:41:10Z brisk-teal-otter: changed summary
- 2026-11-27T13:44:40Z brisk-teal-otter doing → review
- 2026-11-27T14:05:19Z brisk-fawn-puffin: changed notes; ticked acceptance criteria
- 2026-11-27T14:05:19Z brisk-fawn-puffin review → done
