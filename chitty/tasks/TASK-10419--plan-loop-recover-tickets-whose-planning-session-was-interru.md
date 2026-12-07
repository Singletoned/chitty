---
title: 'Plan loop: recover tickets whose planning session was interrupted'
status: planning
labels:
  - owner:plan-loop
created: 2026-12-07
moved_from: TASK-S2MWJJ
---

## Description

`TASK-310` and `TASK-558` have been stuck in `planning`, owned by `plan-loop`, since 2026-12-01 23:04 and 2026-12-02 11:47. Each Claude session (transcripts under `~/.claude/projects/*plan-loop-task-310` and `*plan-loop-task-558`) ended with its cold-reader tool call returning "[Request interrupted by user for tool use]", most likely because the loop process was stopped or restarted mid-session. Neither wrote a record to `var/plan-loop/`, so the review page never shows them, `resume_answered` never resumes them, and the claim and `var/plan-loop/<ID>.lock` stay. The "failed session that left nothing" cleanup in `src/chitty/planning.py` only runs when the loop sees the session exit. Their partial planning commits sit on the `plan-loop-task-310` and `plan-loop-task-558` branches. Cost: two tickets silently stalled for 3-4 days, found only by asking. Suggested fix: when the loop starts, find tickets in `planning` owned by `plan-loop` that have no record and no live session, and either resume the saved session or return them to `to-plan` (keeping the branch), reporting each one.

## Notes

### 2026-12-07T21:40:16Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:16Z kind-ochre-toad → backlog
- 2026-12-07T21:40:16Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-S2MWJJ
- 2026-12-07T22:20:51Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:39:48Z plan-loop: changed owner
- 2026-12-07T23:39:48Z plan-loop to-plan → planning
