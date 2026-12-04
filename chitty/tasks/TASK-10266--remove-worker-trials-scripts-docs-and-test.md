---
title: "Remove worker trials: scripts, docs and test"
status: done
created: 2026-12-03
moved_from: TASK-W4GYGA
---

## Description

Worker trials were a one-off experiment (2026-11-24 to 2026-11-25) comparing work agents on finished tickets. Nothing else in Chitty uses them, and the person decided on 2026-12-03 to remove them: the tooling and its test cost reading and upkeep for no further use. Git keeps the method and results.

Delete:

- `scripts/worker_trial/` (the whole directory).
- `tests/test_worker_trial_hidden_tests.py`, the only test of those scripts.
- `docs/plan/worker-trials.md`.
- The `Worker trials` line in `docs/plan/README.md`.
- The `# Worker trials` section, the last one, in `scripts/README.md`.

There are no other callers. No new tests: this only removes code, and the criteria check that it is gone.

Out of scope:

- Trial data under `tmp/worker-trial/` (ignored by Git; the person can delete it by hand).
- Tickets in `chitty/` that mention the trials; they are history.
- "Trial" in `docs/pi-token-usage.md` and the cold-read trial note in `AGENTS.md`; those are different trials.

## Acceptance Criteria

- [x] `git ls-files scripts/worker_trial tests/test_worker_trial_hidden_tests.py docs/plan/worker-trials.md` prints nothing.
- [x] `git grep -niE 'worker[ _-]trial' -- . ':!chitty/'` prints nothing.

## Plan

Remove the specified trial scripts, test and documentation references; verify both Git-based criteria and run the project checks.

## Notes

### 2026-12-04T00:49:09Z honest-ebony-adder

Reviewed: Removal is complete; make check and make test pass (1558 tests, 765 subtests).
1: pass - `git ls-files scripts/worker_trial tests/test_worker_trial_hidden_tests.py docs/plan/worker-trials.md` prints nothing.
2: pass - `git grep -niE 'worker[ _-]trial' -- . ':!chitty/'` prints nothing and exits 1.

## Summary

Removed the retired worker trial scripts, test and documentation. Both Git-based removal checks pass; make check and make test pass (1558 tests).

## History

- 2026-12-03T09:04:03Z zesty-jade-newt → to-plan
- 2026-12-03T09:04:05Z zesty-jade-newt: renumbered from TASK-W4GYGA
- 2026-12-03T20:27:05Z plan-loop: changed owner
- 2026-12-03T20:27:05Z plan-loop to-plan → planning
- 2026-12-03T20:27:36Z plan-loop: changed description, acceptance criteria
- 2026-12-03T20:27:36Z plan-loop planning → cold-read
- 2026-12-03T20:28:17Z plan-loop cold-read → to-approve
- 2026-12-03T22:50:20Z human: changed owner
- 2026-12-03T22:50:20Z human to-approve → todo
- 2026-12-04T00:39:35Z mellow-khaki-urchin todo → doing
- 2026-12-04T00:41:13Z mellow-khaki-urchin: wrote the plan
- 2026-12-04T00:42:56Z mellow-khaki-urchin: changed summary; ticked acceptance criteria
- 2026-12-04T00:44:29Z mellow-khaki-urchin doing → review
- 2026-12-04T00:49:09Z honest-ebony-adder: changed notes
- 2026-12-04T00:49:09Z honest-ebony-adder review → done
