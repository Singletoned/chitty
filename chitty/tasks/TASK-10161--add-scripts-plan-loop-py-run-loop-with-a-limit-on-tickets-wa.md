---
title: Add `scripts/plan_loop.py run --loop` with a limit on tickets waiting for a person
status: done
labels:
  - epic:plan-loop
depends_on:
  - TASK-10158
  - TASK-10155
created: 2026-11-30
moved_from: TASK-NXK2JR
---

## Description

Part of the planning loop (`epic:plan-loop`). `scripts/plan_loop.py run` plans or resumes one ticket. The person wants to leave it running, and stop it planning more than they can read.

- `WAITING_LIMIT`, a module constant, 10. A record (`var/plan-loop/*.yaml`) waits for the person when its ticket is `planning` or `to-approve` and it is not answered (answered: non-empty `answers` and no `discuss: true`). Records of tickets moved on by hand are stale and do not count. When at least `WAITING_LIMIT` records wait, `run` says so, naming the limit, and exits 3 before claiming. Resuming an answered record comes first and is not limited, since it reduces what waits.
- `run --loop` repeats `run` until one exits non-zero, then exits with that code. No pause between runs.

Run one loop at a time: two would share actor `plan-loop` and could race to claim the same ticket.

Out of scope: a pause or schedule, notifications, removing stale records.

## Acceptance Criteria

- [x] `tests/test_plan_loop.py::TestPlanLoopRun::test_waiting_limit`: with `WAITING_LIMIT` waiting records, `run` exits 3 with a message naming the waiting limit, without claiming a ticket or starting an agent; records whose ticket is no longer `planning` or `to-approve` do not count; with one more record that is answered, `run` resumes it and exits 0 after the fake agent rewrites it.
- [x] `tests/test_plan_loop.py::TestPlanLoopRun::test_loop_repeats_until_non_zero`: with two `to-plan` tickets and a fake agent that writes valid records, `run --loop` plans both, then exits 3 with the idle message; with a fake agent that writes no record, it stops after the first ticket with that run's non-zero exit.

## Plan

Resume answered records first, then count unanswered records for tickets in waiting statuses before claiming. Add a run loop that stops on the first nonzero result, with integration tests for the limit, stale records, resumption and loop termination.

## Notes

Both acceptance tests failed against the previous implementation (with only the missing constant supplied): the limit did not stop a claim and run --loop was rejected. make check passed.

Reviewed: make check passed (1486 tests); inspected the complete branch diff.
1: pass - test_waiting_limit passed in make check; on the merge base with the new test and constant only, it failed with 0 != 3 because a ticket was claimed at the limit. It also exercises stale records, discussed answers and priority resumption.
2: pass - test_loop_repeats_until_non_zero passed in make check; on the merge base with the new test and constant only, it failed with 1 != 3 and the old usage message. The test exercises both idle and missing-record termination.

## Summary

Added the waiting-record limit and continuous run mode, preserving answered-session priority. Integration tests cover stale and discussed records, resumption, idle exit, and agent failure. Run only one loop at a time.

## History

- 2026-11-30T21:41:10Z vivid-khaki-otter → planning
- 2026-11-30T21:41:24Z vivid-khaki-otter planning → cold-read
- 2026-11-30T21:42:22Z vivid-khaki-otter: changed description, acceptance criteria
- 2026-11-30T21:42:48Z vivid-khaki-otter cold-read → planning
- 2026-11-30T21:42:49Z vivid-khaki-otter planning → todo
- 2026-11-30T21:42:52Z vivid-khaki-otter: renumbered from TASK-NXK2JR
- 2026-11-30T23:49:00Z zesty-fawn-quail todo → doing
- 2026-11-30T23:51:18Z zesty-fawn-quail: wrote the plan
- 2026-11-30T23:55:50Z zesty-fawn-quail: changed notes, summary
- 2026-11-30T23:57:54Z zesty-fawn-quail doing → review
- 2026-12-01T00:03:47Z nimble-ochre-otter: changed notes; ticked acceptance criteria
- 2026-12-01T00:03:47Z nimble-ochre-otter review → done
