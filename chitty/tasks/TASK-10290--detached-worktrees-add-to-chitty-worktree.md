---
title: "Detached worktrees: add to `chitty worktree`"
status: todo
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10282
created: 2026-12-03
moved_from: TASK-KM9SDF
---

## Description

Scripts and reviewers make temporary worktrees on no branch by hand. The person decided (2026-12-03) that everything that creates a worktree should use `chitty worktree`, which only makes worktrees on `task-`, `plan/` and `hotfix/` branches. Add a kind for these.

`chitty worktree detached NAME [--at COMMIT]` makes a worktree with a detached `HEAD` in the main checkout's `.worktrees/detached-NAME`, runs the configured `setup`, and prints its absolute path.

- The caller chooses the name, under the same rule as `plan` and `hotfix`.
- `--at` takes anything Git resolves to a commit and defaults to the configured `main_branch`. Resolve it in `repo.root`, so `HEAD` means the caller's, with `git rev-parse --verify --end-of-options <commit>^{commit}`. Git's error does not name the value, so raise a `ChittyError` that does.
- `--at` with any other kind is a `click.UsageError` (exit 2).
- There is no option to skip setup. As for the other kinds, a failed setup exits non-zero, keeps the worktree and reports its path, so a caller at an old commit can still use it.
- Never reuse a directory: `git worktree add` refuses a non-empty one and names it.
- The caller removes it with `git worktree remove --force <path>`. Add no command for this.

In `src/chitty/run.py`:

- Add the pure function `worktree_directory(kind: Literal["plan", "hotfix", "detached"], name: str) -> str`, returning `<kind>-<name>`. Move the name check there from `named_worktree`, which calls it and otherwise stays the same.
- Give `create_worktree` the kind `detached` and an argument `at: str | None`. Its only caller is the command in `src/chitty/cli.py`.

Update the command's help, `README.md` and `docs/plan/cli.md`, including removal.

Out of scope: moving callers over (`TASK-10292`, `TASK-10293`, `TASK-10294`); `chitty run --check-setup` (`TASK-10217`); MCP.

## Acceptance Criteria

- [ ] Property test `tests/test_property_named_worktree.py::test_worktree_directory` (Hypothesis): for each of the three kinds and any text, `worktree_directory` returns `<kind>-<name>` when the whole name matches the existing regex, and otherwise raises `ChittyError`. It includes the explicit examples `test_named_worktree` has. Regression test: `test_named_worktree` passes.
- [ ] Test `tests/test_worktree_command.py::test_detached_creates_and_sets_up`, run from a linked worktree one commit ahead of `main`, with no `--at`, `--at HEAD`, `--at main~1` and an annotated tag. Each exits 0; stdout is only the absolute path of the main checkout's `.worktrees/detached-x`; `git branch --show-current` there prints nothing; its `HEAD` is the expected commit (`main`, the caller's, `main`'s parent, the tagged one); a file `setup` writes is there; branches are unchanged. (Fixed cases around Git, so no property.)
- [ ] Test `tests/test_worktree_command.py::test_detached_refuses`: each case prints nothing on stdout, and leaves branches and `git worktree list` unchanged. Exit 1, naming the value on stderr: name `a/b`, `--at nope`, `--at=-x`, and a repeated name (stderr has the full directory path). Exit 2, naming `--at`: `--at main` with otherwise valid `task`, `plan` and `hotfix` calls. Regression tests: the rest of that file passes.

## History

- 2026-12-03T15:33:06Z plan-loop → to-plan
- 2026-12-03T15:33:23Z plan-loop: renumbered from TASK-KM9SDF
- 2026-12-03T16:09:53Z plan-loop: changed description
- 2026-12-03T23:24:37Z plan-loop: changed owner
- 2026-12-03T23:24:37Z plan-loop to-plan → planning
- 2026-12-03T23:25:41Z plan-loop: changed description, acceptance criteria
- 2026-12-03T23:25:41Z plan-loop planning → cold-read
- 2026-12-03T23:27:05Z plan-loop: changed description, acceptance criteria
- 2026-12-03T23:27:05Z plan-loop cold-read → planning
- 2026-12-03T23:27:13Z plan-loop: changed owner
- 2026-12-03T23:27:13Z plan-loop planning → to-approve
- 2026-12-04T11:57:44Z human: changed owner
- 2026-12-04T11:57:44Z human to-approve → todo
