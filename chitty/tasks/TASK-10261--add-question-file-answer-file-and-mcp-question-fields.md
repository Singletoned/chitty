---
title: Add `--question-file`, `--answer-file` and MCP question fields
status: done
labels:
  - epic:TASK-621
depends_on:
  - TASK-630
created: 2026-12-02
moved_from: TASK-CJSBFN
---

## Description

Part of TASK-621. TASK-630 adds `chitty edit --question TEXT` and `--answer N TEXT`, backed by `Edit.add_questions` and `Edit.answers` in `src/chitty/store.py`. This ticket adds the file variants, so text with backticks or apostrophes can be passed safely, and the same fields on the MCP `edit` tool.

Code:

- `src/chitty/cli.py` `edit`: `--question-file` (`click.File(encoding="utf-8")`, multiple, one question per file, `-` for stdin) like `--ac-file`, and `--answer-file` (`type=(int, click.File(encoding="utf-8"))`, multiple, metavar `N FILE`). Concatenate rather than interleave: questions from `--question-file` follow those from `--question`, answers from `--answer-file` follow those from `--answer` (do not copy the `criteria_order` machinery). Extend `_check_stdin_files` with keyword arguments `question_files` and `answer_files` so stdin read by either option counts towards its "only one file option can read stdin" refusal; pass `answer_files` as the file of each `(N, file)` pair, since the pairs have no `.name`.
- `src/chitty/mcp.py` `edit`: `question: list[str] | None` and `answer: list[tuple[int, str]] | None`, passed to `Edit(add_questions=..., answers=...)`, as `ac` and `set_ac` are.

Tests:

- In `tests/test_questions_section.py`, `test_edit_question_and_answer_files` with the `cli` fixture: after `add T -d x`, write `` Is `make check` enough? `` to one file and `It's enough.` to another, run `edit TASK-1 --question-file <first>` then `edit TASK-1 --answer-file 1 <second>`; `show TASK-1 --json` gives `questions` ``[{"index": 1, "checked": True, "text": "Is `make check` enough?", "answer": "It's enough."}]``. Also `edit TASK-1 --question-file - --note-file -` exits non-zero with `only one file option can read stdin` in its output.
- In `tests/test_mcp.py`, `TestMcp.test_edit_adds_and_answers_question`: `call("edit", id="1", question=["Who?"])` then `call("edit", id="1", answer=[(1, "Me.")])` returns `questions` `[{"index": 1, "checked": True, "text": "Who?", "answer": "Me."}]`.

Each fails before the change: the options are unknown and the MCP tool rejects the fields.

Out of scope: anything in `with_questions` or `Edit` (TASK-630).

## Acceptance Criteria

- [x] The CLI file and MCP tests named in the Description pass, and each fails before the change; record the failures in a note
- [x] `make check` passes

## Plan

Add focused CLI and MCP tests and verify they fail first. Extend file option handling and stdin validation, expose question and answer fields through MCP, then format, run checks and tests, and hand off for review.

## Notes

### 2026-12-03T14:11:46Z sunny-dusky-kestrel

Decided: MCP test location -> module-level test_edit_adds_and_answers_question, because tests/test_mcp.py has no TestMcp class and uses module-level tests.

### 2026-12-03T14:12:09Z sunny-dusky-kestrel

Before implementation, both focused tests failed: the CLI rejected --question-file as unknown; MCP ignored question and returned nothing to change.

### 2026-12-03T14:20:40Z nimble-umber-gannet

Reviewed: implementation and complete diff checked.
1: pass - Focused CLI and MCP tests and ordering test pass (3 passed). Applied the test diff to a temporary merge-base worktree and ran the same pytest tests: both CLI tests failed with unknown --question-file; MCP failed with "nothing to change". Worktree removed.
2: pass - make check: ruff and pyright passed.

## Summary

Added repeatable question and answer file options, stdin conflict checks, and MCP question and answer fields. Focused tests failed before implementation and pass now; make check and make test pass.

## History

- 2026-12-02T22:54:34Z plan-loop → planning
- 2026-12-02T22:55:02Z plan-loop planning → cold-read
- 2026-12-02T22:56:03Z plan-loop: changed description
- 2026-12-02T22:56:33Z plan-loop cold-read → to-approve
- 2026-12-02T22:56:44Z plan-loop: renumbered from TASK-CJSBFN
- 2026-12-03T09:49:47Z human: changed owner
- 2026-12-03T09:49:47Z human to-approve → todo
- 2026-12-03T14:09:09Z sunny-dusky-kestrel todo → doing
- 2026-12-03T14:11:29Z sunny-dusky-kestrel: wrote the plan
- 2026-12-03T14:11:46Z sunny-dusky-kestrel: changed notes
- 2026-12-03T14:12:09Z sunny-dusky-kestrel: changed notes
- 2026-12-03T14:14:59Z sunny-dusky-kestrel: changed summary; ticked acceptance criteria
- 2026-12-03T14:16:55Z sunny-dusky-kestrel doing → review
- 2026-12-03T14:20:40Z nimble-umber-gannet: changed notes
- 2026-12-03T14:20:40Z nimble-umber-gannet review → done
- 2026-12-06T13:27:07Z plan-loop: changed description
