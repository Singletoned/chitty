---
title: Old `parent:` on a ticket branch must not break `chitty list`
status: done
labels:
  - bug
created: 2026-12-02
---

## Description

`chitty list`, `show` and every other read of an unmerged branch go through `Repo._parse_source_copy` in `src/chitty/store.py`. It refuses a file that still has `parent:`. `init_repo` migrates only the checkout it runs in, so one branch cut before the migration breaks reads for the whole project, and the error wrongly advises `chitty init`. Two ways in:

- Source choice: an unmerged `task-5` with `parent:` in its own `TASK-5` file breaks `chitty list` (seen in the `shelfpath` project).
- `Repo.branch_changes`: an unmerged branch of any name that changed the ticket breaks `chitty list --all` and `chitty show` on `main` (seen here: `task-384-before-rebuild`).

Accept the old field when reading, and treat it as its `epic:<ID>` label:

- In `src/chitty/model.py`, add `LegacyParentError(TaskError)`. `_load_frontmatter` raises it when the rejected `parent` key is the only validation error and its value is a string matching `ID_RE`; any other `parent` value stays a plain `TaskError`. In both classes the `parent` part of the message becomes: `parent was replaced by epic:<ID> labels; on the main branch run chitty init, on another branch rebase onto the main branch` (with `chitty init` in backticks).
- `_parse_source_copy` catches `LegacyParentError` and parses `parent_to_label(content)` instead. Any other `TaskError`, including one from that second parse, is reported with its `<ref>:<path>:` prefix as now. `LegacyParentError` is raised only after the delimiters, duplicate keys and mapping are checked, so with that ID check `parent_to_label` cannot fail. Name it in the `parse` docstring.
- This covers the working tree too: in a ticket worktree the ticket can be shown and edited, and the edit writes the label in place of `parent`.

`parse` itself stays strict, so `chitty check` still reports the files.

Out of scope: rewriting files on other branches; rebase conflicts between a branch's `status:` change and `main`'s new `labels:` block; `init_repo`; branches unreadable for any other reason; direct `parse` and `_load` callers.

## Acceptance Criteria

- [x] `test_branch_parent_reads_as_label` in `tests/test_source_copy.py` (new Hypothesis property over `ticket_texts` from `tests/ticket_strategies.py`, one label possibly already `epic:TASK-2`; one Git repository reused across examples): with a ticket carrying `parent: TASK-2` on an unmerged `task-1` branch, `Repo.source_copy` on `main` returns the same frontmatter and sections as `parse(parent_to_label(text))`, and the branch file is unchanged. Fails before the change
- [x] In `tests/test_list_branch_changes.py`, `test_legacy_parent_branches`: with `parent:` in `TASK-1` on an unmerged `task-1` and in `TASK-2` on an unmerged `plan/x`, `chitty list --all` and `chitty show` of both succeed on `main`; in the `task-1` worktree, `chitty edit TASK-1` writes the `epic:` label and no `parent`. Fails before the change
- [x] `tests/test_source_copy_errors.py::test_unusable_parent` (no property: a small fixed set): a branch copy with `parent: TASK-2` and an unknown key, or with `parent` empty, a list or a multi-line string, still raises `ChittyError`; each message starts with `task-1:chitty/tasks/`, gives both fixes for `parent`, and names any unknown key. Fails before the change on the message. Regression tests: `tests/test_init_workflow.py::test_legacy_parent_is_rejected_then_migrated`, with only its expected message updated, and the rest of `make test` and `make check` pass

## Plan

Add regression tests for legacy parents in source copies, branch listings, and invalid frontmatter; confirm they fail. Introduce a narrowly scoped legacy-parent parse error and migrate only source-copy reads in memory, then run formatting, checks and tests.

## Notes

### 2026-12-03T23:35:54Z tidy-ochre-falcon

Before the fix, the new source-copy property and branch CLI test fail on legacy parent rejection; all four unusable-parent cases fail on the old advice message.

### 2026-12-03T23:45:33Z rosy-pearl-eel

Reviewed: Source-copy migration is narrowly scoped and strict parsing remains intact.
1: pass - make test passes the property; applying its test to the merge base and running pytest fails with legacy parent rejection.
2: pass - make test passes the branch and worktree CLI test; on the merge base pytest fails at list with legacy parent rejection.
3: pass - make test and make check pass; all four unusable-parent cases fail on the merge base because the old message lacks the new advice.

## Summary

Source-copy reads now convert valid legacy parents to epic labels in memory, including working-tree edits; strict parsing still rejects them. Added branch, property and invalid-parent regression tests. New tests failed before the fix; make check and make test pass.

## History

- 2026-12-02T15:48:25Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:25Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:34Z kind-ebony-gannet: changed labels
- 2026-12-02T17:14:08Z kind-ebony-gannet: changed summary
- 2026-12-02T17:14:08Z kind-ebony-gannet backlog → dropped
- 2026-12-03T19:42:34Z kind-ebony-gannet: changed labels, notes, summary
- 2026-12-03T19:42:34Z kind-ebony-gannet dropped → to-plan
- 2026-12-03T20:04:55Z plan-loop: changed owner
- 2026-12-03T20:04:55Z plan-loop to-plan → planning
- 2026-12-03T20:06:24Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-03T20:06:24Z plan-loop planning → cold-read
- 2026-12-03T20:08:35Z plan-loop cold-read → planning
- 2026-12-03T20:08:38Z plan-loop: changed description, acceptance criteria
- 2026-12-03T20:08:50Z plan-loop planning → to-approve
- 2026-12-03T22:47:21Z human: changed owner
- 2026-12-03T22:47:21Z human to-approve → todo
- 2026-12-03T23:32:58Z tidy-ochre-falcon todo → doing
- 2026-12-03T23:34:42Z tidy-ochre-falcon: wrote the plan
- 2026-12-03T23:35:54Z tidy-ochre-falcon: changed notes
- 2026-12-03T23:38:42Z tidy-ochre-falcon: changed summary
- 2026-12-03T23:40:14Z tidy-ochre-falcon doing → review
- 2026-12-03T23:45:33Z rosy-pearl-eel: changed notes; ticked acceptance criteria
- 2026-12-03T23:45:33Z rosy-pearl-eel review → done
