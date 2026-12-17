---
title: 'Coverage floor: baseline from the merge base with `main`'
status: todo
priority: high
created: 2026-12-17
moved_from: TASK-DHMBSD
---

## Description

`make test` ends with `python -m chitty_dev.coverage_floor <tree> tmp/coverage.json` (`src/chitty_dev/coverage_floor.py`). It takes the baseline from the newest recorded tree in `git log --first-parent main`. A ticket branch that is behind `main` is then compared with coverage of code it does not contain. On 2026-12-17 TASK-10511 failed `chitty edit -s review` with `Coverage fell: 93.4603 < 93.4701` although it only added covered code; it passed after `git rebase main` and a second full run (about 7 minutes each).

Take the baseline from first-parent history starting at `git merge-base HEAD main` instead of `main`. On `main` itself, and in the runner's check after rebasing onto `main`, the merge base is the tip of `main`, so landing still compares with current `main`. With no `main` branch there is no baseline, as today. A `HEAD` that shares no history with `main` does not happen here; let `git merge-base` fail loudly. Records, keys and the printed line stay as they are.

Update the "Coverage floor" section of `scripts/README.md` to say the baseline is the newest recorded tree in the merge base's first-parent history.

Out of scope: changing what is recorded or when; `make thorough`.

## Acceptance Criteria

- [ ] New test `tests/test_coverage_floor.py::test_floor_ignores_main_commits_the_branch_lacks`, in a temporary Git repository as `test_floor` builds: record 90.0 on `main`, branch from that commit, then commit and record 95.0 on `main`. A new `src/` tree on the branch at 91.0 passes and prints `90.00%` as the baseline; at 89.0 it exits non-zero. It fails today because the baseline is 95.0. A fixed example: the module's pure part (`baseline`, `passes`) already has a property test, and the rest is Git history.
- [ ] Regression tests: `tests/test_coverage_floor.py`.

## History

- 2026-12-17T22:38:50Z able-silver-gannet → backlog
- 2026-12-17T22:38:51Z able-silver-gannet: changed notes
- 2026-12-17T22:39:16Z able-silver-gannet: changed title, description, acceptance criteria
- 2026-12-17T22:39:16Z able-silver-gannet backlog → planning
- 2026-12-17T22:39:18Z able-silver-gannet planning → cold-read
- 2026-12-17T22:39:33Z able-silver-gannet: cold read
- 2026-12-17T22:39:36Z able-silver-gannet cold-read → planning
- 2026-12-17T22:39:46Z able-silver-gannet: changed description
- 2026-12-17T22:39:48Z able-silver-gannet planning → cold-read
- 2026-12-17T22:40:05Z able-silver-gannet: cold read
- 2026-12-17T22:40:06Z able-silver-gannet cold-read → planning
- 2026-12-17T22:40:12Z able-silver-gannet: replaced notes
- 2026-12-17T22:40:12Z able-silver-gannet planning → todo
- 2026-12-17T22:40:14Z able-silver-gannet: renumbered from TASK-DHMBSD
- 2026-12-17T22:41:57Z able-silver-gannet: changed priority
