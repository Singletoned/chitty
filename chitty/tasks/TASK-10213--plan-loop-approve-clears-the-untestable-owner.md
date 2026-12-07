---
title: Plan-loop approve clears the `untestable` owner
status: dropped
labels:
  - bug
  - owner:plan-loop
created: 2026-12-02
---

## Description

scripts/plan_loop.py serve, approve action (around line 395), runs `chitty edit <ID> -s todo --owner "" --human`. The planning guide says an untestable ticket gets owner `untestable` so the runner skips it and the person does it. Approving such a ticket from the plan-loop page wipes that owner, so `chitty run` would pick up a wording-only ticket as normal work. Seen while planning TASK-600, whose split-off guide ticket is untestable. Suggested fix: clear the owner only when it is `plan-loop`.

## Notes

### 2026-12-02T15:48:16Z kind-ebony-gannet

Suggestion origin: chitty

## Summary

This bug is already fixed on `main`. Commit `8423c4c83` ("Keep the untestable
owner when approving on the plan-loop page", 2026-12-02 18:22 UTC) changed the
approve action in `scripts/plan_loop.py` to keep the owner `untestable`, and
only clear other owners. It also added the regression test
`tests/test_plan_loop.py::TestPlanLoopPage::test_approve_keeps_untestable_owner`,
which passes. The ticket was filed at 15:48 UTC, before that fix, so nothing is left to do. Please drop it.

## History

- 2026-12-02T15:48:16Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:16Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:24Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:25Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T20:01:41Z plan-loop: changed owner
- 2026-12-02T20:01:41Z plan-loop to-plan → planning
- 2026-12-02T22:49:32Z human: changed summary
- 2026-12-02T22:49:32Z human planning → dropped
