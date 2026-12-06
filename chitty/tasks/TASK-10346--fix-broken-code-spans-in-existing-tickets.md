---
title: Fix broken code spans in existing tickets
status: planning
owner: plan-loop
depends_on:
  - TASK-10347
created: 2026-12-04
moved_from: TASK-BVW9B8
---

## Description

`TASK-10347` makes `chitty check` warn about broken backticks. About 37 existing tickets (active, done and archived, including `TASK-10086`, `TASK-202`, `TASK-208` and `TASK-538`) have them, so the warnings would be noise and the follow-up that turns them into errors could not land.

For each warning, rewrite the text so it says what its author meant, usually by re-pairing the backticks around the intended code, or by putting a quoted message that itself contains backticks in double backticks or a fenced block. Use `chitty edit` (`--replace-in-description`, `--set-ac`, `--set-notes-file`, `--summary-file`), never hand edits. Change nothing else. Where the intent is unclear, keep the words and make them plain text without code spans.

This is mechanical: script the listing, then work through the tickets in batches, committing as you go.

## Acceptance Criteria

- [ ] `chitty check` run in the main checkout after landing reports no "has broken backticks" warning. No new test.

## Plan

List broken-backtick warnings, repair the affected ticket fields using Chitty in batches while preserving their meaning, and rerun checks before handoff.

## Notes

### 2026-12-04T22:47:28Z able-ebony-dormouse

Blocked by the active planning claim on TASK-331; wait for that work to finish before repairing its ticket.

### 2026-12-05T09:01:40Z mellow-ginger-raven

Unblocked 2026-12-05: the planning claim on `TASK-331` was released, so its ticket can be edited. Re-run the warning list first; `chitty check` showed 30 broken-backtick warnings.

### 2026-12-05T12:15:11Z jolly-ginger-adder

The proposed batch repair cannot be performed with the prescribed CLI and worktree restrictions: from this ticket worktree, `chitty edit TASK-67 --description-file -` refuses with `TASK-67's latest committed version is on branch main; run Chitty in worktree /Users/singletoned/src/singletoned/chitty`. `Repo._require_current_version` permits a main-owned ticket on a branch only when that branch is the ticket's own branch. The same issue applies to other main-owned tickets, including archived tickets; using `--human` would write in the main checkout, which this session is explicitly forbidden to change. Decide how to enable safe batch editing in an isolated worktree, then revise the ticket or its dependency before retrying. No ticket contents were repaired.

## Summary

This ticket repairs existing tickets so `chitty check` no longer warns about broken backticks. The check currently warns on TASK-331, but that ticket is being planned in its own `task-331` worktree; Chitty refuses an edit because golden-amber-jay holds its planning claim. Editing that worktree or taking over the claim is outside this session's authority. Prefer waiting for that planning work to finish and land, then re-run the warning list and repair all affected tickets together; alternatively its planner could fix the backticks before landing. No ticket content was repaired in this session.

## History

- 2026-12-04T22:20:39Z sunny-fawn-kestrel → planning
- 2026-12-04T22:21:07Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T22:21:56Z sunny-fawn-kestrel cold-read → todo
- 2026-12-04T22:22:59Z sunny-fawn-kestrel: renumbered from TASK-BVW9B8
- 2026-12-04T22:44:23Z able-ebony-dormouse todo → doing
- 2026-12-04T22:46:25Z able-ebony-dormouse: wrote the plan
- 2026-12-04T22:47:28Z able-ebony-dormouse: changed notes, summary
- 2026-12-04T22:47:28Z able-ebony-dormouse doing → blocked
- 2026-12-05T09:01:40Z mellow-ginger-raven: changed notes
- 2026-12-05T09:01:40Z mellow-ginger-raven blocked → todo
- 2026-12-05T12:12:23Z jolly-ginger-adder todo → doing
- 2026-12-05T12:15:11Z jolly-ginger-adder: changed owner, notes
- 2026-12-05T12:15:11Z jolly-ginger-adder doing → to-plan
- 2026-12-06T13:23:00Z plan-loop: changed owner
- 2026-12-06T13:23:00Z plan-loop to-plan → planning
