---
title: Backlog importer rejects valid comments and nonnumeric task IDs
status: cold-read
created: 2026-11-28
---

## Description

### Why

Importing a Backlog.md repository (`src/chitty/import_backlog.py`) fails on three valid Backlog.md patterns seen in `football-data`:

1. Comments (or other sections) that put a `---` separator directly after a text line hit `SETEXT_UNDERLINE_RE` in `src/chitty/model.py`, failing with `Notes text changed section boundaries`.
2. `convert` does not include the source file path or task ID when `TaskError` is raised, hiding which task broke the import.
3. `renumber` accepts only `TASK-(\d+)(?:\.(\d+))?`, rejecting valid custom Backlog.md IDs such as `TASK-high.1` and `TASK-low.1`.

### Change

In `src/chitty/import_backlog.py`:

- Add a pure helper `sanitize_section_text(text: str) -> str` and apply it to each section's text in `convert` (including `Description` and all sections mapped by `_sections`):
  - Track fenced code blocks using `FENCE_OPEN_RE` (`src/chitty/model.py`) and leave lines inside fences unchanged.
  - Outside fences, whenever a line matches `SETEXT_UNDERLINE_RE` (`src/chitty/model.py`) directly after a non-blank line, insert a blank line before it so Markdown parses it as a thematic break instead of a setext heading.
- In `convert`, catch `TaskError` from task construction and section/criteria/note edits and re-raise `TaskError(f"{path} ({old_id}): {error}") from error`.
- In `renumber`, keep existing handling for numeric `TASK-(\d+)` and numeric subtasks `TASK-(\d+)\.(\d+)`. Also accept non-numeric custom IDs matching `r"TASK-[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*"` (for example `TASK-high.1`, `TASK-low.1`, `TASK-auth-2`): assign each the next sequential `f"{prefix}-{next_number}"`, increment `next_number`, keep `Backlog.md ID: <old_id>` in Notes, and add no `epic:` label. Keep raising `ValueError(f"unsupported Backlog.md ID {item.old_id!r}")` for anything else.
- In `_renumber` and `_rewrite`:
  - Map `depends_on` entries by exact lookup in `mapping`: replace mapped entries with `mapping[value]`, and for any unmapped entry record `f"{item.old_id}: reference to unknown ID {value}"` in `reports` without passing an unmapped non-numeric string into `Task.with_field("depends_on", ...)`.
  - In section prose (`_rewrite`), keep rewriting and checking numeric `r"\bTASK-\d+(?:\.\d+)?\b"` references as today, and also rewrite any non-numeric key present in `mapping` (sorted longest-first, bounded by `(?<![A-Za-z0-9_.-])` and `(?![A-Za-z0-9_.-])`) without flagging unrelated words such as `TASK-based`.

### Out of scope

Relaxing setext-heading validation in `src/chitty/model.py`; rewriting `#` level-1 headings or unclosed code fences inside Backlog.md comments; deriving `epic:` labels from non-numeric IDs.

## Acceptance Criteria

- [ ] In `tests/test_import_backlog.py::TestSanitizeSectionText::test_separates_setext_underlines_outside_fences`, a Hypothesis property test of `sanitize_section_text` draws blocks of plain lines, blank lines, `---`, `===`, `--`, and closed fenced code blocks. Assert that: whenever the text is non-blank, `new_task("T", date(2026, 1, 1), "Desc", [], {}).with_section("Notes", sanitize_section_text(text))` succeeds and parses cleanly with `parse`; `sanitize_section_text` is idempotent; and lines inside fenced code blocks stay unchanged. Fails without the change.
- [ ] In `tests/test_import_backlog.py::TestImportBacklog::test_comments_with_separator_and_error_context`, `convert` imports a Backlog.md file whose `## Comments` puts `---` directly under a text line before a second comment (preserving both comments and `---` in `Notes` and parsing cleanly), and raises `TaskError` naming both the source file path and `old_id` when a section contains invalid Markdown such as a `# Heading`. Fails without the change.
- [ ] In `tests/test_import_renumber.py::TestRenumber`, add Hypothesis property test `test_custom_ids_get_unique_flat_numbers_and_rewrite_references` (drawing unique mixes of `TASK-<n>`, `TASK-<n>.<m>`, and custom `TASK-<word>.<m>` / `TASK-<word>-<m>` IDs plus a task depending on and citing a custom ID alongside prose `TASK-based`: asserts unique `<prefix>-<int>` IDs, numeric IDs preserved, custom IDs allocated above the highest numeric ID with `Backlog.md ID: <old_id>` and no `epic:` label, mapped custom references rewritten in `depends_on` and `Description`, `TASK-based` untouched with no unknown-ID report, and all tasks parse cleanly) and `test_rejects_malformed_ids_and_reports_unknown_custom_dependency` (rejects `""`, `"OTHER-1"`, `"TASK-"`, and `"TASK-a/b"` with `ValueError`, and reports `reference to unknown ID TASK-missing.1` for an unmapped `depends_on` without raising `TaskError`). Fails without the change. Regression tests: `tests/test_import_backlog.py::TestImportBacklog::test_maps_legacy_file_to_valid_task_and_reports_loss` and `tests/test_import_renumber.py::TestRenumber::test_subtasks_become_flat_ids_and_rewrite_known_references` pass unchanged. `make check` passes.

## History

- 2026-11-28T19:56:24Z witty-white-ibis → backlog
- 2026-11-28T19:56:25Z witty-white-ibis: changed notes
- 2026-11-28T20:31:52Z witty-white-ibis backlog → planning
- 2026-11-28T20:32:36Z witty-white-ibis: replaced notes; changed description, acceptance criteria
- 2026-11-28T20:32:36Z witty-white-ibis planning → cold-read
