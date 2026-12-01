---
title: Show other branches' changes to a ticket in `chitty show` on `main`
status: done
labels:
  - epic:TASK-376
priority: next
depends_on:
  - TASK-604
created: 2026-11-23
---

## Description

Decided with the person, 2026-11-26 (`docs/plan/principles.md`): on `main`, show the whole situation. Today `show` prints one copy, chosen from `main` and the ticket's own `task-<n>` branch (`Repo._choose_source` in `src/chitty/store.py`), so a change on a `plan/` or any other branch is invisible from `main`.

Add `Repo.branch_changes(task_id) -> list[BranchChange]` in `src/chitty/store.py`. `BranchChange` has `branch` (short name, such as `plan/x` or `origin/plan/x`) and `status` (the ticket's status there, or `None` when that branch deleted it). It returns `[]` unless `_current_branch() == _main_branch()` and the main tip exists (so detached `HEAD`, other branches and non-Git directories get `[]`). Otherwise it reads an index built lazily once per `Repo` and cleared in `_invalidate`:

- Refs: `git.branch_tips`, except `refs/heads/<main>` and tips in `git.merged_branch_tips(main_tip)` (cached as `_merged_branch_tips_value`).
- Per ref, one `git diff -z --no-renames --name-only <main_tip>...<tip> -- chitty/` (a new helper in `src/chitty/git.py`), keeping ticket paths (`_ticket_path_id`). On exit 128, skip the ref if `git.common_ancestor` gives `None` (unrelated history); otherwise raise.
- The copy on a ref is its first changed path for the ticket that exists at the tip, as `_planning_conflict_warnings` does; none means deleted. Read all copies in one `git.read_blobs` call using `<tip>:<path>` names (absent paths come back `missing` and are skipped). A copy that does not parse raises `ChittyError` `<branch>:<path>: <error>`.
- A ticket counts as changed on a ref only if the ref's copy differs from `main`'s copy at the main tip (deleted counts when `main` has a copy). Results are sorted by branch name.

Front ends:

- `chitty show` text: after the existing lines, one line per entry whose `branch` is not the short name in `StoredTask.branch` (`None` excludes nothing): `changed on <branch>: <status>` or `changed on <branch>: deleted`.
- `chitty show --json` and the MCP `show` tool: add `changed_on`, a list of `{"branch": ..., "status": ...}` (`status` is `null` when deleted), with the same exclusion.

A remote-tracking twin such as `origin/plan/x` is listed separately.

Out of scope: `chitty list` (TASK-10165); which copy `show`, `next` and `run` choose (unchanged: TASK-340 relies on `next` and `run` ignoring unlanded `plan/` branches); `_planning_conflict_warnings` off `main`.

## Acceptance Criteria

- [x] Tests in `tests/test_show_branch_changes.py`, class `ShowBranchChanges`, on `main` with branches `plan/x` (sets `TASK-1` to `todo`), `plan/y` (deletes `TASK-1`), `behind` (split before `main` last edited `TASK-1`, then one commit of its own that leaves `TASK-1` alone) and an orphan branch: `test_text` (`chitty show TASK-1` prints `changed on plan/x: todo` and `changed on plan/y: deleted`, nothing for `behind` or the orphan), `test_json_and_mcp` (both give the same `changed_on`), `test_off_main` (from a worktree on `plan/x`, no `changed on` lines). They fail before the change
- [x] A Hypothesis property test `ShowBranchChanges.test_branch_changes_property` (`max_examples=10`: each example builds a repository): on a `main` history with at least two edits to `TASK-1`, draw branches that each split from a drawn `main` commit and add one commit that sets `TASK-1` to a drawn status, deletes it, or leaves it. `Repo.branch_changes` returns exactly the branches whose own commit set or deleted `TASK-1` and whose copy now differs from the current `main` copy, with the matching status, sorted by name
- [x] `make check` passes. Regression tests: `tests/test_ticket_placement_reads.py`, `tests/test_show_authoritative_children.py`, `tests/test_list_performance.py`

## Plan

Build a lazy main-only index from branch diffs and batched blobs, expose filtered changes in both show front ends, and cover branch histories with example and property tests. Verify the new tests fail before implementation, then format and run make check.

## Notes

### 2026-12-01T17:45:44Z golden-white-heron

Decided: parse changed copies only when their ticket is requested -> retain batched blob indexing but defer parsing, because showing one ticket must not fail on an unrelated malformed ticket (existing authoritative-children regression). The new example tests failed before implementation with missing changed_on and branch_changes and absent text lines.

### 2026-12-01T17:48:59Z golden-white-heron

Decided: property example count -> examples(50), which runs 10 under make check, because the repository requires profile-scaled Hypothesis counts. Full check exposed two existing JSON comparisons needing the new field and the example-count convention; adjusted those tests.

### 2026-12-01T17:59:42Z intrepid-indigo-heron

Reviewed: implementation and complete diff inspected.
1: pass - `make check` passes the text, JSON/MCP and off-main tests; on merge base those tests fail respectively with missing lines, missing `changed_on`, and missing `branch_changes`.
2: pass - `make check` passes the history property; on merge base the property fails with missing `branch_changes`.
3: pass - `make check` passes: 1506 tests, including the three specified regression files.

## Summary

Show unmerged branch ticket changes on main in text, JSON and MCP, using a cached batched Git index. Added history property, remote twin, unusual path and worktree tests; make check passes (1506 tests). Example tests failed before the implementation.

## History

- 2026-11-23T08:22:18Z plucky-umber-wren → todo
- 2026-11-23T08:22:38Z plucky-umber-wren todo → backlog
- 2026-11-23T08:47:34Z plucky-umber-wren: changed title, dependencies, description
- 2026-11-26T18:02:03Z brisk-bronze-adder: changed title, dependencies, description
- 2026-11-26T21:58:17Z youthful-lilac-heron: changed description
- 2026-11-30T20:30:36Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T21:38:30Z sunny-bronze-yellowhammer: changed priority
- 2026-12-01T14:20:10Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T14:42:48Z plan-loop: changed owner
- 2026-12-01T14:42:48Z plan-loop to-plan → planning
- 2026-12-01T14:44:30Z plan-loop: changed title, description
- 2026-12-01T14:45:00Z plan-loop: changed description, acceptance criteria
- 2026-12-01T14:45:21Z plan-loop: changed description
- 2026-12-01T14:45:24Z plan-loop planning → cold-read
- 2026-12-01T14:46:41Z plan-loop cold-read → planning
- 2026-12-01T14:46:43Z plan-loop: changed description
- 2026-12-01T14:46:45Z plan-loop: changed acceptance criteria
- 2026-12-01T14:46:58Z plan-loop: changed acceptance criteria
- 2026-12-01T14:47:17Z plan-loop planning → cold-read
- 2026-12-01T14:47:54Z plan-loop cold-read → planning
- 2026-12-01T14:47:57Z plan-loop: changed description, acceptance criteria
- 2026-12-01T14:47:59Z plan-loop planning → cold-read
- 2026-12-01T14:48:02Z plan-loop cold-read → to-approve
- 2026-12-01T14:48:12Z plan-loop: changed description
- 2026-12-01T16:33:57Z human: changed owner
- 2026-12-01T16:33:57Z human to-approve → todo
- 2026-12-01T17:40:55Z golden-white-heron todo → doing
- 2026-12-01T17:43:11Z golden-white-heron: wrote the plan
- 2026-12-01T17:45:44Z golden-white-heron: changed notes
- 2026-12-01T17:48:59Z golden-white-heron: changed notes
- 2026-12-01T17:51:46Z golden-white-heron: changed summary; ticked acceptance criteria
- 2026-12-01T17:53:52Z golden-white-heron doing → review
- 2026-12-01T17:59:42Z intrepid-indigo-heron: changed notes
- 2026-12-01T17:59:42Z intrepid-indigo-heron review → done
