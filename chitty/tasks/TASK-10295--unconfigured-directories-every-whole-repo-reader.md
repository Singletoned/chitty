---
title: 'Unconfigured directories: every whole-repo reader'
status: done
labels:
  - epic:TASK-262
difficulty: medium
created: 2026-12-03
moved_from: TASK-AG5YDC
---

## Description

- Part of removing contexts (`TASK-262`), split from `TASK-10185`. That ticket leaves only `tasks` configured, so anything that loops over `Repo.contexts()` would stop seeing tickets in `chitty/human/` and `chitty/backlog/`. The same gap exists today for any unconfigured directory, such as `chitty/other/`: the MCP `list` hides its tickets, the MCP `check` ignores them, and an edit that fails at `autoformat` is not undone.
- Use `discovered_contexts()` (configured contexts plus every ticket directory under `chitty/`) instead of `contexts()` in:
  - `src/chitty/store.py`: `all_tasks` (and its docstring), both calls in `_all_or_nothing`, the `directories`, `fix` and `check` uses in `_commit`, and the two `scan` loops in `init_repo`;
  - `src/chitty/mcp.py`: the `list`, `check` and `fix` tools;
  - `src/chitty/run.py`: the three `ticket_directories` lists.
- `chitty next` and `chitty run` still select only tickets in configured contexts (decided in `TASK-266`). `next_action` in `src/chitty/store.py` reads `repo.all_tasks()`, so it must now skip a ticket whose context is not in `repo.config.contexts`. Every other caller of `all_tasks` (the `summary` command, ID completion, `_land_pending`, deleting, moving and renumbering) takes the wider list.
- Out of scope: the places that use configured prefixes (`context_of`, `_ref_files`, `referenced_tasks`, `_remove_merged_branches`), provisional renumbering, `renumber_target` and `_complete_context`.
- The new tests take the `cli` fixture and write `chitty/other/OTHER-1--x.md` with no `other` context in `chitty.toml`.
- No property test: a fixed list of readers, covered by the cases below.

## Acceptance Criteria

- [x] New test `tests/test_unconfigured_readers.py::test_mcp_list_and_check_cover_unconfigured_directories`: the MCP `list` includes `OTHER-1`; after its frontmatter `status` is changed to `nope`, the MCP `check` reports a problem. It fails today: `list` omits the ticket and `check` reports nothing.
- [x] New test `tests/test_unconfigured_readers.py::test_failed_autoformat_restores_unconfigured_ticket`: with `autoformat = "false"` in `chitty.toml`, `chitty edit OTHER-1 -s doing` exits 1 and leaves the file's bytes unchanged. It fails today: the file keeps `status: doing`.
- [x] Regression tests: `make test` passes with no existing test edited, including `tests/test_unconfigured_directories.py::test_dependency_check_and_next`, where `chitty next` exits 3 although `OTHER-1` is `todo`.

## Plan

Add failing MCP and rollback tests for an unconfigured ticket, then use discovered contexts for whole-repository operations while explicitly restricting next selection to configured contexts. Run formatting, checks and the full test suite.

## Notes

### 2026-12-04T09:36:29Z friendly-russet-dormouse

Before the fix, pytest tests/test_unconfigured_readers.py failed both tests: MCP list omitted OTHER-1 and failed autoformat left the edited bytes behind.

### 2026-12-04T09:45:56Z mellow-khaki-yellowhammer

Reviewed: Whole-repository readers use discovered contexts while next remains limited to configured contexts.
1: pass - make test passed; on merge-base, PYTHONPATH=src pytest tests/test_unconfigured_readers.py failed because MCP list omitted OTHER-1; removing that first assertion in the temporary worktree independently showed check omitted the invalid status.
2: pass - make test passed; the same merge-base test run failed because the edited file retained doing rather than its original bytes.
3: pass - make test: 1559 passed, 759 subtests passed; no existing tests changed. make check passed.

## Summary

Whole-repository readers now discover unconfigured ticket directories; next selection remains restricted to configured contexts. Added MCP and failed-autoformat regression tests, both observed failing before the fix. make check and make test pass.

## History

- 2026-12-03T19:47:22Z plan-loop → planning
- 2026-12-03T19:47:42Z plan-loop: changed difficulty, description, acceptance criteria
- 2026-12-03T19:47:54Z plan-loop planning → cold-read
- 2026-12-03T19:49:17Z plan-loop: changed description, acceptance criteria
- 2026-12-03T19:50:15Z plan-loop cold-read → to-approve
- 2026-12-03T19:50:23Z plan-loop: renumbered from TASK-AG5YDC
- 2026-12-04T09:04:06Z human: changed owner
- 2026-12-04T09:04:06Z human to-approve → todo
- 2026-12-04T09:34:13Z friendly-russet-dormouse todo → doing
- 2026-12-04T09:36:04Z friendly-russet-dormouse: wrote the plan
- 2026-12-04T09:36:29Z friendly-russet-dormouse: changed notes
- 2026-12-04T09:39:06Z friendly-russet-dormouse: changed summary
- 2026-12-04T09:40:44Z friendly-russet-dormouse doing → review
- 2026-12-04T09:45:56Z mellow-khaki-yellowhammer: changed notes; ticked acceptance criteria
- 2026-12-04T09:45:56Z mellow-khaki-yellowhammer review → done
