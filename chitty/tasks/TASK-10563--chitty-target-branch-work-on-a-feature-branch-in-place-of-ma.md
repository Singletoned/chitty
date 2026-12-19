---
title: '`chitty target BRANCH`: work on a feature branch in place of `main_branch`'
status: done
labels:
  - epic:mr-workflow
  - needs-minor
created: 2026-12-19
moved_from: TASK-FWJZ32
---

## Description

In other people's repositories, work reaches `main` through a merge request: reviewed tickets collect on a feature branch, which someone else merges. Design: `docs/plan/merge-requests.md`.

Add `chitty target`, run in the main checkout:

- `chitty target BRANCH` creates `BRANCH` from `main_branch` if missing (printing `created branch <BRANCH> from <main_branch>` on stderr), checks it out in the main checkout, and records it as `chitty.target` in the repository's local Git config (`git config --local`; global config is never read).
- `chitty target` prints the target, or `none`.
- `chitty target --clear` removes the record and checks out `main_branch`.
- Setting or clearing refuses, changing nothing, when the main checkout has uncommitted tracked changes or `git check-ref-format --branch <BRANCH>` rejects the name or prints a different one (shorthand such as `@{-1}`).

While a target is recorded, it is the working base in place of `main_branch` wherever chitty uses that setting, from the main checkout or a linked worktree: ticket numbering, reading and writing tickets, the base for ticket, `plan/` and `hotfix/` branches, rebases, landing, and merged-branch cleanup. Extend the existing `_main_branch()` accessor in `store.py` to return it, and make the callers that read `config.main_branch` directly for these jobs (`run.py`, `land.py`, `check.py`, `inbox.py`) use that accessor. The configured `main_branch` keeps its value: a later ticket uses it as the branch merge requests go into.

If the recorded target branch no longer exists, commands that need the working base fail saying to run `chitty target --clear`.

Document the command in `docs/plan/cli.md`.

The runner's check that the main checkout is on the working base (`run.py:1693`) uses the accessor.

Out of scope: pushing and merge requests, per-ticket targets, warnings about in-flight tickets, and an MCP tool.

## Acceptance Criteria

- [ ] With `chitty target feature/x` set and `main` and `feature/x` diverged (each holds a ticket and a code commit the other lacks), tests in `tests/test_target_branch.py` (structure is the worker's choice) show each of these acts on `feature/x`, not `main`: numbering a ticket added in the main checkout (sequential, counting `feature/x`'s ticket); `chitty show` and `chitty edit` of the ticket only `feature/x` holds; the base of `chitty worktree task`, `plan` and `hotfix`, with `hotfix` also run from inside a linked worktree; `chitty land` of a reviewed ticket (moves `feature/x`, leaves `main`); the runner rebasing a work branch onto a new `feature/x` commit and landing a passed review, with a stub agent; and merged-branch cleanup removing a ticket branch merged into `feature/x`.
- [ ] `chitty target feature/x` creates a missing `feature/x` from `main` with the message and checks it out; `chitty target` prints `feature/x`, also while the checkout is dirty; an existing `feature/x` ahead of `main` keeps its tip; after `chitty target --clear` the main checkout is on `main` and a landing moves `main` again. A test in `tests/test_target_branch.py` shows it.
- [ ] A `chitty.target` set only in global Git config is ignored. A test in `tests/test_target_branch.py` shows it.
- [ ] After `chitty target feature/x`, switching the main checkout to `main` with Git and deleting `feature/x` makes `chitty land` and `chitty add` each fail with a message naming `chitty target --clear`; `chitty target --clear` then succeeds and `chitty add` numbers against `main`. A test in `tests/test_target_branch.py` shows it.
- [ ] With uncommitted tracked changes in the main checkout, or with the name `bad..name` or `@{-1}` (with checkout history, so Git would expand it), `chitty target` exits non-zero and changes neither the checkout nor the Git config. A test in `tests/test_target_branch.py` shows both.

## Plan

Strengthen integration tests with independently diverged main and target histories, distinct ticket IDs and code commits; verify numbering, worktree bases, landing, runner rebase and cleanup against both branches, then run checks.

## Notes

### 2026-12-19T22:23:55Z nimble-coral-eel

The new diverged-worktree test initially compared each HEAD with the base tip; task worktree creation makes a claim commit, so the assertion was corrected to require the target tip as an ancestor.

### 2026-12-19T22:27:40Z nimble-coral-eel

make test: 2200 tests and 769 subtests passed, but coverage floor failed at 93.8716% versus 93.8870%; adding focused coverage before retrying the full check.

### 2026-12-19T22:42:34Z lively-hazel-falcon

Review failed (tests): The required divergent-branch scenarios do not establish that each operation chooses the target rather than main.
1: fail - In `test_diverged_target_ticket_and_worktree_bases`, both branches' only ticket is `TASK-1`, so `TASK-2` does not distinguish numbering against main from numbering against the target. The runner, reviewed-ticket landing and cleanup tests do not create the required divergent main and target histories with distinct tickets and code commits. Give the two branches different ticket IDs and code commits, and exercise each listed operation against that divergence, asserting which branch moves or supplies the data. The current target suite passes (`.venv/bin/pytest -q tests/test_target_branch.py`: 12 passed), but does not prove these required distinctions.
2: pass - Lifecycle and clear-then-land tests passed; the baseline with the new tests applied failed because `target` did not exist.
3: pass - Global-only configuration test passed; baseline failed because `target` did not exist.
4: pass - Missing-target and recovery test passed; baseline failed because `target` did not exist.
5: pass - Invalid names, tracked changes and dirty clear tests passed; baseline failed because `target` did not exist.
Baseline: applied `tests/test_target_branch.py` to detached merge base `9fa64ec12` and ran `PYTHONPATH=<base>/src:<base> <worktree>/.venv/bin/python -m pytest -q tests/test_target_branch.py --override-ini=addopts=`: 12 failed, including `No such command 'target'`. `make check` passed.

### 2026-12-19T23:09:28Z golden-khaki-puffin

Reviewed: Target branch implementation and complete diff reviewed; make check passed. The target suite passed (12 tests); applying it to merge base 9fa64ec12 yielded 12 failures, including No such command 'target'.
1: pass - Diverged target tests cover numbering, show/edit, all worktree bases, manual and runner landing, rebase and cleanup; main remains unchanged.
2: pass - Lifecycle and clear-then-land tests exercise creation, dirty display, existing tip and restored main landing.
3: pass - Global-only target test verifies it is ignored.
4: pass - Missing-target test verifies add and land errors and clear recovery.
5: pass - Invalid names and tracked dirty checkout tests verify refusal without switching or recording a target.

## Summary

Strengthened target integration tests with divergent main and feature histories, distinct ticket numbering and code commits across ticket operations, worktree bases, manual and runner landing, rebase and cleanup. make check and make test passed (2209 tests, 769 subtests; 93.93% coverage). Prior review recorded baseline failures without target implementation.

## History

- 2026-12-19T20:46:58Z witty-umber-adder → cold-read
- 2026-12-19T20:47:18Z witty-umber-adder: cold read
- 2026-12-19T20:47:19Z witty-umber-adder cold-read → planning
- 2026-12-19T20:47:30Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T20:47:31Z witty-umber-adder planning → cold-read
- 2026-12-19T20:47:49Z witty-umber-adder: cold read
- 2026-12-19T20:47:50Z witty-umber-adder cold-read → planning
- 2026-12-19T20:48:04Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T20:48:05Z witty-umber-adder planning → cold-read
- 2026-12-19T20:48:29Z witty-umber-adder: cold read
- 2026-12-19T20:48:30Z witty-umber-adder cold-read → planning
- 2026-12-19T20:48:42Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T20:48:43Z witty-umber-adder planning → cold-read
- 2026-12-19T20:49:07Z witty-umber-adder: cold read
- 2026-12-19T20:49:08Z witty-umber-adder cold-read → planning
- 2026-12-19T20:49:31Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T20:49:33Z witty-umber-adder planning → cold-read
- 2026-12-19T20:50:00Z witty-umber-adder: cold read
- 2026-12-19T20:50:02Z witty-umber-adder cold-read → planning
- 2026-12-19T20:50:19Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T20:50:21Z witty-umber-adder planning → cold-read
- 2026-12-19T20:50:57Z witty-umber-adder: cold read
- 2026-12-19T20:50:59Z witty-umber-adder cold-read → planning
- 2026-12-19T20:51:08Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T20:51:09Z witty-umber-adder planning → cold-read
- 2026-12-19T20:51:42Z witty-umber-adder: cold read
- 2026-12-19T20:51:43Z witty-umber-adder cold-read → planning
- 2026-12-19T20:51:50Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T20:51:52Z witty-umber-adder planning → cold-read
- 2026-12-19T20:52:22Z witty-umber-adder: cold read
- 2026-12-19T20:52:23Z witty-umber-adder cold-read → planning
- 2026-12-19T20:52:32Z witty-umber-adder: changed description, acceptance criteria
- 2026-12-19T20:52:32Z witty-umber-adder planning → todo
- 2026-12-19T20:55:09Z witty-umber-adder: renumbered from TASK-FWJZ32
- 2026-12-19T22:15:36Z nimble-coral-eel todo → doing
- 2026-12-19T22:20:36Z nimble-coral-eel: ran work with agent_command
- 2026-12-19T22:20:49Z nimble-coral-eel: wrote the plan
- 2026-12-19T22:23:55Z nimble-coral-eel: changed notes
- 2026-12-19T22:27:40Z nimble-coral-eel: changed notes
- 2026-12-19T22:31:46Z nimble-coral-eel: changed summary
- 2026-12-19T22:34:40Z nimble-coral-eel: changed owner
- 2026-12-19T22:34:40Z nimble-coral-eel doing → review
- 2026-12-19T22:40:47Z lively-hazel-falcon: ran review with agent_command
- 2026-12-19T22:42:34Z lively-hazel-falcon: changed acceptance criteria, notes
- 2026-12-19T22:42:34Z lively-hazel-falcon review → doing
- 2026-12-19T22:54:16Z plucky-ebony-jay: ran work with agent_command
- 2026-12-19T22:54:29Z plucky-ebony-jay: wrote the plan
- 2026-12-19T23:03:39Z plucky-ebony-jay: changed owner, summary
- 2026-12-19T23:03:39Z plucky-ebony-jay doing → review
- 2026-12-19T23:08:16Z golden-khaki-puffin: ran review with agent_command
- 2026-12-19T23:09:28Z golden-khaki-puffin: changed notes
- 2026-12-19T23:09:28Z golden-khaki-puffin review → done
