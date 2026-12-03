---
title: Mark open questions in `chitty list`
status: done
labels:
  - epic:TASK-621
depends_on:
  - TASK-630
created: 2026-11-23
---

## Description

Part of TASK-621. `chitty list` shows which tickets have open questions, so a person can see what is waiting on them. A question is open when it is neither ticked nor answered (`not q.checked and q.answer is None`, matching TASK-630's "already answered" rule). `Task.questions` and `Question` are in `src/chitty/model.py`; `chitty edit --question`/`--answer` come from TASK-630.

Code:

- `src/chitty/model.py`: add a `Task.open_questions` property returning the open questions as a tuple. Change `label_summary(labels)` to `label_summary(labels, *, open_questions: bool)`. It shows `❓` (the existing `question` label glyph in `LABEL_GLYPHS`) when the `question` label is present or `open_questions` is true, once, at its `LABEL_GLYPHS` position (last of the label glyphs, so before `🧩`); everything else is unchanged.
- `src/chitty/cli.py` `list_`, terminal rows: pass `open_questions=bool(stored.task.open_questions)`, and show the label text when there are labels or open questions (today it is shown only when `fm.labels` is not empty).
- `src/chitty/cli.py` `plain_list` (output when not a terminal, which agents read): add the field `1 open question` or `N open questions` after `blocking` and before `labels:`; nothing when there are none.

`chitty list --json` needs no change: each item already holds the full `questions` list from `Task.as_dict`.

Tests (no property test for the CLI rows: the output is a fixed format over a count, and question parsing is already property-tested in `tests/test_questions_section.py`):

- Update `tests/test_list_glyphs.py::test_label_summary` (Hypothesis) to also draw `open_questions` as a boolean: `❓` appears exactly once when the `question` label is drawn or `open_questions` is true, and not otherwise; the rest of the expected text is built as now.
- New `tests/test_list_questions.py::test_list_marks_open_questions`, a pytest function with the `cli` fixture (its terminal is 100 columns wide): add `A` (TASK-1) and `B` (TASK-2) with `-d x`; `edit TASK-1 --question "Who?" --question "When?"`. Then `list` gives a TASK-1 line ending `❓` and a TASK-2 line without `❓`. With `chitty.cli._terminal_columns` patched to return `None`, `list` contains `TASK-1 A | 2 open questions` and the line `TASK-2 B`. After `edit TASK-1 --answer 1 "Me."`, plain `list` contains `TASK-1 A | 1 open question`; after `edit TASK-1 --answer 2 "Now."`, the TASK-1 line is `TASK-1 A` and the terminal line has no `❓`.

Out of scope: a filter option such as `--questions` (`--json` holds the questions, and `--search` cannot tell open from answered); counting open questions in `--needs-human`; removing or renaming the `question` label.

## Acceptance Criteria

- [x] The two tests named in the Description pass, and each fails before the change; record the failures in a note
- [x] `make check` passes

## Plan

Add failing glyph and CLI tests first, record their baseline failures, then derive open questions in the model and display them in terminal and plain list output. Run formatting, checks and tests, commit, and hand off for review.

## Notes

### 2026-12-03T11:14:33Z upbeat-jade-eel

Before implementation, both requested tests failed: test_label_summary raised TypeError for the missing open_questions keyword; test_list_marks_open_questions found TASK-1 terminal output lacked the question glyph.

### 2026-12-03T11:22:43Z youthful-white-marten

Reviewed: Open-question markers and counts match the requested behavior.
1: pass - Both named tests pass with `uv run pytest tests/test_list_glyphs.py::test_label_summary tests/test_list_questions.py::test_list_marks_open_questions -q` (2 passed). Applied the test diff to merge base `1e46f6e06` in a temporary worktree and ran the same command: glyph test failed with unexpected `open_questions` keyword; list test failed because `TASK-1  📋 todo   A` did not end in `❓`.
2: pass - `make check` passed (ruff and pyright).

## Summary

List now marks open questions in terminal rows and counts them in plain output; JSON is unchanged. Both requested tests failed before implementation and pass afterward. make check and make test pass.

## History

- 2026-11-23T10:40:17Z witty-russet-gannet → backlog
- 2026-12-01T16:41:59Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T23:17:09Z plan-loop: changed owner
- 2026-12-02T23:17:09Z plan-loop to-plan → planning
- 2026-12-02T23:18:08Z plan-loop: changed title, description
- 2026-12-02T23:18:15Z plan-loop: changed acceptance criteria
- 2026-12-02T23:18:15Z plan-loop planning → cold-read
- 2026-12-02T23:18:55Z plan-loop: changed description
- 2026-12-02T23:18:55Z plan-loop cold-read → planning
- 2026-12-02T23:18:58Z plan-loop planning → to-approve
- 2026-12-03T10:41:36Z human: changed owner
- 2026-12-03T10:41:36Z human to-approve → todo
- 2026-12-03T11:11:59Z upbeat-jade-eel todo → doing
- 2026-12-03T11:14:07Z upbeat-jade-eel: wrote the plan
- 2026-12-03T11:14:33Z upbeat-jade-eel: changed notes
- 2026-12-03T11:17:01Z upbeat-jade-eel: changed summary
- 2026-12-03T11:18:56Z upbeat-jade-eel doing → review
- 2026-12-03T11:22:43Z youthful-white-marten: changed notes; ticked acceptance criteria
- 2026-12-03T11:22:43Z youthful-white-marten review → done
