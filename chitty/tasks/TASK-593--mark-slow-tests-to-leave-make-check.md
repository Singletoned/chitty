---
title: Mark slow tests to leave `make check`
status: to-plan
labels:
  - epic:TASK-10152
priority: next
depends_on:
  - TASK-10167
  - TASK-10177
  - HUMAN-16
created: 2026-11-22
---

## Description

Mark the tests that should leave `make check` with `@pytest.mark.slow` on each method (not its class). `TASK-10177` builds the marker and `INCLUDE_SLOW_TESTS=1`; CI, release and (after `HUMAN-16`) landing still run every test.

Which tests is not settled. Decided with the person, 2026-12-01:

- No fixed time threshold and no time budget: both are arbitrary. The aim is to stop wasting time, not to fit a slot.
- Choose by utility against median run time, from `TASK-10167`'s plot. Utility combines failures a test caught on changed code (needs `TASK-10169`'s working-tree hash) and lines only that test covers. Slow, low-utility tests leave `make check`; useful tests stay even when slow.
- Every area keeps basic coverage in `make check`, though not necessarily one test per file.

Evidence from 2026-12-01, over the 40 newest `check` reports up to `20261201T143132Z-check-c479c6068.xml` in `.git/chitty/test-runs/` (1487 tests, about 1632 s run one after another): times spread smoothly with no natural cut (918 tests under 0.5 s; 261 at 0.5–2 s; 124 at 2–3 s; 130 at 3–5 s; 54 over 5 s). Near any cut, time is mostly noise: 170 of the 194 tests with a median of 2–4 s fell on both sides of 3 s across runs. The slow tests are mostly `chitty run` tests against real Git (`tests/test_next.py`, `tests/test_review_merge.py`, the repair and rebase tests), and slow tests failed more often than fast ones (66 of 168 against 147 of 1333), so a pure time cut would drop useful tests. A 3 s cut would also have emptied `tests/test_command_timeout.py`, `tests/test_run_progress.py`, `tests/test_run_return_to_planning.py`, `tests/test_ticket_placement_reads.py` and `tests/test_ref_snapshot.py`.

Before `todo`: once the plot exists, agree the selection with the person, write the list (or a rule that reproduces it) here, and fix criterion 1.

Out of scope: the mechanism (`TASK-10177`), speeding up or deleting tests (`TASK-10168`).

## Acceptance Criteria

- [ ] To settle after `TASK-10167`: `uv run pytest --collect-only -q -m slow tests` lists exactly the agreed selection; on `main` it selects none
- [ ] `make check` passes and its `pytest` summary reports as many `deselected` as criterion 1 lists; record its wall time, and that of `make check INCLUDE_SLOW_TESTS=1`, in a note

## Notes

### 2026-12-05T10:02:44Z mellow-ginger-raven

Moved to backlog 2026-12-05 with the person's agreement: planned as far as it can go, waiting on `TASK-10167`, `TASK-10177` and `HUMAN-16`. Its plan-loop record's `drop` outcome was wrong; the ticket is not dropped.

### 2026-12-11T23:37:49Z witty-amber-marten

Backlog triage 2026-12-11, agreed with the person: `TASK-10167` is done; `HUMAN-16` was dropped, so revisit the landing assumption. Plan with `TASK-10274`; next step is agreeing the selection with the person. `make check` took 112–152 s over the last three runs.

## History

- 2026-11-22T17:16:36Z plucky-umber-wren → backlog
- 2026-11-22T18:39:14Z plucky-umber-wren: changed description
- 2026-11-22T20:16:10Z plucky-umber-wren: changed dependencies
- 2026-11-22T20:16:18Z plucky-umber-wren: changed notes
- 2026-11-30T20:30:01Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:46Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T21:38:25Z sunny-bronze-yellowhammer: changed priority
- 2026-12-01T14:20:09Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T14:38:30Z plan-loop: changed owner
- 2026-12-01T14:38:30Z plan-loop to-plan → planning
- 2026-12-01T14:40:25Z plan-loop: replaced notes; changed dependencies, description, acceptance criteria
- 2026-12-01T14:40:25Z plan-loop planning → cold-read
- 2026-12-01T14:41:34Z plan-loop: changed description
- 2026-12-01T14:41:34Z plan-loop cold-read → planning
- 2026-12-01T14:42:18Z plan-loop planning → to-approve
- 2026-12-01T15:09:47Z plan-loop: changed dependencies, notes
- 2026-12-01T15:09:47Z plan-loop to-approve → planning
- 2026-12-01T16:16:54Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-01T20:10:40Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-01T20:12:18Z plan-loop: changed dependencies
- 2026-12-05T10:02:44Z mellow-ginger-raven: changed owner, notes
- 2026-12-05T10:02:44Z mellow-ginger-raven planning → to-plan
- 2026-12-05T10:02:51Z mellow-ginger-raven to-plan → backlog
- 2026-12-11T23:37:49Z witty-amber-marten: changed notes
- 2026-12-11T23:37:49Z witty-amber-marten backlog → to-plan
