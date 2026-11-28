---
title: Mentioned-ticket statuses after `chitty edit -s todo` are stale on a plan branch
status: planning
created: 2026-11-28
---

## Description

In echonomicon on branch plan/detection, `chitty edit TASK-15 -s todo` succeeded (history shows planning -> todo). A minute later `chitty edit TASK-45 -s todo` printed the tickets it mentions and listed `TASK-15 backlog`, apparently read from main rather than the current worktree. A planner checking dependencies would wrongly think TASK-15 was not ready. Read mentioned tickets from the current checkout, or label which branch the status came from.

## Notes

Suggestion origin: echonomicon

## History

- 2026-11-28T13:02:02Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:02Z mellow-pearl-adder: changed notes
- 2026-11-28T19:36:52Z mellow-pearl-adder backlog → planning
