---
title: Label short form `+name`
status: todo
labels:
  - epic:TASK-10513
priority: medium
created: 2026-12-17
moved_from: TASK-DFHCZG
---

## Description

Labels can be typed as `#name`, but an unquoted `#` starts a shell comment in bash and zsh, so `chitty list -l #bug` silently drops the filter. `+` is safe unquoted in both shells, and Taskwarrior and todo.txt already use `+name` for tags. Make `+name` the keyword short form (decided with the person, 2026-12-17).

- `parse_label` in `src/chitty/model.py` accepts `+name` as it accepts `#name`: both store `name`. `#name` stays accepted so existing scripts keep working.
- A name after `+`, `#` or `@` is valid when it is not empty and does not start with `+`, `#` or `@`. So `+`, `++x`, `+@x`, `#+x` and `@+x` are refused; today `#+x` and `@+x` are accepted.
- The `labels` validator in `Frontmatter` refuses a stored label, or the name in an `owner:` label, that starts with `+`, as it already does for `#` and `@`. This is an intended format change: no ticket in this repository has such a label, and a file that does fails loudly.
- `format_label` displays keywords as `+name` instead of `#name`. Everything that shows labels through it (`chitty list`, `chitty show`, the `chitty serve` page) follows.
- Update `docs/plan/task-file.md` (the `labels` row and the display rule), and any `#name` label example in the guides (`src/chitty/guide.md`, `src/chitty/roles/`) and `README.md`.

Out of scope: the `--owner` option, positional tokens (other tickets under `epic:TASK-10513`).

## Acceptance Criteria

- [ ] `tests/test_label_syntax.py::test_parse_label` (Hypothesis) extended: for any valid name, `parse_label("+" + name) == parse_label("#" + name) == name`; and `+`, `++x`, `+@x`, `#+x` and `@+x` raise.
- [ ] `tests/test_label_display.py`: the existing round-trip property also asserts `format_label(label) == "+" + label` for every keyword label (no `:`); a new test shows `chitty check` refuses a ticket file with stored label `+x`, and another with `owner:+x`.
- [ ] New test in `tests/test_label_syntax.py`: after `chitty add -l +x ...`, the ticket's stored labels are exactly `["x"]` and its `chitty list` line ends with the exact token `+x`; with a second ticket not labelled `x`, `chitty list -l +x` lists only the first.

## History

- 2026-12-17T10:42:02Z golden-white-urchin → planning
- 2026-12-17T10:42:17Z golden-white-urchin planning → cold-read
- 2026-12-17T10:42:59Z golden-white-urchin: cold read
- 2026-12-17T10:43:00Z golden-white-urchin cold-read → planning
- 2026-12-17T10:43:51Z golden-white-urchin: changed description, acceptance criteria
- 2026-12-17T10:44:00Z golden-white-urchin planning → cold-read
- 2026-12-17T10:44:34Z golden-white-urchin: cold read
- 2026-12-17T10:44:35Z golden-white-urchin cold-read → planning
- 2026-12-17T10:44:50Z golden-white-urchin: changed description, acceptance criteria
- 2026-12-17T10:44:51Z golden-white-urchin: changed acceptance criteria
- 2026-12-17T10:44:54Z golden-white-urchin planning → cold-read
- 2026-12-17T10:45:30Z golden-white-urchin: cold read
- 2026-12-17T10:45:31Z golden-white-urchin cold-read → planning
- 2026-12-17T10:45:37Z golden-white-urchin planning → todo
- 2026-12-17T10:45:44Z golden-white-urchin: renumbered from TASK-DFHCZG
