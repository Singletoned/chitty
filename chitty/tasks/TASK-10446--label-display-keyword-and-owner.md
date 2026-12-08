---
title: 'Label display: `#keyword` and `@owner`'
status: done
labels:
  - epic:owner-labels
depends_on:
  - TASK-10445
created: 2026-12-08
moved_from: TASK-TJCR43
---

## Description

Show labels the way people type them (after the label input ticket): `#untestable` for a keyword, `@human` for an owner, and `key:value` unchanged for other pairs.

- Add a pure function `format_label(label) -> str` in `src/chitty/model.py`, the reverse of `parse_label`: `owner:name` gives `@name`, a label without `:` gives `#name`, any other label is returned unchanged. The input ticket's validation makes this reversible for every stored label.
- Use it, sorting after formatting and separating with spaces:
  - `chitty show` (`_format`, `cli.py:1238`): the `labels:` line shows every label formatted, owner included, for example `labels: #untestable @human epic:x`. The separate `owner:` line stays.
  - Plain `chitty list` (`_plain_row`, `cli.py:983`): the `labels:` field shows the formatted labels, owner included, for example `labels: #x @human epic:y`.
  - Terminal `chitty list`: in `label_summary` (`model.py:81`), labels without a glyph are shown through `format_label` (`#a #b`) instead of `[a,b]`. Glyphs are unchanged and owner labels stay hidden.
- Update the owner paragraph in `docs/plan/task-file.md`.

Out of scope: `--json` output and the web review page (`page.py`).

## Acceptance Criteria

- [x] A Hypothesis property test `tests/test_label_display.py::test_format_label_round_trip`: for any label list the `Frontmatter` validator accepts, `parse_label(format_label(label)) == label` for each label, and `chitty show` lists the formatted labels in sorted order of their formatted text.
- [x] `tests/test_label_display.py::test_label_display`: for a ticket labelled `x`, `a:b`, `epic:y`, `guide` and `owner:human`, `chitty show` prints `labels: #guide #x @human a:b epic:y`; plain `chitty list` prints `labels: #guide #x @human a:b epic:y`; and terminal `chitty list` (forced terminal width, as other list tests do) shows the `guide` glyph and `#x a:b`, but not `[` or `@human`.

## Plan

Expand the property strategy to cover every valid owner value, including whitespace-only values, add an explicit example, and rerun checks and tests.

## Notes

### 2026-12-08T11:25:04Z friendly-teal-gannet

Before the fix, pytest tests/test_label_display.py failed: show printed raw comma-separated labels and format_label did not exist. The first run also exposed a test TaskId constructor mistake, corrected before verification.

### 2026-12-08T11:29:08Z friendly-teal-gannet

The web review page also calls label_summary, so its compact label summary inherits the new formatting; no page-specific code was changed.

### 2026-12-08T11:39:37Z brisk-umber-dormouse

Review failed (tests): The round-trip property excludes valid stored owner labels.
1: fail - Include all owner values accepted by Frontmatter in the strategy: `Frontmatter(title="x", status="todo", created=date.today(), labels=["owner: "]).labels` returns `['owner: ']`, but `stored_labels` filters out whitespace-only owner values. Against the merge base, `pytest -q tests/test_label_display.py` failed with `AttributeError: ... no attribute 'format_label'`.
2: pass - `make test` passed; against the merge base, `pytest -q tests/test_label_display.py` failed because show printed raw comma-separated labels. `make check` also passed.

### 2026-12-08T12:05:44Z lively-coral-dormouse

Reviewed: make check and make test passed (1825 tests).
1: pass - The property covers valid label forms, including whitespace-only owners. In a detached merge-base worktree, `python -m pytest -q tests/test_label_display.py` failed with missing `format_label`.
2: pass - The display test passed in `make test`; on the merge base the same pytest command failed because show printed raw comma-separated labels.

## Summary

Formatted labels in show and list while preserving terminal glyphs and hidden owners. The round-trip property now includes whitespace-only owner values and an explicit example. make check and make test pass.

## History

- 2026-12-08T09:36:26Z sunny-quartz-dormouse → planning
- 2026-12-08T09:38:16Z sunny-quartz-dormouse planning → cold-read
- 2026-12-08T09:38:56Z sunny-quartz-dormouse: cold read
- 2026-12-08T09:38:58Z sunny-quartz-dormouse cold-read → planning
- 2026-12-08T09:39:21Z sunny-quartz-dormouse: changed description, acceptance criteria
- 2026-12-08T09:39:23Z sunny-quartz-dormouse planning → cold-read
- 2026-12-08T09:39:51Z sunny-quartz-dormouse: cold read
- 2026-12-08T09:39:54Z sunny-quartz-dormouse cold-read → planning
- 2026-12-08T09:40:04Z sunny-quartz-dormouse: changed acceptance criteria
- 2026-12-08T09:41:53Z sunny-quartz-dormouse planning → todo
- 2026-12-08T09:41:58Z sunny-quartz-dormouse: renumbered from TASK-TJCR43
- 2026-12-08T11:21:30Z friendly-teal-gannet todo → doing
- 2026-12-08T11:23:44Z friendly-teal-gannet: ran work with agent_command
- 2026-12-08T11:24:02Z friendly-teal-gannet: wrote the plan
- 2026-12-08T11:25:04Z friendly-teal-gannet: changed notes
- 2026-12-08T11:29:08Z friendly-teal-gannet: changed notes
- 2026-12-08T11:31:18Z friendly-teal-gannet: changed summary
- 2026-12-08T11:33:27Z friendly-teal-gannet: changed owner
- 2026-12-08T11:33:27Z friendly-teal-gannet doing → review
- 2026-12-08T11:36:38Z brisk-umber-dormouse: ran review with agent_command
- 2026-12-08T11:39:37Z brisk-umber-dormouse: changed acceptance criteria, notes
- 2026-12-08T11:39:37Z brisk-umber-dormouse review → doing
- 2026-12-08T11:54:28Z youthful-hazel-dormouse: ran work with agent_command
- 2026-12-08T11:54:46Z youthful-hazel-dormouse: wrote the plan
- 2026-12-08T11:57:13Z youthful-hazel-dormouse: changed summary
- 2026-12-08T11:59:18Z youthful-hazel-dormouse: changed owner
- 2026-12-08T11:59:18Z youthful-hazel-dormouse doing → review
- 2026-12-08T12:02:37Z lively-coral-dormouse: ran review with agent_command
- 2026-12-08T12:05:44Z lively-coral-dormouse: changed notes; ticked acceptance criteria
- 2026-12-08T12:05:44Z lively-coral-dormouse review → done
