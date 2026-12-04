---
title: Land `hotfix/` branches with `chitty land`
status: done
labels:
  - epic:TASK-10260
created: 2026-12-03
moved_from: TASK-R3RR4J
---

## Description

`chitty worktree hotfix <name>` makes a `hotfix/<name>` branch, but `chitty land` refuses it: `land_branch` in `src/chitty/run.py` hands every branch that is not `task-` to `land.land` (`src/chitty/land.py`), which raises `landing requires a plan/ or task- branch`. So people and agents rebase, run the checks and fast-forward `main` by hand, the step that failed unnoticed on ticket branches before `TASK-10075`.

Make `land_branch` land a `hotfix/` branch through the same steps the runner uses for a code-changing ticket in `_land_locked`, under the landing lock:

- refuse a dirty main checkout, a main checkout not on `main`, uncommitted changes in the worktree, and a branch with no commits ahead of `main`;
- the `chitty.toml`, managed `AGENTS.md` block and `protected_paths` guards;
- rebase onto `main`, the configured `setup`, the landing check (`landing_command(check, landing_check)`), renumber provisional tickets and fast-forward `main`, with the same retries when `main` moves;
- remove the worktree and branch afterwards, as for tickets.

`setup` and `check` must be configured, as `land_branch` already requires for ticket branches. Print `landed hotfix/<name>`.

Skip the ticket-only steps: the ticket lookup and `done` status check, `git.add_task_trailers` and `git.squash_bookkeeping`. Hotfix commits land as written.

Share one landing path, with no second copy of the retry loop: move the guards, retry loop and clean-up out of `_land_locked` into a helper that takes the branch name, a label for messages, and `ticket: TaskId | None`. With `None` it skips the ticket-only steps above and the early `return True` cases for a missing branch or worktree. `_land(main_repo, worktree, action, setup, check)` keeps its signature, which many tests call, and passes the ticket. The function is about 140 lines now, so split it into focused helpers as you go.

Then edit the sentence in `src/chitty/guide.md` that ends "(`chitty land` does this for a `plan/` branch)" to say `chitty land` does this for both, and replace "Nothing treats `hotfix/` specially yet;" in `docs/plan/pipeline-and-feedback.md` with the new behaviour. Do not edit `AGENTS.md` (the main checkout updates its managed block later).

Out of scope: `plan/` and `task-` landing behaviour; removing old `hotfix/` branches (`TASK-10306` covers `plan/` only).

No property test: the inputs are Git repository states with a small fixed set of cases, listed in the criteria.

## Acceptance Criteria

- [x] New test `tests/test_land.py::test_land_hotfix_branch`: in a `hotfix/<name>` worktree with one commit changing a non-ticket file, `chitty land` prints `landed hotfix/<name>`, `main` then contains that file, the commit message has no `Task:` trailer, and the worktree and branch are gone.
- [x] New test `tests/test_land.py::test_land_hotfix_branch_refuses`, with a subtest for each cause and the text its output must contain: an uncommitted change in the worktree (`uncommitted changes`); a committed change to a path that `main`'s `chitty.toml` lists in `protected_paths` (`protected files`); and a failing landing check (`landing check exited`), made by committing `check = "false"` to `chitty.toml` on `main` before the worktree is made, with `landing_check` unset. Each `chitty land` exits 1 and leaves `main`, the branch and the worktree in place.

## Plan

Share the locked code-branch landing pipeline between tickets and hotfixes, preserving ticket-only operations; add fixed Git-state tests, update the guide and design note, and run checks.

## Notes

### 2026-12-04T21:44:12Z tidy-indigo-crane

The new hotfix tests failed before the fix: landing refused the branch instead of performing the requested operation or guard.

### 2026-12-04T21:51:57Z kind-maroon-kestrel

Reviewed: Shared landing pipeline and complete diff inspected; make check and tests/test_land.py pass.
1: pass - test_land_hotfix_branch passes; on merge base with branch tests applied it fails with "landing requires a plan/ or task- branch".
2: pass - test_land_hotfix_branch_refuses passes all three subtests; on merge base each fails with "landing requires a plan/ or task- branch" instead of the expected guard message.

## Summary

Hotfix branches now use the shared locked code landing pipeline, preserving commits and applying guards, checks, retries and cleanup. Added landing and refusal tests and updated the guide and design note. make check and make test passed.

## History

- 2026-12-03T20:26:13Z plan-loop → to-plan
- 2026-12-03T20:26:45Z plan-loop: renumbered from TASK-R3RR4J
- 2026-12-04T09:26:10Z plan-loop: changed owner
- 2026-12-04T09:26:10Z plan-loop to-plan → planning
- 2026-12-04T09:27:31Z plan-loop: changed description, acceptance criteria
- 2026-12-04T09:27:35Z plan-loop: changed acceptance criteria
- 2026-12-04T09:27:40Z plan-loop planning → cold-read
- 2026-12-04T09:28:27Z plan-loop: changed description, acceptance criteria
- 2026-12-04T09:28:27Z plan-loop cold-read → planning
- 2026-12-04T09:28:34Z plan-loop planning → to-approve
- 2026-12-04T19:55:37Z human: changed owner
- 2026-12-04T19:55:37Z human to-approve → todo
- 2026-12-04T21:40:36Z tidy-indigo-crane todo → doing
- 2026-12-04T21:42:44Z tidy-indigo-crane: wrote the plan
- 2026-12-04T21:44:12Z tidy-indigo-crane: changed notes
- 2026-12-04T21:46:38Z tidy-indigo-crane: changed summary
- 2026-12-04T21:48:19Z tidy-indigo-crane: changed owner
- 2026-12-04T21:48:19Z tidy-indigo-crane doing → review
- 2026-12-04T21:51:57Z kind-maroon-kestrel: changed notes; ticked acceptance criteria
- 2026-12-04T21:51:57Z kind-maroon-kestrel review → done
