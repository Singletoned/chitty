---
title: 'Coverage floor: baseline from the merge base with `main`'
status: done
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

- [x] New test `tests/test_coverage_floor.py::test_floor_ignores_main_commits_the_branch_lacks`, in a temporary Git repository as `test_floor` builds: record 90.0 on `main`, branch from that commit, then commit and record 95.0 on `main`. A new `src/` tree on the branch at 91.0 passes and prints `90.00%` as the baseline; at 89.0 it exits non-zero. It fails today because the baseline is 95.0. A fixed example: the module's pure part (`baseline`, `passes`) already has a property test, and the rest is Git history.
- [x] Regression tests: `tests/test_coverage_floor.py`.

## Plan

Add a temporary Git history regression test and confirm it fails; start the first-parent baseline search at the HEAD/main merge base, update the coverage documentation, and run checks.

## Notes

### 2026-12-18T00:58:15Z calm-bronze-dormouse

Regression test failed before the fix: 91.0 was rejected against the newer main baseline of 95.0 instead of 90.0.

### 2026-12-18T01:09:09Z witty-jade-kestrel

Reviewed: Merge-base coverage baseline and documentation match the requested behavior; make check passed.
1: pass - pytest tests/test_coverage_floor.py passed; applying the new test to the merge base and running it failed with Coverage fell: 91.0 < 95.0, as expected.
2: pass - .venv/bin/python -m pytest tests/test_coverage_floor.py -q: 3 passed.

## Summary

Coverage baseline now starts at the HEAD/main merge base; the divergent-branch regression test failed before the fix and passes afterwards. Coverage floor tests and make check pass.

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
- 2026-12-18T00:53:07Z calm-bronze-dormouse todo → doing
- 2026-12-18T00:57:35Z calm-bronze-dormouse: ran work with agent_command
- 2026-12-18T00:57:46Z calm-bronze-dormouse: wrote the plan
- 2026-12-18T00:58:15Z calm-bronze-dormouse: changed notes
- 2026-12-18T00:58:54Z calm-bronze-dormouse: changed summary
- 2026-12-18T01:02:51Z calm-bronze-dormouse: changed owner
- 2026-12-18T01:02:51Z calm-bronze-dormouse doing → review
- 2026-12-18T01:08:12Z witty-jade-kestrel: ran review with agent_command
- 2026-12-18T01:09:09Z witty-jade-kestrel: changed notes; ticked acceptance criteria
- 2026-12-18T01:09:09Z witty-jade-kestrel review → done
