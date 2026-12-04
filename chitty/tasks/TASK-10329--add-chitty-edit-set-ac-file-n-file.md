---
title: Add `chitty edit --set-ac-file N FILE`
status: done
created: 2026-12-04
---

## Description

`chitty edit` can replace criterion N with `--set-ac N TEXT`, but has no file form. The planning guide says to pass text with backticks or apostrophes through a file option, so today a planner must use `--rm-ac N --ac-file F`. That moves the criterion to the end and renumbers the rest.

Add `--set-ac-file N FILE` to `chitty edit` in `src/chitty/cli.py`, copying `--answer-file`: type `(int, click.File(encoding="utf-8"))`, `multiple=True`, `metavar="N FILE"`, `'-'` reads stdin. Its pairs join the `--set-ac` pairs in `set_criteria`, keyed by N (it does not go through `_ordered_criteria`), so `store.py` does not change and it inherits every `--set-ac` rule: range and duplicate checks, the clash with `--rm-ac N`, and the refusal while in review. Count it in `_check_stdin_files`, so it cannot read stdin alongside another file option.

Out of scope: MCP (`set_ac` there already takes any text), other options.

## Acceptance Criteria

- [x] A test in `tests/test_cli.py` using Hypothesis: for a ticket with several criteria and any criterion text (including backticks, apostrophes and quotes), `chitty edit <ID> --set-ac-file N -` with that text on stdin makes criterion N that text and leaves every other criterion's text and position unchanged.
- [x] A test in `tests/test_cli.py`: `--set-ac-file 1 -` together with `--note-file -` fails with the "only one file option can read stdin" error naming both options, and the ticket file is unchanged.

## Plan

Expand the criterion replacement property test to cover valid Unicode text, retain punctuation coverage, and run formatting, checks and tests before review.

## Notes

### 2026-12-04T23:18:22Z witty-hazel-quail

Both new acceptance tests failed before implementation because the option did not exist. Decided: criterion text normalization -> retain existing set-ac behavior, including trimming and escaping literal asterisks, because the ticket requires identical set-ac rules.

### 2026-12-04T23:34:09Z plucky-yellow-zander

Review failed (tests): The property test restricts criterion text to printable ASCII, so it does not cover arbitrary valid criterion text as required. Expand the strategy to cover valid Unicode text, while retaining the explicit punctuation example and existing set-ac normalization rules.
1: fail - `tests/test_cli.py::test_edit_set_criterion_file_preserves_positions` uses `string.printable[:95]`, excluding all non-ASCII criterion text. On the branch it passes; at the merge base with the test applied it fails with `No such option '--set-ac-file'`.
2: pass - `pytest -q tests/test_cli.py -k test_edit_set_criterion_file` passes; at the merge base with the tests applied the stdin-conflict test fails with `No such option '--set-ac-file'` instead of the required conflict error. `make check` passes.

### 2026-12-04T23:45:55Z lively-russet-badger

Reviewed: The prior Unicode coverage finding is resolved; the property now generates Unicode and retains punctuation examples. `make check` passes.
1: pass - `.venv/bin/pytest -q tests/test_cli.py -k test_edit_set_criterion_file` passes; applying the test to the merge base and running with `PYTHONPATH=<worktree>/src:<worktree> .venv/bin/python -m pytest -q tests/test_cli.py -k test_edit_set_criterion_file_preserves_positions` fails with `No such option '--set-ac-file'`.
2: pass - the same focused branch test passes; the merge-base run of `test_edit_set_criterion_file_rejects_multiple_stdin` fails because the option is absent rather than reporting the stdin conflict.

## Summary

Added repeatable --set-ac-file with stdin conflict validation and existing set-ac rules. Expanded the property test to Unicode, including an explicit Unicode example; make check, make test and the focused thorough property test pass. Both acceptance tests failed before implementation because the option was absent.

## History

- 2026-12-04T20:05:27Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:28Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:11Z sunny-fawn-kestrel backlog → planning
- 2026-12-04T21:04:30Z sunny-fawn-kestrel: changed title, description
- 2026-12-04T21:04:33Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:04:36Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:04:43Z sunny-fawn-kestrel: replaced notes
- 2026-12-04T21:04:43Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:05:34Z sunny-fawn-kestrel: changed description
- 2026-12-04T21:05:34Z sunny-fawn-kestrel cold-read → todo
- 2026-12-04T23:13:42Z witty-hazel-quail todo → doing
- 2026-12-04T23:16:49Z witty-hazel-quail: wrote the plan
- 2026-12-04T23:18:22Z witty-hazel-quail: changed notes
- 2026-12-04T23:21:05Z witty-hazel-quail: changed summary; ticked acceptance criteria
- 2026-12-04T23:26:13Z witty-hazel-quail: changed owner
- 2026-12-04T23:26:13Z witty-hazel-quail doing → review
- 2026-12-04T23:34:09Z plucky-yellow-zander: changed acceptance criteria, notes
- 2026-12-04T23:34:09Z plucky-yellow-zander review → doing
- 2026-12-04T23:37:21Z daring-white-kestrel: wrote the plan
- 2026-12-04T23:40:12Z daring-white-kestrel: changed summary
- 2026-12-04T23:42:01Z daring-white-kestrel: changed owner
- 2026-12-04T23:42:01Z daring-white-kestrel doing → review
- 2026-12-04T23:45:55Z lively-russet-badger: changed notes; ticked acceptance criteria
- 2026-12-04T23:45:55Z lively-russet-badger review → done
