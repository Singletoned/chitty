---
title: Include `## Questions` in `as_dict` and check parsing with a property test
status: done
labels:
  - epic:TASK-621
depends_on:
  - TASK-629
  - TASK-10035
created: 2026-11-23
---

## Description

Part of TASK-621. TASK-629 parses `## Questions` into `Task.questions` (the format and the `Question` dataclass are described there). This ticket adds the questions to `Task.as_dict` in `src/chitty/model.py`, so `chitty show --json` and the MCP tools carry them, and checks parsing with a property test.

Code:

- `as_dict` adds `"questions": [{"index": n, "checked": ..., "text": ..., "answer": ...}]`, numbered from 1, as `acceptance_criteria` is; `answer` is `null` when there is none. It is an empty list when there is no section.

Tests, in `tests/test_questions_section.py` (created by TASK-629):

- Example: for the two-question example in TASK-629, `as_dict()["questions"]` is `[{"index": 1, "checked": True, "text": "Which database?", "answer": "Postgres, because we already run it."}, {"index": 2, "checked": False, "text": "Who owns the migration?", "answer": None}]`; for a ticket with no `## Questions` section it is `[]`.
- Property, with Hypothesis and `examples(50)` from `tests/__init__.py`: build Questions bodies from one to five items, each with a drawn tick (` `, `x`, `X`), text of one to three words of `string.ascii_letters` joined by single spaces (so no leading or trailing space), an optional continuation line, and an optional answer: one or two indented lines with no blank line between them, after the item (or its continuation line) and one or two blank lines. Continuation and answer lines use the same one-to-three-word generator as the question text. Items are separated by one or two blank lines, and the body may end with an optional blank line. The tick is drawn independently of whether an answer is drawn. Each indented line draws its indent from two spaces, four spaces and a tab. Then `parse` succeeds, `render()` is byte-identical, and `as_dict()["questions"]` has one entry per item, with `index` from 1 to n in order, `checked` `True` for `x` or `X` and `False` for a space, and the drawn text and answer (each as its lines, indent stripped, joined with single spaces; `answer` is `None` when none was drawn).
- Both tests fail before the change with `KeyError: 'questions'`. The baseline is `main` with TASK-629 landed (this ticket depends on it), where `parse` already accepts the section but `as_dict` has no `questions` key.

Out of scope: `chitty show` text output (TASK-C) and CLI and MCP options (TASK-630).

## Acceptance Criteria

- [x] The example and property tests in `tests/test_questions_section.py` pass, and each fails before the change with `KeyError: 'questions'`; record the failure messages in a note
- [x] `make check` passes

## Plan

Add example and generated round-trip serialization tests, verify both fail on the baseline, then serialize questions alongside criteria and run formatting and checks.

## Notes

Second cold read (2026-11-23): nothing serious. Its baseline point repeats one already settled (the Description names the baseline, and `depends_on: TASK-629` stops early starts); added the word generator for continuation and answer lines, an optional trailing blank line, and tick independence.

Baseline: test_as_dict and test_generated_questions both failed with KeyError: 'questions' before the serialization change.

Reviewed:
1: pass - Both tests pass in make check. Applied the test diff to a temporary merge-base worktree and ran pytest on test_as_dict and test_generated_questions with baseline src on PYTHONPATH; both failed with KeyError: 'questions'.
2: pass - make check: 1282 passed, 684 subtests passed; ruff and pyright passed.

## Summary

Added question serialization and example and property tests covering parsing and round trips. Both new tests failed with the expected KeyError before the change; make check passes.

## History

- 2026-11-23T19:43:19Z friendly-coral-badger → planning
- 2026-11-23T19:43:54Z friendly-coral-badger planning → cold-read
- 2026-11-23T19:44:56Z friendly-coral-badger: changed description
- 2026-11-23T19:44:56Z friendly-coral-badger cold-read → planning
- 2026-11-23T19:46:05Z friendly-coral-badger planning → cold-read
- 2026-11-23T19:47:03Z friendly-coral-badger: changed description, notes
- 2026-11-23T19:47:03Z friendly-coral-badger cold-read → planning
- 2026-11-23T19:47:07Z friendly-coral-badger planning → todo
- 2026-11-26T11:27:40Z brisk-bronze-adder: changed dependencies
- 2026-11-26T14:22:23Z youthful-yellow-wren todo → doing
- 2026-11-26T14:26:41Z youthful-yellow-wren: wrote the plan
- 2026-11-26T14:27:09Z youthful-yellow-wren: changed notes
- 2026-11-26T14:30:46Z youthful-yellow-wren: changed summary; ticked acceptance criteria
- 2026-11-26T14:34:21Z youthful-yellow-wren doing → review
- 2026-11-26T14:41:45Z vivid-amber-gannet: changed notes
- 2026-11-26T14:41:45Z vivid-amber-gannet review → done
