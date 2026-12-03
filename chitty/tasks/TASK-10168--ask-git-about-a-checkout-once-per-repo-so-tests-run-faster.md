---
title: Ask Git about a checkout once per `Repo`, so tests run faster
status: done
labels:
  - epic:TASK-10152
created: 2026-12-01
moved_from: TASK-YYMS94
---

## Description

Each Git process costs 5–10 ms, and Git is where most slow-test time goes. A profile of the 11 test files with the most slow tests (2026-12-03, run one after another) found about 45,000 Git processes. 20,924 of them were `git rev-parse`, taking 179 s of 562 s. Most ask the same questions about the same directory: is it a repository, is it a linked worktree, where is the main checkout? `Repo` forgets the answers after every write (`Repo._invalidate`), and many methods call `git.is_repository(self.root)` directly.

A rougher trial, which remembered the three answers everywhere until another `Repo` was opened, cut `git rev-parse` calls in those files to 9,415. A trial of exactly the change below passed all 1,487 tests. Real commands get faster too.

In `src/chitty/store.py`:

- Keep the answers for the life of the `Repo`; `_invalidate` must not clear them. Add `_is_linked_worktree()` and `_main_checkout()` beside `_is_repository()`, each asking Git on first use. Call `_main_checkout()` only in a linked worktree, as now. Remember only answers, never exceptions. This is safe because they cannot change while a command runs: the CLI and MCP open a `Repo` per call, and `chitty run` opens a new one for each ticket worktree.
- Use these in every `Repo` method that calls `git.is_repository(self.root)`, `git.is_linked_worktree(self.root)` or `git.main_checkout(self.root)`.
- Split `git.current_branch`: a new `git.checked_out_branch(root)` runs `git branch --show-current` without first checking for a repository, and `git.current_branch` calls it after its check. `Repo._current_branch` returns `None` when `_is_repository()` is false, else calls `checked_out_branch`.

`_main_branch` must still reread the main checkout's configuration after `_invalidate`.

Out of scope: the direct `git.current_branch` calls in the renumbering methods; functions outside `Repo` (`init_repo`, `land.py`, `run.py`, `locks.py`, `config.py`), and caching branch tips or anything else Git can change during a command.

## Acceptance Criteria

- [x] New property test `tests/test_checkout_facts.py::test_asks_git_once` (Hypothesis; vary the checkout, main or linked worktree, and a sequence of `add`, `edit`, `find` and `tasks` on one `Repo`, `autocommit` on). Create worktrees and the `Repo` before counting. Counted with `support.wrapped_git`, with that `Repo`'s root: `is_linked_worktree` and `main_checkout` are each called at most once, and `is_repository` at most twice (`config.git_common_dir` asks once too). It fails without the change.
- [x] `mkdir -p tmp; rm -f tmp/trace; GIT_TRACE=$PWD/tmp/trace .venv/bin/pytest -q -n 0 tests/test_next.py::test_run_cases && grep -c 'built-in: git rev-parse' tmp/trace` prints under 400 (475 without the change, 331 in the trial).
- [x] Regression tests: `make test` passes, including `tests/test_list_performance.py`, `tests/test_git.py` and `tests/test_autocommit_requires_git.py`.

## Plan

Add a property test counting Git checkout-fact calls across writes in main and linked checkouts, verify it fails, then cache immutable checkout facts per Repo and split branch lookup. Run the trace benchmark and full checks and tests.

## Notes

### 2026-12-03T14:47:07Z zesty-bronze-falcon

Before the fix, test_asks_git_once failed on two adds in the main checkout: is_repository was called 15 times and is_linked_worktree 6 times.

### 2026-12-03T15:01:00Z tidy-bronze-adder

Reviewed: implementation and complete diff inspected; make check passed.
1: pass - make test passed the property test; on merge-base with the new test, PYTHONPATH="$dir/src:$dir" .venv/bin/pytest -q -n 0 tests/test_checkout_facts.py::test_asks_git_once failed with 15 is_repository and 6 is_linked_worktree calls for two adds.
2: pass - specified GIT_TRACE pytest command passed and grep counted 331 rev-parse calls.
3: pass - make test: 1522 passed, 820 subtests passed.

## Summary

Cached immutable checkout facts per Repo and split unchecked branch lookup. The property test failed before the fix (15 repository and 6 linked-worktree checks for two adds); main checkout configuration still refreshes after writes. Git trace: 331 rev-parse calls. make check and make test passed (1522 tests).

## History

- 2026-12-01T15:09:35Z plan-loop → to-plan
- 2026-12-01T15:09:43Z plan-loop: changed dependencies, description
- 2026-12-01T15:09:49Z plan-loop: renumbered from TASK-YYMS94
- 2026-12-03T11:44:51Z plan-loop: changed owner
- 2026-12-03T11:44:51Z plan-loop to-plan → planning
- 2026-12-03T12:35:08Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-03T12:35:32Z plan-loop planning → cold-read
- 2026-12-03T12:41:03Z plan-loop: changed description, acceptance criteria
- 2026-12-03T12:41:03Z plan-loop cold-read → planning
- 2026-12-03T12:41:32Z plan-loop planning → cold-read
- 2026-12-03T12:43:00Z plan-loop: changed description
- 2026-12-03T12:43:00Z plan-loop cold-read → planning
- 2026-12-03T12:43:02Z plan-loop planning → cold-read
- 2026-12-03T12:43:05Z plan-loop cold-read → to-approve
- 2026-12-03T14:26:22Z human: changed owner
- 2026-12-03T14:26:22Z human to-approve → todo
- 2026-12-03T14:42:28Z zesty-bronze-falcon todo → doing
- 2026-12-03T14:44:39Z zesty-bronze-falcon: wrote the plan
- 2026-12-03T14:47:07Z zesty-bronze-falcon: changed notes
- 2026-12-03T14:52:38Z zesty-bronze-falcon: changed summary
- 2026-12-03T14:54:27Z zesty-bronze-falcon doing → review
- 2026-12-03T15:01:00Z tidy-bronze-adder: changed notes; ticked acceptance criteria
- 2026-12-03T15:01:00Z tidy-bronze-adder review → done
