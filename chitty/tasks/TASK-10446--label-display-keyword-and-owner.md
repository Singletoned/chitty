---
title: 'Label display: `#keyword` and `@owner`'
status: todo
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

- [ ] A Hypothesis property test `tests/test_label_display.py::test_format_label_round_trip`: for any label list the `Frontmatter` validator accepts, `parse_label(format_label(label)) == label` for each label, and `chitty show` lists the formatted labels in sorted order of their formatted text.
- [ ] `tests/test_label_display.py::test_label_display`: for a ticket labelled `x`, `a:b`, `epic:y`, `guide` and `owner:human`, `chitty show` prints `labels: #guide #x @human a:b epic:y`; plain `chitty list` prints `labels: #guide #x @human a:b epic:y`; and terminal `chitty list` (forced terminal width, as other list tests do) shows the `guide` glyph and `#x a:b`, but not `[` or `@human`.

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
