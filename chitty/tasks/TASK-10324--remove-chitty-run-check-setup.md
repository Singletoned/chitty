---
title: Remove `chitty run --check-setup`
status: todo
labels:
  - epic:TASK-10260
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

## History

- 2026-12-04T11:29:33Z plan-loop → planning
- 2026-12-04T11:29:52Z plan-loop planning → cold-read
- 2026-12-04T11:30:47Z plan-loop cold-read → planning
- 2026-12-04T11:30:50Z plan-loop: changed description, acceptance criteria
- 2026-12-04T11:30:53Z plan-loop planning → to-approve
- 2026-12-04T11:31:15Z plan-loop: renumbered from TASK-M7PP9V
- 2026-12-04T19:58:44Z human: changed owner
- 2026-12-04T19:58:44Z human to-approve → todo
