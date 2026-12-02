---
title: "Cold-read warning: say each move to `cold-read` counts"
status: to-approve
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

`chitty check` warns `3 cold reads; simplify or split instead of another read` when a ticket has entered `cold-read` more than `MAX_COLD_READS` (2) times since its last title change (`cold_reads_since_retitle` in `src/chitty/check.py`). Counting moves into `cold-read` is intended: the status marks a read round, `chitty guide cold-read <ID>` refuses unless the ticket is in `cold-read`, and a reader started by hand leaves no other record to count.

The bug is that the warning does not say this. A planner who moved a ticket to `cold-read` to settle findings, without running a reader, got the warning and took it for a miscount. The plan guide line "Use `-s cold-read`, `-s planning` to settle findings" invites that reading.

Change:

- The warning in `src/chitty/check.py` becomes: `moved to cold-read <N> times since the last title change; each move counts as a read; settle findings in planning, then simplify or split instead of another read`.
- In `src/chitty/roles/plan.md`, reword that line to "Move to `-s cold-read` only to run a reader, and back to `-s planning` to settle findings", rewrapping the paragraph. This adds about 40 characters: worth it, because the old line caused this bug. No test.
- Three tests filter warnings on `"cold reads;"`; switch them to `"moved to cold-read"`: `tests/test_check_ticket_size.py` (`test_retitle_resets_warning` and `test_limits`) and `tests/test_status_to_approve.py`.

Out of scope: counting `chitty cold-read` runs instead, the limit itself, and when the warning fires.

## Acceptance Criteria

- [ ] The Hypothesis property `tests/test_check_ticket_size.py::TestTicketSizeWarnings::test_limits` also asserts that, when the cold-read warning is given, its message is exactly `moved to cold-read <N> times since the last title change; each move counts as a read; settle findings in planning, then simplify or split instead of another read`, with `<N>` the number of moves into `cold-read` in the generated history.
- [ ] Regression tests: `tests/test_check_ticket_size.py::TestTicketSizeWarnings::test_retitle_resets_warning`, `tests/test_status_to_approve.py` and `make check` pass.

## Notes

### 2026-12-02T15:48:17Z kind-ebony-gannet

Suggestion origin: chitty

## History

- 2026-12-02T15:48:16Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:17Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:27Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:28Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T20:02:27Z plan-loop: changed owner
- 2026-12-02T20:02:27Z plan-loop to-plan → planning
- 2026-12-02T20:03:21Z plan-loop: changed title, description, acceptance criteria
- 2026-12-02T20:03:21Z plan-loop planning → cold-read
- 2026-12-02T20:04:03Z plan-loop: changed description, acceptance criteria
- 2026-12-02T20:04:03Z plan-loop cold-read → planning
- 2026-12-02T20:04:09Z plan-loop planning → to-approve
