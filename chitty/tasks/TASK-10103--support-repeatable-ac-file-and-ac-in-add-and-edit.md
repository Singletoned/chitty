---
title: Support repeatable `--ac-file` and `--ac -` in `add` and `edit`
status: done
created: 2026-11-28
---

## Description

### Why

The planning guide tells agents to pass text with backticks or apostrophes through a `-file` option. `chitty add` and `chitty edit` have `-file` options for description, plan, notes, and summary, but not for `--ac`. Acceptance criteria often contain code paths and commands in backticks, so agents need repeatable `--ac-file` support on both commands.

### Change

In `src/chitty/cli.py`:

- Add a repeatable `--ac-file` option (`type=click.File(encoding="utf-8")`, `multiple=True`, `'-'` for stdin) to both `add` and `edit`, reading one acceptance criterion per file.
- Support `--ac -` as stdin on both `add` and `edit`, matching `--note -` and the other `-file` twins.
- Extend `_check_stdin_files` so any combination of more than one stdin consumer across `--ac`, `--ac-file`, and the existing file/stdin options (including aliases recognised by `reads_stdin`) raises `click.UsageError` with `"only one file option can read stdin: ..."` naming `--ac-file` for each stdin criterion, before reading stdin or modifying any task.
- Append criteria read from `--ac-file` (in argument order) after inline `--ac` values (in argument order, with `"-"` read from stdin), passing the combined tuple into `target.repo.add(...)` and `Edit(add_criteria=...)`. Existing validation in `_criterion_text` (`src/chitty/model.py`) trims surrounding whitespace (including a trailing newline) and rejects empty or multi-line text loudly; existing `check_edit` rules continue to refuse adding criteria while a task is in `review`.

### Out of scope

`--set-ac-file` (replacing an existing criterion by number from a file); reading multiple criteria from one file; MCP (`src/chitty/mcp.py` takes Python strings directly); guide wording changes.

## Acceptance Criteria

- [ ] In `tests/test_property_text_files.py::TestTextFiles`, add Hypothesis property tests `test_add_ac` and `test_edit_ac` reusing `compare_option` over single-line text that is non-empty after trimming (same alphabet as `TEXT` without newlines, with an optional trailing newline) so `--ac TEXT`, `--ac-file PATH`, `--ac-file -`, and `--ac -` produce identical task fields. Also add `("add", "--ac")` and `("edit", "--ac")` to `tests/test_property_text_files.py::TestTextFiles::test_arbitrary_stdin_matches_file_twin` (supplying `-d x` for `add` when `option != "--description"`) so arbitrary Unicode text (including empty, whitespace-only, control characters, and multiline input) behaves identically between `--ac -` and `--ac-file -`. Fails without the change.
- [ ] In `tests/test_property_text_files.py::TestTextFiles::test_ac_file_repeatable_and_stdin_conflicts`, verify on both `chitty add` and `chitty edit` that: combining `--ac` with multiple `--ac-file` paths appends all criteria in order (`--ac` values then `--ac-file` values) with trailing newlines stripped; and combining more than one stdin source (`--ac-file - --ac-file -`, `--ac-file - --description-file -`, `--ac - --ac-file -`, `--ac - --ac -`, and `--ac-file /dev/stdin --ac-file -` using the `os.dup2` fd-0 setup from `test_add_stdin_alias`) exits 2 with `"only one file option can read stdin:"` naming `--ac-file`, without creating or modifying any task file. Fails without the change. Regression tests: `tests/test_property_text_files.py::TestTextFiles::test_add_note` and `tests/test_property_text_files.py::TestTextFiles::test_edit_note` pass unchanged. `make check` passes.

## Plan

Add property and conflict tests first and confirm they fail; extend shared stdin conflict detection and both CLI commands to read repeatable criteria files and bare stdin in the specified order; format, run checks, and hand off for review.

## Notes

Before implementation, the new property and conflict tests failed: both commands reject --ac-file, and bare --ac stdin differs from its file twin.

Reviewed: implementation and complete diff checked; make check passed (1416 tests).
1: pass - test_add_ac, test_edit_ac and test_arbitrary_stdin_matches_file_twin pass in make check. Applied the test diff to a merge-base worktree and ran pytest with PYTHONPATH pointing to its src: all three failed on the missing --ac-file option.
2: pass - test_ac_file_repeatable_and_stdin_conflicts and unchanged note regression tests pass in make check. The new test applied to the merge base failed for both add and edit with No such option --ac-file; ordering and stdin conflict cases are covered in the test.

## Summary

Added repeatable acceptance-criterion files and bare stdin to add and edit, with conflict detection and property tests. New tests failed before the implementation; make check passed (1416 tests).

## History

- 2026-11-28T13:02:03Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:04Z mellow-pearl-adder: changed notes
- 2026-11-28T19:38:42Z witty-white-ibis backlog → planning
- 2026-11-28T19:39:30Z witty-white-ibis: replaced notes; changed title, description, acceptance criteria
- 2026-11-28T19:39:30Z witty-white-ibis planning → cold-read
- 2026-11-28T19:41:14Z witty-white-ibis: changed acceptance criteria
- 2026-11-28T19:41:14Z witty-white-ibis cold-read → planning
- 2026-11-28T19:41:16Z witty-white-ibis planning → todo
- 2026-11-28T20:52:37Z zesty-maroon-yellowhammer todo → doing
- 2026-11-28T20:55:10Z zesty-maroon-yellowhammer: wrote the plan
- 2026-11-28T20:56:36Z zesty-maroon-yellowhammer: changed notes
- 2026-11-28T20:59:48Z zesty-maroon-yellowhammer: changed summary
- 2026-11-28T21:02:03Z zesty-maroon-yellowhammer doing → review
- 2026-11-28T21:08:55Z plucky-russet-falcon: changed notes
- 2026-11-28T21:08:55Z plucky-russet-falcon review → done
