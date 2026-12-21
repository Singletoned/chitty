---
title: '`chitty init` on a feature branch records it as `main_branch`'
status: done
labels:
  - bug
priority: high
created: 2026-12-21
moved_from: TASK-MQCQHZ
---

## Description

The first `chitty init` in a repository writes the main checkout's current branch as `main_branch` in the new `chitty.toml` whenever that branch is not `main` (`init_repo` in `src/chitty/store.py`). Run on a feature branch, it records the feature branch even though `main` exists. The runner then lands tickets on the feature branch. This happened in `strigil` with `fix-pneumatic-notes`.

Choose `main_branch` for a new config with the first rule that gives a branch:

1. the branch `refs/remotes/origin/HEAD` points to, if that remote-tracking branch exists;
2. the main checkout's current branch, if it is `main` or `master`;
3. `main`, then `master`, if it exists locally or on `origin`;
4. the main checkout's current branch.

As today, write the setting only when the choice is not `main`, and write nothing outside Git or when no rule gives a branch. Read local refs only; do not contact the remote. Make the choice in a pure function that takes these facts as arguments.

Update the `main_branch` comment in `docs/plan/config.md`, and the two tests in `tests/test_cli.py` that contradict the rules: `test_init_writes_main_branch_for_new_non_main_repository` fakes a `master` branch outside Git, so give it a real repository; `test_init_does_not_write_main_branch_on_main_or_detached_head` says a detached `HEAD` never gives a value, which now holds only when rules 1 and 3 give nothing or `main`.

Decisions:

- `init` still runs on a feature branch: first-time setup on a branch is allowed (`TASK-10127`).
- The chosen branch may exist only on `origin`, for example in a clone made with `git clone -b feature/x`. Commands that need it locally then fail with an error naming it, until the user checks it out. That is better than silently landing on the feature branch, so `init` creates no branch and needs no extra handling.
- No `chitty check` warning. Some repositories use another main branch on purpose (`tiro` does), and would be warned on every check.

Out of scope: existing configs, whose handling stays as it is; telling the user about a mismatch (a separate ticket depends on this one), and which commands `chitty --help` lists.

## Acceptance Criteria

- [x] A Hypothesis property test, `tests/test_init_main_branch.py::test_default_branch_choice`, calls the pure function with varied `origin/HEAD` (including none and one whose branch no longer exists), current branch (including none), local branches and `origin` branches, and shows that the result is always the branch given by the first of the four rules that applies, or none.
- [x] `tests/test_init_main_branch.py::test_init_on_feature_branch` uses real Git repositories with the main checkout on `feature/x`, and shows what `chitty init` writes in each case: a local `main` gives no `main_branch`; `origin/HEAD` pointing to an existing `origin/trunk` gives `main_branch = "trunk"`; `origin/HEAD` pointing to a remote-tracking branch that no longer exists, with a local `main`, gives no `main_branch`; no `origin/HEAD`, with `master` only on `origin`, gives `main_branch = "master"`.
- [x] Regression tests: `tests/test_init_workflow.py::test_init_records_nondefault_main_checkout_branch` (rule 4 uses the main checkout's branch, not the linked worktree's) and `tests/test_cli.py::test_init_does_not_add_main_branch_to_existing_config` pass.

## Plan

Gather local Git refs and main checkout branch, choose the default with a pure priority function, and cover the rules with property and real-repository tests. Update existing tests and config guidance, then run checks and tests.

## Notes

### 2026-12-21T22:06:47Z kind-lilac-adder

Before the fix, all four real-repository feature-branch cases failed: init chose feature/x instead of the expected branch. After the fix, the focused tests and make test pass (2287 tests, 789 subtests); make check passes.

### 2026-12-21T22:19:20Z friendly-ginger-jay

Reviewed: branch selection follows the specified priority; complete diff inspected.
1: pass - focused pytest passes; on the merge base the new function is absent, and a baseline stub returning the current branch fails the property with origin={main}, current=None.
2: pass - focused pytest passes all four real-Git cases; on the merge base with the baseline stub, pytest fails all four, recording feature/x instead of the expected branch.
3: pass - both named regression tests pass in focused pytest. make check passes.

## Summary

Init chooses the integration branch from origin HEAD, current main/master, local or origin main/master, then the main checkout branch. Added property and real-Git coverage and updated configuration guidance.

## History

- 2026-12-21T20:41:49Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:50Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:35Z quick-zinc-ibis: changed title, labels, priority
- 2026-12-21T20:47:35Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-MQCQHZ
- 2026-12-21T21:00:51Z plan-loop to-plan → planning
- 2026-12-21T21:02:12Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-21T21:02:14Z plan-loop planning → cold-read
- 2026-12-21T21:02:45Z plan-loop: cold read
- 2026-12-21T21:02:46Z plan-loop cold-read → planning
- 2026-12-21T21:02:53Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:02:55Z plan-loop: changed acceptance criteria
- 2026-12-21T21:02:56Z plan-loop planning → cold-read
- 2026-12-21T21:03:21Z plan-loop: cold read
- 2026-12-21T21:03:22Z plan-loop cold-read → planning
- 2026-12-21T21:03:46Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:03:51Z plan-loop planning → cold-read
- 2026-12-21T21:05:22Z plan-loop: cold read
- 2026-12-21T21:05:24Z plan-loop cold-read → planning
- 2026-12-21T21:05:34Z plan-loop: changed description, acceptance criteria
- 2026-12-21T21:05:37Z plan-loop planning → cold-read
- 2026-12-21T21:06:48Z plan-loop: cold read
- 2026-12-21T21:06:49Z plan-loop cold-read → planning
- 2026-12-21T21:06:57Z plan-loop: changed description
- 2026-12-21T21:07:01Z plan-loop planning → cold-read
- 2026-12-21T21:07:42Z plan-loop: cold read
- 2026-12-21T21:07:43Z plan-loop cold-read → planning
- 2026-12-21T21:07:50Z plan-loop: changed description
- 2026-12-21T21:07:51Z plan-loop planning → cold-read
- 2026-12-21T21:08:27Z plan-loop: cold read
- 2026-12-21T21:08:28Z plan-loop cold-read → planning
- 2026-12-21T21:08:34Z plan-loop: changed acceptance criteria
- 2026-12-21T21:08:36Z plan-loop planning → cold-read
- 2026-12-21T21:08:54Z plan-loop: cold read
- 2026-12-21T21:08:55Z plan-loop cold-read → planning
- 2026-12-21T21:09:02Z plan-loop planning → to-approve
- 2026-12-21T21:42:10Z human to-approve → todo
- 2026-12-21T21:52:01Z kind-lilac-adder todo → doing
- 2026-12-21T21:57:24Z kind-lilac-adder: ran work with agent_command
- 2026-12-21T21:57:40Z kind-lilac-adder: wrote the plan
- 2026-12-21T22:06:47Z kind-lilac-adder: changed owner, notes, summary
- 2026-12-21T22:06:47Z kind-lilac-adder doing → review
- 2026-12-21T22:18:01Z friendly-ginger-jay: ran review with agent_command
- 2026-12-21T22:19:20Z friendly-ginger-jay: changed notes; ticked acceptance criteria
- 2026-12-21T22:19:20Z friendly-ginger-jay review → done
