---
title: Remove `chitty run --check-setup`
status: done
labels:
  - epic:TASK-10260
  - needs-minor
created: 2026-12-04
moved_from: TASK-M7PP9V
---

## Description

The person decided (2026-12-04) to remove `chitty run --check-setup`, added by `TASK-10217` in commit `298c2daeb`. It would run only when an agent sets up the runner in a new repository, a few times a year at most. Every `chitty run` already runs `setup` and `check` in a fresh ticket worktree. The missing-file case it caught gets a warning in `chitty worktree` instead (`TASK-10325`).

An earlier attempt already did the removal in commit `170ba36d0` (`Remove runner setup check feature`), which passed `make check test`. Start from `main` and run `git cherry-pick 170ba36d0`. As of 2026-12-06 it conflicts only in `src/chitty/cli.py`, in the `run` command: keep the later changes on `main` and drop the `--check-setup` option, its `check_setup` parameter, its usage check, its branch in the body and the `check_runner_setup` import. The commit also removes `check_setup` and `_check_setup_command` from `src/chitty/run.py`, `tests/test_check_setup.py`, and the text in `README.md` and `docs/plan/next-action-and-runner.md`.

After the removal, `chitty run --check-setup` does not fail: the `run` command passes unknown options to the agent (`ignore_unknown_options`), so it would start a real run. That is the existing contract and stays. Do not run it to verify the removal; use `chitty run --help`.

The option shipped in `v0.11.0` (2026-12-04), so the ticket carries `needs-minor`: a removed option. It need not wait for `TASK-10325`: the option is two days old and the runner covers the same ground.

No new test: this removes code, and the suite covers what remains.

Out of scope: the setup guide, which never mentioned the option; `chitty worktree`; how `chitty run` treats unknown options.

## Acceptance Criteria

- [x] `rg -n 'check-setup|check_setup\b|check_runner_setup|_check_setup_command' src tests README.md docs` finds nothing, and `chitty run --help` does not mention `--check-setup`.
- [x] Regression tests: `make check test` passes.

## Plan

Apply the earlier removal, preserve subsequent runner changes when resolving conflicts, then verify the search, help output, and full checks before review.

## Notes

### 2026-12-06T15:51:15Z youthful-bronze-falcon

Reviewed: Removal preserves subsequent runner changes.
1: pass - specified rg search returned no matches; .venv/bin/chitty run --help omits --check-setup.
2: pass - make check test passed: 1750 tests and 747 subtests, ruff and pyright clean.

## Summary

Removed the runner setup check option, implementation, tests and documentation; retained later plan mode changes. Search and run help confirm removal; make check test passes.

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
- 2026-12-06T13:15:04Z plan-loop: replaced notes; changed description, acceptance criteria; wrote the plan
- 2026-12-06T13:15:04Z plan-loop planning → cold-read
- 2026-12-06T13:15:50Z plan-loop: changed labels, description
- 2026-12-06T13:15:50Z plan-loop cold-read → planning
- 2026-12-06T13:15:53Z plan-loop planning → to-approve
- 2026-12-06T14:52:38Z human: changed owner
- 2026-12-06T14:52:38Z human to-approve → todo
- 2026-12-06T15:39:23Z mellow-pearl-jay todo → doing
- 2026-12-06T15:41:36Z mellow-pearl-jay: wrote the plan
- 2026-12-06T15:43:58Z mellow-pearl-jay: changed summary
- 2026-12-06T15:45:53Z mellow-pearl-jay: changed owner
- 2026-12-06T15:45:53Z mellow-pearl-jay doing → review
- 2026-12-06T15:51:15Z youthful-bronze-falcon: changed notes; ticked acceptance criteria
- 2026-12-06T15:51:15Z youthful-bronze-falcon review → done
