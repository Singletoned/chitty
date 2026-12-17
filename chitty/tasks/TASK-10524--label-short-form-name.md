---
title: Label short form `+name`
status: done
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

- [x] `tests/test_label_syntax.py::test_parse_label` (Hypothesis) extended: for any valid name, `parse_label("+" + name) == parse_label("#" + name) == name`; and `+`, `++x`, `+@x`, `#+x` and `@+x` raise.
- [x] `tests/test_label_display.py`: the existing round-trip property also asserts `format_label(label) == "+" + label` for every keyword label (no `:`); a new test shows `chitty check` refuses a ticket file with stored label `+x`, and another with `owner:+x`.
- [x] New test in `tests/test_label_syntax.py`: after `chitty add -l +x ...`, the ticket's stored labels are exactly `["x"]` and its `chitty list` line ends with the exact token `+x`; with a second ticket not labelled `x`, `chitty list -l +x` lists only the first.

## Plan

Extend label parsing and validation, add property and CLI regression tests first, then switch display and update user-facing examples and documentation.

## Notes

### 2026-12-17T10:59:41Z able-yellow-kestrel

Before the fix, the focused label tests failed on parsing, display, CLI filtering and both invalid stored labels (11 failures, 2 passes).

### 2026-12-17T11:14:46Z upbeat-white-jay

Reviewed: make check and make test passed (2038 tests). Applied the branch's two label test diffs to a detached merge-base worktree and ran uv run pytest -q on the five relevant test functions; all 10 cases failed on the old implementation.
1: pass - test_parse_label and all five invalid-prefix cases pass on the branch; on base, +0 parsed as +0 and the invalid inputs did not raise.
2: pass - round-trip and both check-rejection cases pass on the branch; on base, format_label returned #0 and check exited 0 for both stored prefixes.
3: pass - test_plus_label_cli passes on the branch; on base it failed because stored labels were ['+x'] rather than ['x'].

## Summary

Keyword labels accept and display +name while retaining #name input compatibility; stored + prefixes are rejected. Added property, validation and CLI coverage. make check and make test pass (2038 tests).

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
- 2026-12-17T10:56:30Z able-yellow-kestrel todo → doing
- 2026-12-17T10:59:06Z able-yellow-kestrel: ran work with agent_command
- 2026-12-17T10:59:15Z able-yellow-kestrel: wrote the plan
- 2026-12-17T10:59:41Z able-yellow-kestrel: changed notes
- 2026-12-17T11:07:57Z able-yellow-kestrel: changed owner, summary
- 2026-12-17T11:07:57Z able-yellow-kestrel doing → review
- 2026-12-17T11:11:27Z upbeat-white-jay: ran review with agent_command
- 2026-12-17T11:14:46Z upbeat-white-jay: changed notes; ticked acceptance criteria
- 2026-12-17T11:14:46Z upbeat-white-jay review → done
