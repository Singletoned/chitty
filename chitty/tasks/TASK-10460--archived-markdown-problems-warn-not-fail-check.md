---
title: 'Archived Markdown problems: warn, not fail check'
status: done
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

- [x] New test `tests/test_check.py::test_archived_broken_code_spans_warn`: an archived ticket whose Description has an unpaired backtick gives a problem naming that file with severity `warning`, and `chitty check` exits 0. An archived ticket with frontmatter that is not valid YAML still gives an `error`.
- [x] Regression tests: `tests/test_check.py::test_errors_for_broken_code_spans` passes.

## Plan

Add a failing archived Markdown and invalid YAML test, then downgrade only archived Markdown diagnostics and run formatting and checks.

## Notes

### 2026-12-11T10:57:49Z kind-zinc-eel

The new archived backtick test failed before the fix because severity was error; it passes after the fix. Invalid archived YAML remains an error.

### 2026-12-11T11:04:00Z mellow-violet-newt

Reviewed: Archived Markdown diagnostics are warnings; other errors remain errors.
1: pass - The new test passes and checks warning, successful CLI exit, and invalid YAML error. Applying the test to the merge base and running pytest tests/test_check.py::test_archived_broken_code_spans_warn -q failed: severity was error, not warning.
2: pass - pytest tests/test_check.py::test_errors_for_broken_code_spans -q passed. make check passed.

## Summary

Archived Markdown diagnostics now warn without blocking checks; invalid YAML and other errors remain errors. Focused tests, make check, and make test passed.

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
- 2026-12-11T10:52:13Z kind-zinc-eel todo → doing
- 2026-12-11T10:54:22Z kind-zinc-eel: ran work with agent_command
- 2026-12-11T10:54:46Z kind-zinc-eel: wrote the plan
- 2026-12-11T10:57:49Z kind-zinc-eel: changed notes, summary
- 2026-12-11T10:59:50Z kind-zinc-eel: changed owner
- 2026-12-11T10:59:50Z kind-zinc-eel doing → review
- 2026-12-11T11:03:04Z mellow-violet-newt: ran review with agent_command
- 2026-12-11T11:04:00Z mellow-violet-newt: changed notes; ticked acceptance criteria
- 2026-12-11T11:04:00Z mellow-violet-newt review → done
