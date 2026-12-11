---
title: 'Archived Markdown problems: warn, not fail check'
status: todo
priority: high
difficulty: low
created: 2026-12-11
moved_from: TASK-M38EZP
---

## Description

`check()` in `src/chitty/check.py` runs `_markdown_warnings` on archived tickets too, and reports broken backticks as errors. So a long-closed archived ticket makes `chitty check` exit non-zero and blocks unrelated landings. In circuitry on 2026-12-10, one archived ticket blocked a plan session from landing three other tickets. Nobody edits archived tickets, so these problems need no action.

Change: in `check()`, problems from `_markdown_warnings` for a file in an archive directory (`archived` is true in the scan loop) get severity `warning`.

Out of scope: other problems in archived files (parse errors, duplicate IDs) stay errors.

## Acceptance Criteria

- [ ] New test `tests/test_check.py::test_archived_broken_code_spans_warn`: an archived ticket whose Description has an unpaired backtick gives a problem naming that file with severity `warning`, and `chitty check` exits 0. An archived ticket with frontmatter that is not valid YAML still gives an `error`.
- [ ] Regression tests: `tests/test_check.py::test_errors_for_broken_code_spans` passes.

## History

- 2026-12-11T09:39:32Z youthful-russet-wren → backlog
- 2026-12-11T09:39:32Z youthful-russet-wren: changed notes
- 2026-12-11T09:42:31Z youthful-russet-wren backlog → planning
- 2026-12-11T09:42:45Z youthful-russet-wren: replaced notes; changed title, priority, difficulty, description, acceptance criteria
- 2026-12-11T09:43:01Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:43:26Z youthful-russet-wren: cold read
- 2026-12-11T09:43:30Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:45:19Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T09:45:30Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:45:56Z youthful-russet-wren: cold read
- 2026-12-11T09:45:58Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:49:22Z youthful-russet-wren planning → todo
- 2026-12-11T09:49:36Z youthful-russet-wren: renumbered from TASK-M38EZP
