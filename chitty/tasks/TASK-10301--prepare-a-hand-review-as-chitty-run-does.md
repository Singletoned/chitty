---
title: Prepare a hand review as `chitty run` does
status: todo
labels:
  - epic:TASK-10260
created: 2026-12-03
moved_from: TASK-A2QE7V
---

## Description

`chitty worktree task <ID>` on a `review` ticket only reuses the branch and runs setup. `chitty run` first refuses uncommitted files, rebases onto `main`, and refuses changes to the Chitty config, the managed `AGENTS.md` block or `protected_paths` (`_prepare_review` in `src/chitty/run.py`). So a reviewer started by hand may pass code that `chitty land` then refuses.

For a `review` ticket, `create_worktree` (`src/chitty/run.py`) does these steps between `_worktree` and setup, under the run lock it already holds. Each failure stops there, before setup:

1. Uncommitted files: refuse, listing them.
2. Rebase onto the configured `main_branch` with `git.rebase_onto`. On conflict, abort the rebase and refuse, listing the paths. On Ctrl-C, abort it and raise `RunInterrupted("rebase")`.
3. The three forbidden changes: refuse with the same text as the runner.

A refusal is a `ChittyError` that starts `cannot prepare <ID> for review: ` and ends `; worktree: <path>`. The command exits 1 and prints nothing on stdout. It never changes the ticket, starts an agent or removes the worktree: unlike the runner, the reviewer decides what to do.

Put the three forbidden-change checks in `review_refusal(worktree: Path, main_branch: str, protected_paths: Sequence[str]) -> str | None`, returning the message that now follows `Review failed (work): `. `_prepare_review` calls it and keeps its notes unchanged. Use the main checkout's config, as the runner does.

Update the command's help, the `worktree` section of `docs/plan/cli.md`, and the `README.md` sentence starting "For manual work".

No property test: the cases are a small fixed set around real Git.

Out of scope: running the check (the ticket that depends on this one), the review guide, work-mode tickets (`TASK-10305`), and rebase conflicts in ticket files (`TASK-359`).

## Acceptance Criteria

- [ ] Test `tests/test_review_worktree.py::test_prepares_review` (`review_repo` fixture): after `branch_for_review()` and `move_main()`, `chitty worktree task 1` exits 0, prints only the worktree path, and `main` is an ancestor of the worktree's `HEAD`. The fixture's setup log reads `merged`, so setup ran after the rebase. A second run gives the same `HEAD`.
- [ ] Test `tests/test_review_worktree.py::test_refuses_review` (add the worktree with `git worktree add` first; commit `protected_paths` on `main` before branching, as `tests/test_protected_paths.py::protect` does), one case each for an untracked file in the worktree, a rebase conflict, a changed `chitty.toml`, a changed managed `AGENTS.md` block and a changed protected file. Each exits 1 with empty stdout; stderr has `cannot prepare TASK-1 for review`, the path at fault (`AGENTS.md` for the block) and the worktree path; setup did not run; the ticket is still `review`; no rebase is in progress. The branch tip is unchanged in the first two cases.
- [ ] Test `tests/test_review_worktree.py::test_interrupted_rebase`: with `git.rebase_onto` replaced as in `tests/test_review_merge.py::test_interrupting_the_rebase_aborts_it_and_exits_130` and conflicting `shared=` contents, the command exits 130 and no rebase is in progress.
- [ ] Regression tests: `tests/test_review_merge.py`, `tests/test_protected_paths.py` and `tests/test_worktree_command.py` pass, and `make check` passes.

## History

- 2026-12-03T20:26:19Z plan-loop → to-plan
- 2026-12-03T20:26:45Z plan-loop: renumbered from TASK-A2QE7V
- 2026-12-03T23:34:46Z plan-loop: changed owner
- 2026-12-03T23:34:46Z plan-loop to-plan → planning
- 2026-12-03T23:36:00Z plan-loop: changed description, acceptance criteria
- 2026-12-03T23:36:00Z plan-loop planning → cold-read
- 2026-12-03T23:37:36Z plan-loop: changed acceptance criteria
- 2026-12-03T23:37:36Z plan-loop cold-read → planning
- 2026-12-03T23:39:01Z plan-loop planning → to-approve
- 2026-12-04T09:09:24Z human: changed owner
- 2026-12-04T09:09:24Z human to-approve → todo
