---
title: Land untestable tickets without agent review
status: dropped
labels:
  - epic:empty-queue
  - needs-minor
depends_on:
  - TASK-10376
created: 2026-12-06
moved_from: TASK-SF6GHT
---

## Description

After TASK-10376, the `untestable_agent` moves untestable tickets to `review`, where selection still skips them. Review adds little for wording changes: it only checks them against their criteria (`docs/plan/pipeline-and-feedback.md`).

When `untestable_agent` is set and no `--owner` is given:

- Selection picks `untestable` tickets in `review` too (extend the rule TASK-10376 adds in `src/chitty/selection.py`).
- For such a ticket, `chitty run` starts no review session. It sets the ticket `done` itself through an internal `Edit` (`src/chitty/store.py`) with the existing internal flags `skip_verdicts=True` and `override_review_independence=True`, and a note such as `Reviewed: untestable ticket worked by agy; landed without agent review.` (the `Reviewed:` prefix that `check_edit` requires). Then it lands as after a passed review (`_land` in `src/chitty/run.py`). A landing-check failure takes the same route as for a passed review today: back to `doing` with a `Review failed (integration)` note, where the untestable agent picks it up again.

No new CLI or MCP option. The person still sees each change in `chitty summary` and Git, and can reopen a ticket.

Update `docs/plan/pipeline-and-feedback.md`: with `untestable_agent` set, untestable tickets land without the person closing them.

## Acceptance Criteria

- [ ] A new test `tests/test_run_untestable_agent.py::test_untestable_review_lands_without_agent` checks that with `untestable_agent` set, `chitty run` (no `--owner`) picks an `untestable` ticket in `review`, starts no agent, lands the branch on `main`, and leaves the ticket `done` with a note starting `Reviewed:` that names the agent.
- [ ] A new test `tests/test_run_untestable_agent.py::test_untestable_landing_check_failure` checks that if the landing check fails, the ticket goes back to `doing` with a `Review failed (integration)` note, as a passed review whose landing fails does today.

## Summary

Replaced by the person's review of untestable tickets on a chitty serve page: work run unseen in the loop needs a human look.

## History

- 2026-12-06T11:31:21Z calm-indigo-vole → planning
- 2026-12-06T11:31:59Z calm-indigo-vole planning → cold-read
- 2026-12-06T11:34:29Z calm-indigo-vole: changed description, acceptance criteria
- 2026-12-06T11:34:29Z calm-indigo-vole cold-read → planning
- 2026-12-06T11:35:13Z calm-indigo-vole planning → cold-read
- 2026-12-06T11:36:58Z calm-indigo-vole cold-read → todo
- 2026-12-06T11:37:16Z calm-indigo-vole: renumbered from TASK-SF6GHT
- 2026-12-06T12:10:42Z calm-indigo-vole: changed summary
- 2026-12-06T12:10:42Z calm-indigo-vole todo → dropped
