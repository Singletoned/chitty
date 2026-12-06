---
title: Remove `chitty run --check-setup`
status: planning
labels:
  - epic:TASK-10260
owner: plan-loop
created: 2026-12-04
moved_from: TASK-M7PP9V
---

## Description

The person decided (2026-12-04) to remove `chitty run --check-setup`, added by `TASK-10217` in commit `298c2daeb`. It would run only when an agent sets up the runner in a new repository, a few times a year at most. Every `chitty run` already runs `setup` and `check` in a fresh ticket worktree. The missing-file case it caught gets a warning in `chitty worktree` instead (`TASK-10325`).

Run `git revert 298c2daeb` (it applies cleanly on `main` as of 2026-12-04). That removes the option from `src/chitty/cli.py`, `check_setup` and `_check_setup_command` from `src/chitty/run.py`, `tests/test_check_setup.py`, and the text in `README.md` and `docs/plan/next-action-and-runner.md`. If `main` has moved and it conflicts, remove those same things by hand.

The option was never in a release (`git tag --contains 298c2daeb` prints nothing), so no `needs-minor`. It need not wait for `TASK-10325`: nobody uses the option yet.

No new test: this removes code, and the suite covers what remains.

Out of scope: the setup guide, which never mentioned the option; `chitty worktree`.

## Acceptance Criteria

- [ ] `rg -n 'check-setup|check_setup\b|check_runner_setup|_check_setup_command' src tests README.md docs` finds nothing, and `chitty run --check-setup` exits 2 with `No such option`.
- [ ] Regression tests: `make check test` passes.

## Plan

Revert the original check-setup feature, resolve any subsequent changes if necessary, then verify the removed option and run the existing checks and tests.

## Notes

### 2026-12-04T22:55:50Z witty-indigo-heron

The revert conflicts with subsequent changes; resolved by removing the feature while preserving later work. Criterion 1 conflicts with existing runner argument forwarding: `src/chitty/cli.py` uses `ignore_unknown_options` and forwards unknown options to the agent, so after the removal `chitty run --check-setup` starts a run instead of exiting 2. During verification this inadvertently selected TASK-10325; its agent exited 1 without committing and the runner restored it to todo. `make check test` passes (1600 tests). Decision needed: accept forwarding as the existing contract, or change runner argument parsing to reject unknown options unless passed after `--` (a broader behavior change requiring tests and documentation).

### 2026-12-04T22:55:58Z witty-indigo-heron

Criterion 1 conflicts with existing runner argument forwarding: `src/chitty/cli.py` uses `ignore_unknown_options` and forwards unknown options to the agent, so after the removal `chitty run --check-setup` starts a run instead of exiting 2. Decide whether to accept forwarding as the existing contract, or change runner argument parsing to reject unknown options unless passed after `--` (a broader behavior change requiring tests and documentation). The removal is committed and `make check test` passes.

### 2026-12-06T10:59:32Z witty-silver-jay

The branch was removed when the ticket was sent back. The removal is commit `170ba36d0` (`Remove runner setup check feature`), which passed `make check test`: start from `main` and `git cherry-pick 170ba36d0` if it still fits.

## History

- 2026-12-04T11:29:33Z plan-loop → planning
- 2026-12-04T11:29:52Z plan-loop planning → cold-read
- 2026-12-04T11:30:47Z plan-loop cold-read → planning
- 2026-12-04T11:30:50Z plan-loop: changed description, acceptance criteria
- 2026-12-04T11:30:53Z plan-loop planning → to-approve
- 2026-12-04T11:31:15Z plan-loop: renumbered from TASK-M7PP9V
- 2026-12-04T19:58:44Z human: changed owner
- 2026-12-04T19:58:44Z human to-approve → todo
- 2026-12-04T22:48:40Z witty-indigo-heron todo → doing
- 2026-12-04T22:50:41Z witty-indigo-heron: wrote the plan
- 2026-12-04T22:55:50Z witty-indigo-heron: changed notes
- 2026-12-04T22:55:58Z witty-indigo-heron: changed owner, notes
- 2026-12-04T22:55:58Z witty-indigo-heron doing → to-plan
- 2026-12-06T10:59:32Z witty-silver-jay: changed notes
- 2026-12-06T13:14:28Z plan-loop: changed owner
- 2026-12-06T13:14:28Z plan-loop to-plan → planning
