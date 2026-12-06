---
title: 'Show: put `changed on` lines first, with worktree'
status: todo
created: 2026-12-06
moved_from: TASK-NNS4WE
---

## Description

In the main checkout, `chitty show <ID>` prints main's copy of a ticket even when a plan or ticket branch holds a different copy. The only sign is a `changed on <branch>: <status>` line printed after the whole ticket, which readers skim past. On 2026-12-04 a hand-started cold reader read main's copy this way and reported "no Acceptance Criteria" for a ticket whose plan worktree had them.

Add `branch_worktree(repo: Repo, branch: str) -> Path | None` to `src/chitty/store.py`, returning `git.worktree_for_branch(repo.root, branch)` (local branches only: a remote change such as `origin/plan/x` gets `None`). In `show` in `src/chitty/cli.py`, print the `changed on` lines first, then the ticket text from `_format`, then the `worked on`, `running` and `dependencies` lines as now. When `branch_worktree` returns a path, end the line with `, in <path>`, for example `changed on plan/x: cold-read, in /repo/.worktrees/plan-x`.

Out of scope: `show --json`, MCP `show` and `chitty list`, which keep their current `changed_on` output; showing the branch copy instead of main's.

No property test: this is a fixed output format; which branches appear is covered by `tests/test_show_branch_changes.py::test_branch_changes_property`.

## Acceptance Criteria

- [ ] Update `tests/test_show_branch_changes.py::test_text`: `chitty show TASK-1` output begins with `changed on plan/x: todo`, then `changed on plan/y: deleted`, then the `TASK-1` line.
- [ ] New test `tests/test_show_branch_changes.py::test_text_names_worktree`: with `plan/x` from the `fixture` checked out in a worktree, its line is `changed on plan/x: todo, in <path>`, where `<path>` is the worktree path as `git worktree list` prints it; the `plan/y` line, which has no worktree, is unchanged.
- [ ] Regression tests: `tests/test_show_branch_changes.py::test_json_and_mcp` and `tests/test_show_branch_changes.py::test_off_main` pass.

## History

- 2026-12-06T14:59:43Z plan-loop → planning
- 2026-12-06T14:59:56Z plan-loop planning → cold-read
- 2026-12-06T15:01:52Z plan-loop: changed description, acceptance criteria
- 2026-12-06T15:01:52Z plan-loop cold-read → planning
- 2026-12-06T15:02:00Z plan-loop planning → to-approve
- 2026-12-06T15:03:13Z plan-loop: renumbered from TASK-NNS4WE
- 2026-12-06T17:29:17Z human: changed owner
- 2026-12-06T17:29:17Z human to-approve → todo
