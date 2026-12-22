---
title: Slow-start run in `make thorough` to find timing tests
status: todo
priority: medium
depends_on:
  - TASK-10618
  - TASK-10620
created: 2026-12-22
moved_from: TASK-Q33Z8V
---

## Description

Tests that depend on how fast a process starts pass on a quiet machine and fail on a busy one. On 2026-12-22 such tests stopped several tickets. Delaying the Python processes that tests start by three seconds found eight of them in one run, without adding load. Make that run repeatable, so that new ones are found before they stop a ticket.

At the end of `make thorough`, after the coverage report, run all of `tests/` again with `TEST_TIER=check`, without coverage, and with a start-up delay. If a test fails, `make thorough` fails and the output names the slow-start run. Save its JUnit report in `.git/chitty/test-runs/` with `slow-start` in the name.

Make the delay as the 2026-12-22 run did: a `sitecustomize.py` on `PYTHONPATH` that sleeps for three seconds when `PYTEST_CURRENT_TEST` is set. `pytest` and its workers start without that variable, so they do not wait. Processes given a different `PYTHONPATH` do not wait either; this is acceptable.

The first full run may find more tests that depend on start-up speed. The ticket can still be completed: send them with one `chitty suggest chitty`, and do not fix or exclude them here. Any other failure must be fixed first.

Update the `make thorough` lines in `AGENTS.md` and `scripts/README.md`. Do not add a Make target, and leave `make test` and `make check` as they are.

No property test: the delay either applies or does not, and both cases are tested.

## Acceptance Criteria

- [ ] `tests/test_slow_start.py::test_delay_needs_a_running_test`: with the delay's directory on `PYTHONPATH`, a Python process takes at least three seconds when `PYTEST_CURRENT_TEST` is set, and does not sleep when it is unset.
- [ ] With a temporary test that fails only when its Python process starts slowly, `make thorough` passes the first run, fails in the slow-start run and names that run in its output. The temporary test is not committed.
- [ ] A note records one full `make thorough` without the temporary test: that both JUnit reports hold the same tests, how long the slow-start run took, and any failures with the suggestion ID.

## History

- 2026-12-22T16:45:55Z tidy-ochre-adder → planning
- 2026-12-22T16:46:07Z tidy-ochre-adder planning → cold-read
- 2026-12-22T16:46:33Z tidy-ochre-adder: cold read
- 2026-12-22T16:46:35Z tidy-ochre-adder cold-read → planning
- 2026-12-22T16:47:09Z tidy-ochre-adder planning → cold-read
- 2026-12-22T16:47:49Z tidy-ochre-adder: cold read
- 2026-12-22T16:47:51Z tidy-ochre-adder cold-read → planning
- 2026-12-22T16:48:09Z tidy-ochre-adder: changed description, acceptance criteria
- 2026-12-22T16:48:12Z tidy-ochre-adder planning → cold-read
- 2026-12-22T16:48:47Z tidy-ochre-adder: cold read
- 2026-12-22T16:48:49Z tidy-ochre-adder cold-read → planning
- 2026-12-22T16:49:03Z tidy-ochre-adder: changed description, acceptance criteria
- 2026-12-22T16:49:05Z tidy-ochre-adder planning → cold-read
- 2026-12-22T16:49:33Z tidy-ochre-adder: cold read
- 2026-12-22T16:49:35Z tidy-ochre-adder cold-read → planning
- 2026-12-22T16:49:41Z tidy-ochre-adder: changed description
- 2026-12-22T16:49:45Z tidy-ochre-adder planning → todo
- 2026-12-22T16:49:47Z tidy-ochre-adder: renumbered from TASK-Q33Z8V
