---
title: '`worktree detached` reuse: print the path'
status: done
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

- [x] New test `tests/test_worktree_command.py::test_detached_reuses_matching_worktree`: running `chitty worktree detached x --at main~1` twice prints the same path and exits 0 both times, the second run runs setup again and keeps an uncommitted file in the worktree, and `git worktree list --porcelain` is unchanged by the second run.
- [x] New test `tests/test_worktree_command.py::test_detached_refuses_mismatched_worktree`, parametrized over two states of `.worktrees/detached-x`, each then rerun as `chitty worktree detached x` with no `--at` (so main): created by `chitty worktree detached x --at main~1` (as if main had moved since); and created by `chitty worktree detached x` then switched with `git -C <path> switch -c side` (a branch at the matching commit). Each rerun exits 1 with no stdout, stderr contains the path and `git worktree remove --force`, and `HEAD` and the branch there are unchanged. Remove the `("detached", "existing")` case from `test_detached_refuses`, which the reuse test replaces.
- [x] Regression tests: `tests/test_worktree_command.py::test_detached_refuses_empty_directory`, `tests/test_worktree_command.py::test_detached_creates_and_sets_up`.

## Plan

Add fixed-state CLI tests first and verify reuse fails; identify registered worktrees using Git metadata, reuse only detached HEAD at the resolved commit, then update help and design documentation and run checks.

## Notes

### 2026-12-14T22:31:41Z plucky-lilac-jay

Before the fix, reuse failed because the directory existed; both mismatch cases failed because the removal instruction was absent. The older-state test initially lacked a parent commit; added one and confirmed its intended failure.

### 2026-12-14T22:37:44Z plucky-lilac-jay

make test: all 2023 tests and 767 subtests passed, but the coverage floor failed (93.3689% versus 93.3771% baseline); all changed run.py lines and branches are covered. make check and the 48 worktree tests passed.

### 2026-12-14T22:41:16Z open-khaki-heron

Runner error (check): check exited with status 2; output in `.chitty/check.log`

Worktree: `/Users/singletoned/src/singletoned/chitty/.worktrees/task-10477`

Log: `/Users/singletoned/src/singletoned/chitty/.git/chitty/run/TASK-10477-20261214223853981262Z.log`

Retry: fix the cause, then `chitty run --errors` starts a repair agent, which returns it to `review` or sets it to `blocked` with the reason.

### 2026-12-14T22:43:50Z zesty-navy-yellowhammer

Triage: the review ran all 2,023 tests and 767 subtests successfully;
only the coverage floor failed. The saved passing record for these same
source and test trees covered two more statements than the review run,
with identical branch coverage. The coverage variation is tracked in
`TASK-10505`; this ticket remains in `error` for runner repair.

### 2026-12-16T21:00:04Z vivid-ebony-yellowhammer

Repair: the preserved `.chitty/check.log` records `make check test` passing on this branch (2,024 tests and 767 subtests; coverage floor passed). Re-ran `make check` successfully. No code changes were needed; the intermittent coverage variation remains tracked in TASK-10505.

### 2026-12-16T21:09:00Z nimble-navy-adder

Reviewed: Matching detached worktrees are reused safely; mismatches are refused.
1: pass - test_detached_reuses_matching_worktree passes; on the merge base with branch tests applied it fails with "worktree directory already exists".
2: pass - test_detached_refuses_mismatched_worktree passes in both states; on the merge base both fail because removal guidance is absent. The obsolete case is removed.
3: pass - both regression tests pass in .venv/bin/pytest -q tests/test_worktree_command.py (48 passed). make check passes.

## Summary

Matching detached worktrees are reused with setup rerun and files preserved; mismatches are refused with removal guidance. Added fixed-state CLI tests and updated help and design documentation. Full suite passes, but its coverage floor fails against the recorded main baseline as noted.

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
- 2026-12-14T22:28:05Z plucky-lilac-jay todo → doing
- 2026-12-14T22:30:41Z plucky-lilac-jay: ran work with agent_command
- 2026-12-14T22:30:57Z plucky-lilac-jay: wrote the plan
- 2026-12-14T22:31:41Z plucky-lilac-jay: changed notes
- 2026-12-14T22:37:44Z plucky-lilac-jay: changed owner, notes, summary
- 2026-12-14T22:37:44Z plucky-lilac-jay doing → review
- 2026-12-14T22:41:16Z open-khaki-heron: changed notes
- 2026-12-14T22:41:16Z open-khaki-heron review → error
- 2026-12-14T22:43:50Z zesty-navy-yellowhammer: changed notes
- 2026-12-16T20:55:55Z vivid-ebony-yellowhammer: ran work with agent_command
- 2026-12-16T21:00:04Z vivid-ebony-yellowhammer: changed owner, notes
- 2026-12-16T21:00:04Z vivid-ebony-yellowhammer error → review
- 2026-12-16T21:07:40Z nimble-navy-adder: ran review with agent_command
- 2026-12-16T21:09:00Z nimble-navy-adder: changed notes; ticked acceptance criteria
- 2026-12-16T21:09:00Z nimble-navy-adder review → done
