---
title: Add `chitty edit --question TEXT` and `--answer N TEXT`
status: done
labels:
  - epic:TASK-621
depends_on:
  - TASK-629
created: 2026-11-23
---

## Description

Part of TASK-621. `## Questions` is parsed (`_parse_questions`, `Question(checked, text, answer)` and `Task.questions` in `src/chitty/model.py`), shown by `chitty show` and in `as_dict`. This ticket lets `chitty edit` add and answer questions. The `-file` variants and the MCP `edit` fields are TASK-10261.

`chitty edit ID --question TEXT` appends an open question. `--answer N TEXT` ticks question N and records TEXT as its answer. Both are repeatable; N counts from 1 in the list before the edit, as criterion numbers do.

Code:

- `src/chitty/model.py`: `Task.with_questions(add: Sequence[str], answers: Sequence[tuple[int, str]]) -> Task`, a pure method. Validate first, in this order (first failure wins), raising `TaskError` with these exact messages:
  - N outside 1..count: `--answer N: there are M questions`
  - the same N twice: `question N is given more than once to --answer`
  - question N already ticked or already has an answer: `question N is already answered`
  - text stripped, then empty or containing `\n` or `\r`: `question must not be empty`, `question must be a single line`, `answer must not be empty`, `answer must be a single line` (like `_criterion_text`)
- With nothing to add or answer, return `self`. Otherwise rebuild the whole section body and pass it to `with_section(QUESTIONS, body)`, which inserts a missing section in its `SECTION_ORDER` place. The body is each existing question in order as `- [x] text` or `- [ ] text` (an `[X]` becomes `[x]`; continuation lines are joined, as `Question.text` already holds them), followed by a blank line and `  answer` when it has an answer, then each added question as `- [ ] text`, items separated by one blank line.
- `src/chitty/store.py`: `Edit` gains `add_questions: Sequence[str] = ()` and `answers: Sequence[tuple[int, str]] = ()`. `Edit.apply` calls `with_questions` after `with_criteria`, passing every question and answer text through `escape_literal_asterisks` as criteria do. `Edit.is_empty` needs no change. `_history_action` adds `questions` to its `changes` list when either is set.
- `src/chitty/cli.py` `edit`: `--question` (multiple) and `--answer` (`type=(int, str)`, multiple, metavar `N TEXT`), like `--ac` and `--set-ac`. The docstring becomes "Criterion and question numbers refer to the list before this edit."

Tests, in `tests/test_questions_section.py`:

- `test_with_questions_property`: Hypothesis with `examples(50)`, reusing `question_bodies()` and `words`. Draw a body, zero to three new texts, and a subset of the unanswered items (`[ ]` with no answer) each with an answer text. Then `with_questions(...).questions` equals the old questions with each answered one replaced by `Question(True, text, answer)`, followed by `Question(False, text, None)` for each added text; and the Description section is unchanged.
- `test_with_questions_creates_section`: on `BASE + "## Acceptance Criteria\n\n- [ ] A\n\n## Plan\n\nP.\n"`, `with_questions(["Who?"], [])` renders with `"## Acceptance Criteria\n\n- [ ] A\n\n## Questions\n\n- [ ] Who?\n\n## Plan\n"` in it.
- `test_with_questions_refusals`: each message above, checked exactly, including "already answered" for both a `[x]` item with no answer and a `[ ]` item with an answer.
- `test_edit_question_and_answer` with the `cli` fixture: `cli.run("add", "T", "-d", "x")`, then `edit TASK-1 --question "Who owns it?"`, then `edit TASK-1 --answer 1 "The platform team."`; `show TASK-1 --json` then gives `questions` `[{"index": 1, "checked": True, "text": "Who owns it?", "answer": "The platform team."}]`. A second `--answer 1 "Again."` exits non-zero with `question 1 is already answered` in its output.

Each test fails before the change: `with_questions` does not exist and `--question` is an unknown option.

Out of scope: `--question-file`, `--answer-file` and MCP (TASK-10261); removing, editing or unticking questions; refusing these options in any status; `chitty list` markers (TASK-631).

## Acceptance Criteria

- [x] The four tests named in the Description pass in `tests/test_questions_section.py`, and each fails before the change; record the failures in a note
- [x] `make check` passes

## Plan

Add the four specified tests and verify each fails first; implement validated question updates in the model, wire store history and CLI options, then format, run checks and tests, and hand off for review.

## Notes

### 2026-12-03T11:00:23Z upbeat-ebony-vole

Before implementation, the four specified tests failed: the three model tests reported missing Task.with_questions, and the CLI test reported unknown --question (pytest: 4 failed).

### 2026-12-03T11:08:53Z sunny-zinc-jay

Reviewed:
1: pass - The four named tests pass with pytest; in a temporary merge-base worktree with the branch test file, the same pytest selection failed all four: three AttributeError failures for missing Task.with_questions and one unknown --question option.
2: pass - make check passed (ruff format, ruff check and pyright).

## Summary

Implemented repeatable question and answer editing with ordered validation, original-list numbering, history and CLI integration. The four requested tests failed before implementation and now pass; make check and make test pass.

## History

- 2026-11-23T10:40:15Z witty-russet-gannet → backlog
- 2026-12-01T16:41:56Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T22:52:36Z plan-loop: changed owner
- 2026-12-02T22:52:36Z plan-loop to-plan → planning
- 2026-12-02T22:54:56Z plan-loop: changed title, description, acceptance criteria
- 2026-12-02T22:54:56Z plan-loop planning → cold-read
- 2026-12-02T22:56:24Z plan-loop: changed description
- 2026-12-02T22:56:24Z plan-loop cold-read → to-approve
- 2026-12-03T10:42:43Z human: changed owner
- 2026-12-03T10:42:43Z human to-approve → todo
- 2026-12-03T10:57:36Z upbeat-ebony-vole todo → doing
- 2026-12-03T10:59:46Z upbeat-ebony-vole: wrote the plan
- 2026-12-03T11:00:23Z upbeat-ebony-vole: changed notes
- 2026-12-03T11:03:21Z upbeat-ebony-vole: changed summary
- 2026-12-03T11:05:19Z upbeat-ebony-vole doing → review
- 2026-12-03T11:08:53Z sunny-zinc-jay: changed notes; ticked acceptance criteria
- 2026-12-03T11:08:53Z sunny-zinc-jay review → done
