---
title: Backlog importer rejects valid comments and nonnumeric task IDs
status: done
created: 2026-11-28
---

## Description

### Why

Importing a Backlog.md repository (`src/chitty/import_backlog.py`) fails on three valid Backlog.md patterns seen in `football-data`:

1. Comments or sections with `---` directly under a text line hit `SETEXT_UNDERLINE_RE` in `src/chitty/model.py` and fail with `Notes text changed section boundaries`.
2. `convert` does not name the source file or task ID when `TaskError` is raised.
3. `renumber` accepts only `TASK-(\d+)(?:\.(\d+))?`, rejecting custom IDs such as `TASK-high.1` and `TASK-low.1`.

### Change

In `src/chitty/import_backlog.py`:

- Add `sanitize_section_text(text: str) -> str` and apply it to each section in `convert` (`Description` and all sections from `_sections`). Track fenced code blocks like `_split_sections` (`src/chitty/model.py`: opened by `FENCE_OPEN_RE` and closed by the same fence character of at least the opening length); leave fenced lines untouched. Outside fences, insert a blank line before any line matching `SETEXT_UNDERLINE_RE` that follows a non-blank line.
- In `convert`, catch `TaskError` and re-raise `TaskError(f"{path} ({old_id}): {error}") from error`.
- In `renumber`, keep numeric `TASK-(\d+)` and numeric subtask `TASK-(\d+)\.(\d+)` rules. Also accept custom IDs matching `r"TASK-[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*"`: allocate each the next `f"{prefix}-{next_number}"`, increment `next_number`, and add no `epic:` label. Keep raising `ValueError(f"unsupported Backlog.md ID {item.old_id!r}")` for all other IDs.
- In `_renumber` and `_rewrite`:
  - For `depends_on`, replace entries found in `mapping`; for any unmapped entry (numeric or custom), append `f"{item.old_id}: reference to unknown ID {value}"` to `reports` and omit it from `frontmatter.depends_on` (`import_directory` still aborts on those reports before writing).
  - For section prose (`_rewrite`), run one regex pass matching mapped custom IDs (longest-first) before `TASK-\d+(?:\.\d+)?`, bounded by `(?<![A-Za-z0-9_.-])` on the left and `(?![A-Za-z0-9_-]|\.[A-Za-z0-9])` on the right. Sentence periods such as `See TASK-1.foo.` and `See TASK-7.3.` still match, `TASK-1.foo` and `TASK-high.10` are never partially matched, unknown numeric IDs still report `reference to unknown ID`, and unrelated words like `TASK-based` stay untouched. Keep appending `Backlog.md ID: <old_id>` after prose rewriting.

### Out of scope

Relaxing setext validation in `src/chitty/model.py`; rewriting `#` headings or unclosed fences; changing how `TASK-0` or leading-zero numeric IDs are handled; deriving `epic:` labels for custom IDs.

## Acceptance Criteria

- [ ] In `tests/test_import_backlog.py::TestSanitizeSectionText::test_separates_setext_underlines_outside_fences`, a Hypothesis property test of `sanitize_section_text` over plain lines, blank lines, `---`/`===`/`--`, and fenced code blocks (varying backticks/tildes and lengths) checks that non-blank output succeeds in `Task.with_section("Notes", ...)` and `parse`, is idempotent, and leaves fenced lines verbatim. Fails without the change.
- [ ] In `tests/test_import_backlog.py::TestImportBacklog::test_comments_with_separator_and_error_context`, `convert` imports a file with `## Implementation Notes` plus `## Comments` containing `---` directly under text (preserving both and parsing cleanly), and raises `TaskError` naming both file path and `old_id` on an invalid `# Heading`. Fails without the change.
- [ ] In `tests/test_import_renumber.py::TestRenumber::test_custom_ids_get_unique_flat_numbers_and_rewrite_references`, a Hypothesis property test of `renumber` draws unique positive numeric (`TASK-<n>`, `n >= 1`), subtask (`TASK-<n>.<m>`), and custom (`TASK-<word>.<m>` / `TASK-<word>-<m>`) IDs plus a task depending on and citing a custom ID followed by sentence punctuation (`See <id>.`) alongside prose `TASK-based`. Assert unique `<prefix>-<int>` IDs, numeric IDs kept, custom IDs above the highest numeric ID with unchanged `Backlog.md ID: <old_id>` and no `epic:` label, mapped custom references rewritten in `depends_on` and prose, `TASK-based` ignored, and all tasks parse cleanly. Fails without the change.
- [ ] In `tests/test_import_renumber.py::TestRenumber::test_custom_id_boundaries_and_errors`, cover `TASK-1` alongside `TASK-1.foo.`, `TASK-high.1` alongside `TASK-high.10.`, malformed IDs raising `ValueError`, unmapped numeric and custom `depends_on` reported and omitted in `renumber` (and causing `import_directory` to abort without writing), and delete-mode cleanup of a deleted custom-ID task dependency. Fails without the change. Regression tests: `tests/test_import_backlog.py::TestImportBacklog::test_maps_legacy_file_to_valid_task_and_reports_loss` and `tests/test_import_renumber.py::TestRenumber::test_subtasks_become_flat_ids_and_rewrite_known_references` pass unchanged. `make check` passes.

## Plan

Add failing property and integration tests for section sanitization, contextual errors, custom ID allocation and reference handling. Implement fence-aware sanitization and bounded rewriting, then format, run checks and hand off for review.

## Notes

Before the fix, all four new targeted tests failed: missing sanitizer, separator validation error, and custom IDs rejected by renumbering.

Reviewed: complete diff and acceptance criteria; make check passed (1443 tests).
1: pass - sanitizer property passes; running the named test with branch tests on the merge base fails with ImportError for sanitize_section_text.
2: pass - conversion test passes; on the merge base it fails with Notes text changed section boundaries.
3: pass - renumber property passes; on the merge base it fails with unsupported Backlog.md ID TASK-high.1.
4: pass - boundary test and CLI import/delete integration test pass; boundary test on the merge base fails with unsupported Backlog.md ID TASK-1.foo. Both named regression tests pass unchanged in make check.

## Summary

Sanitized setext separators outside fences, added file and ID context to conversion errors, and supported custom IDs and safe reference rewriting. Property and integration tests cover conversion, boundaries, unresolved dependencies and delete-mode cleanup. The four targeted tests failed before the fix; make check passed (1443 tests).

## History

- 2026-11-28T19:56:24Z witty-white-ibis → backlog
- 2026-11-28T19:56:25Z witty-white-ibis: changed notes
- 2026-11-28T20:31:52Z witty-white-ibis backlog → planning
- 2026-11-28T20:32:36Z witty-white-ibis: replaced notes; changed description, acceptance criteria
- 2026-11-28T20:32:36Z witty-white-ibis planning → cold-read
- 2026-11-28T20:34:28Z witty-white-ibis: changed description, acceptance criteria
- 2026-11-28T20:34:28Z witty-white-ibis cold-read → planning
- 2026-11-28T20:34:29Z witty-white-ibis planning → cold-read
- 2026-11-28T20:36:25Z witty-white-ibis: changed description, acceptance criteria
- 2026-11-28T20:36:25Z witty-white-ibis cold-read → planning
- 2026-11-28T20:36:27Z witty-white-ibis planning → todo
- 2026-11-29T00:01:58Z youthful-violet-lapwing todo → doing
- 2026-11-29T00:04:05Z youthful-violet-lapwing: wrote the plan
- 2026-11-29T00:04:41Z youthful-violet-lapwing: changed notes
- 2026-11-29T00:09:49Z youthful-violet-lapwing: changed summary
- 2026-11-29T00:09:49Z youthful-violet-lapwing doing → review
- 2026-11-29T00:15:11Z honest-indigo-adder: changed notes
- 2026-11-29T00:15:11Z honest-indigo-adder review → done
