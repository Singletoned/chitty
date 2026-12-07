---
title: 'Plan loop: give a ticket waiting on dependencies its own outcome'
status: planning
labels:
  - owner:plan-loop
created: 2026-12-07
moved_from: TASK-YT2WPE
---

## Description

`var/plan-loop/TASK-593.yaml` has `outcome: drop`, but its summary begins "This ticket is not dropped. It stays in `planning` because it cannot be finished until..." Its dependencies are `TASK-10167` (`to-approve`), `TASK-10177` (`backlog`) and `HUMAN-16` (`todo`). `OUTCOMES` in `src/chitty/planning.py` is only `ready`, `questions` and `drop`, so a planner with a ticket that is planned as far as it can go, but waits on other tickets, has no correct outcome and picks the wrong one. Risk: the person sees a drop proposal on the review page and drops a live ticket. The ticket also keeps a `plan-loop` claim in `planning` for days. Suggested fix: add a `waiting` outcome, which leaves the ticket in `to-plan` (or `backlog`) with its `depends_on` set and no claim, so it comes back once the dependencies are done; `check_new_record` should refuse `drop` when the ticket is not set to `dropped`.

## Notes

### 2026-12-07T21:40:19Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:19Z kind-ochre-toad → backlog
- 2026-12-07T21:40:19Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-YT2WPE
- 2026-12-07T22:20:54Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:52:05Z plan-loop: changed owner
- 2026-12-07T23:52:05Z plan-loop to-plan → planning
