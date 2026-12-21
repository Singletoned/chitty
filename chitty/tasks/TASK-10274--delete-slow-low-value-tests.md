---
title: Delete slow, low-value tests
status: dropped
labels:
  - epic:TASK-10152
  - owner:plan-loop
depends_on:
  - TASK-10504
created: 2026-12-03
moved_from: TASK-XFWDGK
---

## Description

Decided with the person, 2026-12-01: delete tests that are slow and guard obscure corner cases, using the utility data from `TASK-10167`. Decided with the person, 2026-12-12: first add the coverage floor (`TASK-10504`), so coverage is measured on every `make test` and can never go down; then choose the tests with that measurement. `TASK-593` picks tests to leave `make check` from the same data, so plan both together.

Evidence from 2026-12-12 (`make thorough` at `27a30c5b4`, last 60 `check` reports), to re-check once the floor exists: 348 of 1910 tests have a median of 1 s or more, never caught a failure, and cover no line alone. Taking them slowest first and keeping any whose loss would uncover a `src/` line leaves 318 deletable (about 1006 s of about 1821 s summed medians); 199 at 2 s or more (about 836 s); 77 at 4 s or more (about 471 s). Line coverage ignores assertions: all 7 tests in `tests/test_protected_paths.py` qualify.

## Summary

`make test` takes about 250 s on this machine (1766 s of summed median test time). Much of that goes on slow tests that have never caught a failure and run no line or branch of `src/chitty` that other tests do not also run.


Delete an agreed set of slow, low-value tests, chosen by a rule that can be rerun: never caught a failure, and removing it leaves `src/chitty` coverage unchanged. Take them slowest first, and keep any test whose removal would leave a line or branch uncovered. The coverage floor from `TASK-10504` then shows that coverage did not fall.


Deleting a test saves its time on every run: in `make test`, in landing, in CI and in release. Marking it `slow` (`TASK-593`) only moves the cost. Choosing by hand from the plot was rejected because the person wants a rule, not an arbitrary judgement, and the coverage floor makes the rule safe to check.

## History

- 2026-12-03T12:35:14Z plan-loop → backlog
- 2026-12-03T12:43:26Z plan-loop: renumbered from TASK-XFWDGK
- 2026-12-11T23:37:50Z witty-amber-marten: changed notes
- 2026-12-11T23:37:50Z witty-amber-marten backlog → to-plan
- 2026-12-12T11:01:58Z plan-loop: changed owner
- 2026-12-12T11:01:58Z plan-loop to-plan → planning
- 2026-12-12T23:01:01Z plan-loop: replaced notes; changed labels, owner, dependencies, description
- 2026-12-12T23:01:01Z plan-loop planning → to-plan
- 2026-12-14T22:42:18Z plan-loop: changed owner
- 2026-12-14T22:42:18Z plan-loop to-plan → planning
- 2026-12-21T21:49:54Z human: changed summary
- 2026-12-21T21:49:54Z human planning → dropped
