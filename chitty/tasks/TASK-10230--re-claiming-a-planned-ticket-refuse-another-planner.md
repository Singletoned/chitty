---
title: 'Re-claiming a planned ticket: refuse another planner'
status: done
labels:
  - bug
created: 2026-12-02
---

## Description

On 2026-11-28 a planner ran `chitty edit TASK-10125 -s planning` to claim a ticket that another planner had planned and moved to `todo` 23 minutes earlier. The claim succeeded, and the second planner rewrote the finished ticket before a cold reader noticed. `claim_refusal` in `src/chitty/model.py` only guards tickets already in `planning`, so nothing stops a planner taking back a ticket that has moved past it.

Change: in `check_edit` in `src/chitty/store.py`, refuse an edit to status `planning` when all of these hold:

- the ticket's current status is `cold-read`, `to-approve` or `todo`;
- the last transition into `planning` in file order (from `Task.attributed_transitions()`) was made by an actor other than the one editing;
- the editing actor is not `human` (`--human`).

The error names that planner and the time of the claim, and says how to re-plan on purpose: `chitty edit <ID> -s to-plan --note <reason>`, then claim it. `to-plan → planning` stays allowed, so this release is the way through. If History has no transition into `planning`, allow the edit. `check_edit` already receives the editing actor as `reviewer`; `cli.py` and `mcp.py` both reach it through `_edit_stored`, so no front-end change is needed. Do not put the rule in `claim_refusal`: `move` and `_set_archived` also call it, and must not be blocked.

Decision: refuse rather than warn. A warning is easy to miss in agent output, and this matches the existing refusals for `doing`/`review` → `planning` and for claiming a ticket in `planning`.

Out of scope: claims from `backlog`, `to-plan`, `blocked`, `error`, `done` or `dropped`; the existing `doing`/`review` refusal; `--force` options; guide wording.

## Acceptance Criteria

- [x] New property test `tests/test_check_edit.py::TestCheckEdit::test_replanning_refused_for_other_planner` (Hypothesis) passes and fails without the change. It varies the previous status over every status in `STATUSES`, the editing actor (the last planner, another actor, `human`), and History built with `Task.with_history`: no `→ planning` transition, or one or more with chosen actors. Property: `check_edit(task, Edit(status="planning"), actor, "TASK-1")` raises a `ChittyError` naming the last `→ planning` actor (last in file order) and that transition's timestamp exactly when the previous status is `cold-read`, `to-approve` or `todo`, that actor differs from `actor`, and `actor` is not `human`; it raises for `doing` and `review` as now; otherwise it does not raise.

## Plan

Add a property test covering all statuses, actors and planning histories; verify it fails before implementing the check in check_edit. Then run formatting, checks and tests, commit, and hand off for review.

## Notes

### 2026-12-02T21:17:44Z sunny-maroon-stoat

Before the fix, the new property test failed for cold-read with a different planner and an existing planning claim, as expected.

### 2026-12-02T21:29:32Z kind-umber-badger

Reviewed:
1: pass - The property test passes on the branch; applying its test diff to the merge base and running pytest tests/test_check_edit.py::TestCheckEdit::test_replanning_refused_for_other_planner -q failed for cold-read, another planner and a planning claim. make check and make test pass (1493 tests).

## Summary

Refuse another planner taking a ticket from cold-read, to-approve or todo without returning it to to-plan first. The property test covers statuses, actors and file-ordered history; it failed before the fix. make check and make test pass.

## History

- 2026-12-02T15:48:24Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:25Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:31Z kind-ebony-gannet: changed labels
- 2026-12-02T17:14:04Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T20:06:20Z plan-loop: changed owner
- 2026-12-02T20:06:20Z plan-loop to-plan → planning
- 2026-12-02T20:07:20Z plan-loop: changed title, description, acceptance criteria
- 2026-12-02T20:07:20Z plan-loop planning → cold-read
- 2026-12-02T20:08:19Z plan-loop: changed description, acceptance criteria
- 2026-12-02T20:08:26Z plan-loop: replaced notes
- 2026-12-02T20:08:26Z plan-loop cold-read → planning
- 2026-12-02T20:08:29Z plan-loop planning → to-approve
- 2026-12-02T20:43:19Z human: changed owner
- 2026-12-02T20:43:19Z human to-approve → todo
- 2026-12-02T21:15:00Z sunny-maroon-stoat todo → doing
- 2026-12-02T21:17:18Z sunny-maroon-stoat: wrote the plan
- 2026-12-02T21:17:44Z sunny-maroon-stoat: changed notes
- 2026-12-02T21:19:53Z sunny-maroon-stoat: changed summary
- 2026-12-02T21:21:56Z sunny-maroon-stoat doing → review
- 2026-12-02T21:29:32Z kind-umber-badger: changed notes; ticked acceptance criteria
- 2026-12-02T21:29:32Z kind-umber-badger review → done
