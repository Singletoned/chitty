---
title: Add `plan` and `hotfix` kinds to `chitty worktree`
status: done
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10236
created: 2026-12-03
moved_from: TASK-VE36R2
---

## Description

Agents make `plan/` and `hotfix/` worktrees by hand and skip `setup`, so `.venv/bin/chitty` is missing. One session symlinked the main checkout's `.venv` into a `hotfix/` worktree and broke the main checkout's `chitty`. `TASK-10236` adds `chitty worktree task <ID>` through `create_worktree` in `src/chitty/run.py`. Add the other two kinds:

- `chitty worktree plan <name>`: branch `plan/<name>` in `.worktrees/plan-<name>`.
- `chitty worktree hotfix <name>`: branch `hotfix/<name>` in `.worktrees/hotfix-<name>`.

Add to `src/chitty/run.py` a pure function `named_worktree(kind: Literal["plan", "hotfix"], name: str) -> tuple[str, str]`, returning the branch and the directory name. It raises `ChittyError` unless the whole name matches `[A-Za-z0-9][A-Za-z0-9._-]*`. Git refuses the other bad names, such as `a..b`.

Widen `create_worktree`'s `kind` to `Literal["task", "plan", "hotfix"]`. For the new kinds it skips the ticket and run-lock steps. It refuses if the branch already exists, naming it, so two sessions never share a worktree. Otherwise it runs `git worktree add -b` from the configured `main_branch`. Opening the main checkout, setup, output and errors stay as for `task`.

Update the command's description in `README.md` and `docs/plan/cli.md`.

Out of scope: reusing an existing `plan/` or `hotfix/` branch; the plan loop and the guides (each has its own ticket).

## Acceptance Criteria

- [ ] Property test `tests/test_property_named_worktree.py::test_named_worktree` (Hypothesis): for either kind and any text, `named_worktree` returns `<kind>/<name>` and `<kind>-<name>` when the whole name matches the regex above, and otherwise raises `ChittyError`. Generated text includes names with `/`, whitespace, a leading `-` or `.`, and a trailing newline.
- [ ] Test `tests/test_worktree_command.py::test_named_creates_and_sets_up`, for `plan` and `hotfix`: run from a linked worktree, the command exits 0, stdout is only the absolute path of the main checkout's `.worktrees/<kind>-x`, branch `<kind>/x` is at `main`, and a file the `setup` command writes is there. (Two kinds and external Git processes, so no property.)
- [ ] Test `tests/test_worktree_command.py::test_named_refuses`, for both kinds: an existing branch, a name with `/`, and `a..b` each exit non-zero, print the branch or name on stderr, and leave the branches and `git worktree list` unchanged.

## Plan

Add validated named worktree mapping and creation alongside the existing task path, share setup handling, expose both CLI kinds, and cover mapping and Git integration with tests; update command documentation.

## Notes

### 2026-12-03T19:59:35Z brisk-maroon-gannet

Reviewed: Complete diff inspected; make check and focused tests passed (22 passed).
1: pass - test_named_worktree passes; at merge base pytest collection fails importing the absent named_worktree.
2: pass - test_named_creates_and_sets_up passes for both kinds; at merge base pytest -q tests/test_worktree_command.py -k named fails because the CLI rejects both kinds.
3: pass - test_named_refuses passes all six cases; the same merge-base command fails all six because the CLI rejects both kinds with exit 2 instead of 1.

## Summary

Added validated plan and hotfix worktree creation from the configured main branch, with setup, refusal tests, property coverage, and CLI documentation. Verified make check and make test (1530 passed).

## History

- 2026-12-03T13:06:56Z plan-loop → planning
- 2026-12-03T13:07:09Z plan-loop planning → cold-read
- 2026-12-03T13:08:26Z plan-loop: changed description, acceptance criteria
- 2026-12-03T13:08:26Z plan-loop cold-read → planning
- 2026-12-03T13:08:37Z plan-loop: changed owner
- 2026-12-03T13:08:37Z plan-loop planning → to-approve
- 2026-12-03T13:08:48Z plan-loop: renumbered from TASK-VE36R2
- 2026-12-03T19:32:45Z human: changed owner
- 2026-12-03T19:32:45Z human to-approve → todo
- 2026-12-03T19:49:31Z mellow-umber-toad todo → doing
- 2026-12-03T19:51:22Z mellow-umber-toad: wrote the plan
- 2026-12-03T19:54:22Z mellow-umber-toad: changed summary
- 2026-12-03T19:56:03Z mellow-umber-toad doing → review
- 2026-12-03T19:59:35Z brisk-maroon-gannet: changed notes
- 2026-12-03T19:59:35Z brisk-maroon-gannet review → done
