---
title: No way to close a ticket fixed directly by a hotfix
status: planning
created: 2026-11-28
---

## Description

Triaging the inbox on 2026-11-28, six imported suggestions (`TASK-10090`, `10091`, `10093`, `10096`, `10092`, `10114`) were too small for tickets, so they were fixed directly on a `hotfix/` branch as `chitty guide plan` advises. `chitty edit TASK-10090 -s done` then refused: "setting status done requires -s review first". The only way out was `-s dropped` with a summary naming the commit, which reads as "not done" in `list` and `summary`. Prevention: let `-s done` from `backlog`/`to-plan` accept a `--summary` naming the fixing commit (no review, since the hotfix went through `make check`), or have the plan guide say to drop such tickets with the commit in the summary.

## Notes

Suggestion origin: chitty

## History

- 2026-11-28T19:56:27Z witty-white-ibis → backlog
- 2026-11-28T19:56:28Z witty-white-ibis: changed notes
- 2026-11-28T20:38:01Z witty-white-ibis backlog → planning
