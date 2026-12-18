---
title: 'Landing lock test: remove the two-second timing assumption'
status: todo
labels:
  - bug
created: 2026-12-18
moved_from: TASK-BDNZ66
---

## Description

The review check for `TASK-10544` (formatter property coverage) failed only in `tests/test_land.py::test_land_waits_for_main_checkout_lock`: the writer was still alive after its two-second join following `land()`. See `.git/chitty/run/TASK-10544-20261218025145971404Z.log` (2133 other tests and 769 subtests passed). That assertion cannot distinguish a stuck writer from a slow Git-backed write. The earlier timed join also gives the writer only two seconds to contend before rebase continues.

Make the test coordinate on the writer reaching the lock while landing is in progress and observe its completion after landing. Keep a bounded deadlock guard, surface exceptions from the writer, and preserve the check that both changes land on `main`. Scope: this test only; do not change production lock semantics or merely raise `JOIN_TIMEOUT`. No property test: this is a single interleaving in a real Git checkout.

## Acceptance Criteria

- [ ] `tests/test_land.py::test_land_waits_for_main_checkout_lock` passes with a controlled writer delay beyond the old two-second post-landing join (show that the same delay fails the old test). With the landing lock temporarily removed, the revised test fails because landing no longer excludes the writer. Restore the lock and verify the test passes and both changes appear on `main`.

## History

- 2026-12-18T02:58:16Z upbeat-khaki-stoat → todo
- 2026-12-18T02:58:44Z upbeat-khaki-stoat: renumbered from TASK-BDNZ66
