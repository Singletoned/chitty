---
title: Seed `test_waiting_limit` with ticket files
status: to-approve
labels:
  - epic:TASK-10152
owner: plan-loop
created: 2026-12-03
moved_from: TASK-YGXE8M
---

## Description

`tests/test_plan_loop.py::test_waiting_limit` takes 34 s (median of the 30 newest `check` reports, 2026-12-03). It runs about 70 `chitty` commands to make 26 tickets and move them to the statuses it needs, and each edit runs Git. Running `chitty` in the test process does not help (tried: no faster), because the time is Git calls, not start-up.

Replace the test's first part, from the first `add_ticket` to the `stale` edit, with files written straight to `chitty/tasks/TASK-<i>--ticket-<i>.md` and committed together (`git add chitty`, one commit), for `i` from 1 to `WAITING_LIMIT + 1`:

- `TASK-1`: `dropped`, with a `## Summary` section.
- The last: `to-plan`, no owner. It replaces `tickets[-1]`, so set `claimed` to its ID; no `tickets` list is needed.
- The rest: `owner: plan-loop`; `planning` for odd `i`, `to-approve` for even `i`.

Give each file front matter `title`, `status`, `created` (and `owner` where listed) and a `## Description`, and create `chitty/tasks` and `var/plan-loop` first. 24 tickets wait before the first run, which claims the last and makes 25. Every ticket except the last has its record in `var/plan-loop/`, as now. The record of `TASK-3` carries `answers`, `questions` and `discuss`, as the third record does now. A trial of this ran in 5 s against 21 s, with every later line of the test unchanged.

Out of scope: other tests in the file, `scripts/plan_loop.py`, `WAITING_LIMIT`. No property: one fixed scenario driving an external process.

## Acceptance Criteria

- [ ] `mkdir -p tmp; rm -f tmp/trace; GIT_TRACE=$PWD/tmp/trace .venv/bin/pytest -q -n 0 tests/test_plan_loop.py::test_waiting_limit && grep -c 'trace: built-in: git' tmp/trace` passes and prints under 500 (2055 on 2026-12-03 without the change, 206 in the trial).
- [ ] The test still fails, in a trial edit that is not committed, when `if waiting >= WAITING_LIMIT` in `scripts/plan_loop.py` becomes `if waiting > WAITING_LIMIT`.

## History

- 2026-12-03T12:35:11Z plan-loop → planning
- 2026-12-03T12:35:43Z plan-loop planning → cold-read
- 2026-12-03T12:41:12Z plan-loop: changed description
- 2026-12-03T12:41:12Z plan-loop cold-read → planning
- 2026-12-03T12:41:24Z plan-loop: changed acceptance criteria
- 2026-12-03T12:41:30Z plan-loop planning → cold-read
- 2026-12-03T12:42:33Z plan-loop: changed description
- 2026-12-03T12:42:33Z plan-loop cold-read → planning
- 2026-12-03T12:43:13Z plan-loop planning → cold-read
- 2026-12-03T12:43:15Z plan-loop cold-read → to-approve
- 2026-12-03T12:43:26Z plan-loop: renumbered from TASK-YGXE8M
