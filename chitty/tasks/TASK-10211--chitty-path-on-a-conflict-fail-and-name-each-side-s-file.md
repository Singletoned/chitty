---
title: "`chitty path` on a conflict: fail and name each side's file"
status: done
labels:
  - bug
  - epic:TASK-376
created: 2026-12-02
---

## Description

When a ticket's refs conflict (`SourceConflict` in `src/chitty/ticket_source.py`), `chitty path <ID>` prints the path on `main`, exits 0 and does not mention the conflict. Before `TASK-473` it failed with the conflict message but no paths. `TASK-473` made `Repo.find_for_show` (`src/chitty/store.py`) return a fallback copy for `show`; `path` calls the same method, so it changed too. Scripts get one side of the conflict as if it were the answer.

Make `path` fail again, and name each side's file. Both callers, `path` in `src/chitty/cli.py` and the MCP `path` tool in `src/chitty/mcp.py`, call a new `Repo.find_for_path(task_id) -> StoredTask`:

- It returns what `find_for_show` returns when that has no `conflict`.
- `find_for_show` keeps only a summary of a conflict, so when `conflict` is set call `self.find(task_id)` to get the `SourceConflict` with its refs. Catch `SourceConflict` from either call and raise `ChittyError`. The message is `str(error)` of the `SourceConflict`, then one line per file, in the order of `error.refs`: `<ref>:<path>`, with the short ref and the path relative to the repository root, so `git show <ref>:<path>` works. List every file that ref has for the ticket (`_ref_ticket_files` needs the full ref: whichever of `refs/heads/<ref>` and `refs/remotes/<ref>` is a key of `_ref_files()`). A ref with none gets `<ref>: no copy`.

`path --json` fails with the same error, like other commands. This does not need the refs to share history.

Out of scope: a ref selector option; `show`, `edit` and `cold-read`, which keep their behaviour; plan and own-ticket branches, where `path` prints the working copy.

## Acceptance Criteria

- [x] New property test `tests/test_path_conflict.py::test_path_lists_each_side` (Hypothesis, `tests.examples`, set up as `test_show_matches_list` in `tests/test_show_conflict.py`) fails before the change. Vary the ticket's state (plain, local, remote, diverged, as that test does) and, on each side that changes the ticket, whether the ticket file is kept, renamed (new slug, same ID) or moved to `archive/`, always with changed content. When `show --json` has `conflict`, `path` and `path --json` exit 1 with `<conflict>; <conflict_hint>` from that JSON, and the `<ref>:<path>` lines equal, in order, every file for the ticket on each ref. Otherwise `path` prints the same path as `show --json`
- [x] New tests in `tests/test_path_conflict.py` fail before the change: `test_mcp_path` (`mcp.path`, called as `test_changed_both_json_and_mcp` calls `mcp.show`, after `setup_diverged` from `SourceCopy` raises `ChittyError` with the same text as the CLI) and `test_no_copy` (two diverged refs, one of which deleted the ticket file, give `<ref>: no copy` for that ref)
- [x] Regression tests: `tests/test_show_conflict.py`, `tests/test_planning_worktrees.py` and `tests/test_mcp.py` pass, and `make check` passes

## Plan

Add conflict-focused CLI property and MCP tests, verify they fail, then centralize path lookup and conflict file reporting in Repo. Run formatting, checks and regression tests before handoff.

## Notes

### 2026-12-04T09:03:34Z youthful-umber-jay

Before the fix, all three requested tests failed because path exited successfully; the MCP test also failed independently with DID NOT RAISE after restoring its old lookup. After the fix the new tests and requested regression suites pass.

### 2026-12-04T09:09:15Z golden-bronze-gannet

Reviewed: conflict paths correctly shared by CLI and MCP.
1: pass - test_path_lists_each_side passes; on merge-base with branch test and PYTHONPATH=src it fails because path exits 0 instead of 1.
2: pass - test_mcp_path and test_no_copy pass; on merge-base with branch tests and PYTHONPATH=src they fail with DID NOT RAISE ChittyError and exit 0 instead of 1, respectively.
3: pass - make check; pytest -q tests/test_path_conflict.py tests/test_show_conflict.py tests/test_planning_worktrees.py tests/test_mcp.py: 54 passed, 12 subtests passed.

## Summary

CLI and MCP path now refuse conflicting sources and list every ref-relative ticket file, including missing copies. Added property, MCP, deletion and unrelated-history coverage; make check and requested regressions pass.

## History

- 2026-12-02T15:48:15Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:15Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:20Z kind-ebony-gannet: changed labels
- 2026-12-02T16:07:00Z kind-ebony-gannet: changed labels
- 2026-12-03T19:43:34Z kind-ebony-gannet backlog → to-plan
- 2026-12-03T19:54:35Z plan-loop: changed owner
- 2026-12-03T19:54:35Z plan-loop to-plan → planning
- 2026-12-03T19:55:47Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-03T19:55:47Z plan-loop planning → cold-read
- 2026-12-03T19:57:08Z plan-loop: changed description, acceptance criteria
- 2026-12-03T19:58:24Z plan-loop: changed acceptance criteria
- 2026-12-03T19:58:24Z plan-loop cold-read → planning
- 2026-12-03T19:58:26Z plan-loop planning → to-approve
- 2026-12-04T08:58:16Z human: changed owner
- 2026-12-04T08:58:16Z human to-approve → todo
- 2026-12-04T08:58:50Z youthful-umber-jay todo → doing
- 2026-12-04T09:00:51Z youthful-umber-jay: wrote the plan
- 2026-12-04T09:03:34Z youthful-umber-jay: changed notes, summary
- 2026-12-04T09:05:11Z youthful-umber-jay doing → review
- 2026-12-04T09:09:15Z golden-bronze-gannet: changed notes; ticked acceptance criteria
- 2026-12-04T09:09:15Z golden-bronze-gannet review → done
