---
title: "Remove worker trials: scripts, docs and test"
status: planning
owner: plan-loop
created: 2026-12-03
moved_from: TASK-W4GYGA
---

## Description

Worker trials were a one-off experiment (2026-11-24 to 2026-11-25) comparing work agents on finished tickets. Nothing in Chitty depends on them, and the person decided on 2026-12-03 to remove them: the tooling and its test cost reading and upkeep for no further use.

Remove everything related to them:

- `scripts/worker_trial/` (the whole directory).
- `tests/test_worker_trial_hidden_tests.py`.
- `docs/plan/worker-trials.md`, and its entries in `docs/plan/README.md` and `scripts/README.md`.

Out of scope: trial data under `tmp/worker-trial/` (ignored by Git; the person can delete it by hand).

## History

- 2026-12-03T09:04:03Z zesty-jade-newt → to-plan
- 2026-12-03T09:04:05Z zesty-jade-newt: renumbered from TASK-W4GYGA
- 2026-12-03T20:27:05Z plan-loop: changed owner
- 2026-12-03T20:27:05Z plan-loop to-plan → planning
