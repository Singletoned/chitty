---
title: Escape lone literal asterisks in text given to `chitty add` and `chitty edit`
status: done
labels:
  - needs-minor
  - epic:TASK-348
depends_on:
  - TASK-348
  - TASK-533
created: 2026-11-21
---

## Description

Split from `TASK-348` on 2026-11-21. `TASK-348` adds `escape_literal_asterisks` in `src/chitty/markdown.py`. This ticket applies it to the Markdown text a caller supplies, so Chitty stores lone literal asterisks escaped and prettier cannot turn them into emphasis. `TASK-348` landed `escape_literal_asterisks(text: str) -> str` (rechecked on `main` 2026-11-21). Escaping applies to the whole resulting section, so a `replace_in_description` or `set_notes` edit also escapes lone asterisks already in that section; that is accepted. Runner notes go through `Edit.note` too; their fenced output is left alone because escaping inside code changes `shape`.

- Apply it in `Edit.apply` in `src/chitty/store.py` to `description`, the result of `replace_in_description`, `add_criteria`, the text in each `(index, text)` pair of `set_criteria` (`Sequence[tuple[int, str]]`, `src/chitty/store.py` near line 164), `plan`, `note`, `notes`, `set_notes` and `summary`; and in `new_task` in `src/chitty/model.py` to the description and criteria (covers `chitty add` and `src/chitty/import_backlog.py`). Not to the title or other frontmatter. Do not rewrite existing files, and do not add it to `chitty fix`. `chitty suggest` is `TASK-530`.
- Single-`*` emphasis is given up (`needs-minor`): an author who writes `*word*` gets literal asterisks.
- Keep the literal-delimiter warning in `src/chitty/check.py`: hand-edited files still need it. `TASK-533` (a dependency) stops it warning about escaped `\*`. After both, `test_warning_does_not_fail_check` in `tests/test_cli.py`, which writes `static/photos/*.jpg` through `chitty add`, no longer gets a warning: have it write the ticket file directly instead (`chitty/tasks/TASK-1--glob.md` with valid frontmatter), keeping what it checks.

Test, in `tests/test_cli.py`, reading the raw ticket file (found with `next((self.root / "chitty/tasks").glob("TASK-1--*.md"))`, as other CLI tests do): `` files/*.jpg and `x*y`  `` given to `chitty add -d`, `chitty edit --note`, `--ac` and `--summary` is stored in the ticket file as `` files/\*.jpg and `x*y`  ``.

## Acceptance Criteria

- [x] The CLI test stores `` files/\*.jpg and `x*y`  `` for each of `add -d`, `edit --note`, `--ac` and `--summary`, and fails before the change
- [x] `test_warning_does_not_fail_check` writes its file directly and keeps its assertions; `make check` passes

## Plan

Add CLI regression coverage, verify it fails, then escape supplied section text in model and store, update warning fixture, and run checks.

## Notes

Cold read 2026-11-21: applied its findings (set_criteria pairs, fixture lookup); the stale-warning finding became `TASK-533`. A cold reader ran the change on all 1026 tests: none broke. Move to `todo` once `TASK-533` is in `todo` (its text does not depend on 533's code beyond the dependency).

Regression test failed before implementation: add stored the unescaped glob.

Reviewed: implementation and complete diff inspected.
1: pass - `make check` passed, including `test_literal_asterisks_in_supplied_text`; the worker's regression note records that it failed before implementation because add stored the unescaped glob.
2: pass - `test_warning_does_not_fail_check` writes the unescaped glob into the ticket file directly and retains its assertions; `make check` exited 0.

## Summary

Escaped supplied task text and updated CLI regression coverage. Regression failed before the change; make check passed.

## History

- 2026-11-21T23:22:17Z lively-zinc-newt → planning
- 2026-11-21T23:40:10Z lively-zinc-newt: changed description
- 2026-11-21T23:40:10Z lively-zinc-newt planning → cold-read
- 2026-11-21T23:59:58Z lively-zinc-newt: changed dependencies, description, notes
- 2026-11-21T23:59:58Z lively-zinc-newt cold-read → planning
- 2026-11-22T00:00:37Z lively-zinc-newt planning → todo
- 2026-11-22T01:03:00Z intrepid-ginger-lapwing todo → doing
- 2026-11-22T01:05:20Z intrepid-ginger-lapwing: wrote the plan
- 2026-11-22T01:05:36Z intrepid-ginger-lapwing: changed notes
- 2026-11-22T01:10:03Z intrepid-ginger-lapwing: changed summary
- 2026-11-22T01:10:04Z intrepid-ginger-lapwing doing → review
- 2026-11-22T01:17:54Z jolly-dusky-adder: changed notes; ticked acceptance criteria
- 2026-11-22T01:17:54Z jolly-dusky-adder review → done
