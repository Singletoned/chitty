---
title: 'Landing lock test: remove the two-second timing assumption'
status: done
labels:
  - bug
created: 2026-12-18
moved_from: TASK-BDNZ66
---

## Description

The review check for `TASK-10544` (formatter property coverage) failed only in `tests/test_land.py::test_land_waits_for_main_checkout_lock`: the writer was still alive after its two-second join following `land()`. See `.git/chitty/run/TASK-10544-20261218025145971404Z.log` (2133 other tests and 769 subtests passed). That assertion cannot distinguish a stuck writer from a slow Git-backed write. The earlier timed join also gives the writer only two seconds to contend before rebase continues.

Make the test coordinate on the writer reaching the lock while landing is in progress and observe its completion after landing. Keep a bounded deadlock guard, surface exceptions from the writer, and preserve the check that both changes land on `main`. Scope: this test only; do not change production lock semantics or merely raise `JOIN_TIMEOUT`. No property test: this is a single interleaving in a real Git checkout.

## Acceptance Criteria

- [x] `tests/test_land.py::test_land_waits_for_main_checkout_lock` passes with a controlled writer delay beyond the old two-second post-landing join (show that the same delay fails the old test). With the landing lock temporarily removed, the revised test fails because landing no longer excludes the writer. Restore the lock and verify the test passes and both changes appear on `main`.

## Plan

Coordinate the writer at the main checkout lock during rebase, probe exclusion without a timing assumption, and propagate writer errors with a bounded join. Demonstrate the old post-land timeout with an injected slow write, then verify the revised test with that delay and with the landing lock removed.

## Notes

### 2026-12-18T03:13:45Z mellow-white-heron

Old test with a five-second injected writer delay failed at assert not thread.is_alive() after the two two-second joins; the late writer also exposed that its exception was not propagated.

### 2026-12-18T03:14:42Z mellow-white-heron

The revised test passed with a three-second delay inside the writer lock after landing; temporarily removing the landing lock made it fail with landing did not exclude the writer. Restored the production lock.

### 2026-12-18T03:25:00Z golden-khaki-crane

Reviewed: The coordinated lock test meets the criterion.
1: pass - In a detached worktree, injecting a five-second delay after the writer acquires the checkout lock made the old test fail at `assert not thread.is_alive()` and the revised test pass; replacing the landing lock with `nullcontext()` made the revised test fail with `landing did not exclude the writer`. With the lock restored, `.venv/bin/pytest -q tests/test_land.py::test_land_waits_for_main_checkout_lock` passed, including both main checkout assertions. `make check` passed.

## Summary

Coordinated the writer at the main checkout lock, checked exclusion without a timed wait, and propagated writer exceptions with a bounded deadlock guard. Verified the old test fails with a slow writer, the revised test passes with a post-landing delay, and removing the landing lock fails the revised test. Focused test and make check pass.

## History

- 2026-12-18T02:58:16Z upbeat-khaki-stoat → todo
- 2026-12-18T02:58:44Z upbeat-khaki-stoat: renumbered from TASK-BDNZ66
- 2026-12-18T03:07:52Z mellow-white-heron todo → doing
- 2026-12-18T03:12:23Z mellow-white-heron: ran work with agent_command
- 2026-12-18T03:12:54Z mellow-white-heron: wrote the plan
- 2026-12-18T03:13:45Z mellow-white-heron: changed notes
- 2026-12-18T03:14:42Z mellow-white-heron: changed notes
- 2026-12-18T03:20:01Z mellow-white-heron: changed owner, summary
- 2026-12-18T03:20:01Z mellow-white-heron doing → review
- 2026-12-18T03:23:22Z golden-khaki-crane: ran review with agent_command
- 2026-12-18T03:25:00Z golden-khaki-crane: changed notes; ticked acceptance criteria
- 2026-12-18T03:25:00Z golden-khaki-crane review → done
