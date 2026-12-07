---
title: '`inbox --pull`: refuse to commit on main'
status: todo
created: 2026-12-07
moved_from: TASK-SVWCTV
---

## Description

With `autocommit = true`, `chitty inbox --pull` commits the imported tickets on the current branch. Run in the main checkout, that is a commit on `main`, which the managed guidance forbids ("Never commit your changes on `main`"), and nothing says to pull elsewhere (taidy, 2026-12-04). Pulling in a plan worktree and running `chitty land` works and was used here on 2026-12-07.

In `pull` in `src/chitty/inbox.py`, before claiming any suggestion, refuse when all three hold: autocommit is on, `git.is_linked_worktree(repo.root)` is false, and the current branch is `repo.config.main_branch`. The `ChittyError` message is: inbox --pull would commit on `<main>` in the main checkout; run `chitty worktree plan inbox`, pull there, then `chitty land`. Suggestions stay waiting.

Also add "in a plan worktree" to the two hints in `src/chitty/cli.py` that say to run `chitty inbox --pull`: the inbox listing's and the one `chitty list` prints when suggestions are waiting.

Delete `tests/test_main_checkout_lock.py::test_inbox_pull_holds_lock_until_commit`: it pulls with autocommit on in the main checkout, which is now refused, and a pull in a linked worktree does not take the main-checkout lock. Use `git.current_branch(repo.root)` for the branch (`None` when detached means no refusal). The hint wording is not tested.

Out of scope: pulling with autocommit off (Chitty commits nothing); having `--pull` create the worktree itself. The MCP `inbox` tool calls the same `pull`, so it gets the same refusal.

## Acceptance Criteria

- [ ] New test `tests/test_cli.py::test_inbox_pull_refuses_main_checkout`: in a Git repository with `autocommit = true` on its main branch and one waiting suggestion, `chitty inbox --pull` in the main checkout exits non-zero with `chitty worktree plan inbox` in its output, creates no ticket and leaves the suggestion waiting; in a linked worktree made by `chitty worktree plan inbox`, the same pull imports it. Fails today because the main-checkout pull succeeds. No property: three fixed conditions.
- [ ] Regression tests: the existing pull tests in `tests/test_inbox.py`, `tests/test_cli.py` and `tests/test_mcp.py` (autocommit off) still pass.

## Notes

### 2026-12-07T21:40:20Z kind-ochre-toad

Suggestion origin: taidy

## History

- 2026-12-07T21:40:19Z kind-ochre-toad → backlog
- 2026-12-07T21:40:20Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-SVWCTV
- 2026-12-07T22:31:23Z kind-ochre-toad backlog → planning
- 2026-12-07T22:31:28Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:31:47Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:31:49Z kind-ochre-toad: changed title, description, acceptance criteria
- 2026-12-07T22:31:52Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:32:49Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:32:54Z kind-ochre-toad: changed description
- 2026-12-07T22:32:58Z kind-ochre-toad: changed acceptance criteria
- 2026-12-07T22:33:02Z kind-ochre-toad planning → todo
