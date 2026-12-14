---
title: '`worktree detached` reuse: print the path'
status: todo
priority: low
created: 2026-12-12
moved_from: TASK-D6WJJE
---

## Description

`chitty worktree detached NAME` refuses when `.worktrees/detached-NAME`
already exists. Reviewers write `path=$(chitty worktree detached <ID>-base --at <base>)`;
on a rerun the error leaves `path` empty, so the next commands run in the wrong
directory. `chitty worktree task` already prints an existing worktree's path.

Change `create_worktree` in `src/chitty/run.py`: when the directory is a
registered Git worktree whose `HEAD` is detached at the resolved commit, run
setup there (`_prepare_worktree`) and return its path, as for a new one. Do not
clean or reset it; the setup command may still change files.

Keep refusing, with a message naming the path, when:

- the directory exists but is not a registered worktree (a stray or empty
  directory);
- `HEAD` there is on a branch or at a different commit, including when `--at`
  is omitted and the main branch has moved. Reusing a stale base would
  silently give wrong review results; the message says to remove it with
  `git worktree remove --force PATH`.

Update the `worktree detached` entry in `docs/plan/cli.md`, which now says
existing directories are not reused, and the `worktree` command docstring in
`src/chitty/cli.py`.

No property test: the cases are a small fixed set of worktree states, each tested.

Out of scope: `scripts/release.sh` (it checks for the directory itself before
calling Chitty), `worktree plan` and `worktree hotfix`.

## Acceptance Criteria

- [ ] New test `tests/test_worktree_command.py::test_detached_reuses_matching_worktree`: running `chitty worktree detached x --at main~1` twice prints the same path and exits 0 both times, the second run runs setup again and keeps an uncommitted file in the worktree, and `git worktree list --porcelain` is unchanged by the second run.
- [ ] New test `tests/test_worktree_command.py::test_detached_refuses_mismatched_worktree`, parametrized over two states of `.worktrees/detached-x`, each then rerun as `chitty worktree detached x` with no `--at` (so main): created by `chitty worktree detached x --at main~1` (as if main had moved since); and created by `chitty worktree detached x` then switched with `git -C <path> switch -c side` (a branch at the matching commit). Each rerun exits 1 with no stdout, stderr contains the path and `git worktree remove --force`, and `HEAD` and the branch there are unchanged. Remove the `("detached", "existing")` case from `test_detached_refuses`, which the reuse test replaces.
- [ ] Regression tests: `tests/test_worktree_command.py::test_detached_refuses_empty_directory`, `tests/test_worktree_command.py::test_detached_creates_and_sets_up`.

## History

- 2026-12-12T11:17:56Z plucky-zinc-wren → backlog
- 2026-12-12T11:17:56Z plucky-zinc-wren: changed notes
- 2026-12-12T11:20:15Z plucky-zinc-wren: changed title, priority
- 2026-12-12T11:20:15Z plucky-zinc-wren backlog → to-plan
- 2026-12-12T11:20:24Z plucky-zinc-wren: renumbered from TASK-D6WJJE
- 2026-12-12T12:09:42Z plan-loop: changed owner
- 2026-12-12T12:09:42Z plan-loop to-plan → planning
- 2026-12-12T12:10:21Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-12T12:10:28Z plan-loop: changed description
- 2026-12-12T12:10:29Z plan-loop planning → cold-read
- 2026-12-12T12:10:50Z plan-loop: cold read
- 2026-12-12T12:10:52Z plan-loop cold-read → planning
- 2026-12-12T12:10:58Z plan-loop: changed description, acceptance criteria
- 2026-12-12T12:11:02Z plan-loop planning → cold-read
- 2026-12-12T12:11:24Z plan-loop: cold read
- 2026-12-12T12:11:26Z plan-loop cold-read → planning
- 2026-12-12T12:11:33Z plan-loop: changed acceptance criteria
- 2026-12-12T12:11:35Z plan-loop planning → cold-read
- 2026-12-12T12:11:54Z plan-loop: cold read
- 2026-12-12T12:11:55Z plan-loop cold-read → planning
- 2026-12-12T12:12:03Z plan-loop: changed acceptance criteria
- 2026-12-12T12:12:03Z plan-loop planning → to-approve
- 2026-12-14T18:24:15Z zesty-ochre-toad: changed owner
- 2026-12-14T21:09:48Z human to-approve → todo
