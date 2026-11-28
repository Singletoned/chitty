---
title: '`chitty guide plan` refuses unless `workflow = "runner"`'
status: planning
created: 2026-11-28
---

## Description

In sump (no `workflow` key in `chitty.toml`), `chitty guide plan` printed `Error: chitty guide plan needs workflow = "runner" in the Chitty config`. The user had asked the agent to read the plan guide before replanning tickets, so the agent had to dig `roles/plan.md` out of the installed package. The planning guidance is useful without the runner. Prevention: print the plan (and cold-read) role text in any workflow, maybe with a one-line note about which runner-only steps to skip.

## Notes

Suggestion origin: sump

## History

- 2026-11-28T13:02:04Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:04Z mellow-pearl-adder: changed notes
- 2026-11-28T19:30:35Z witty-white-ibis backlog → planning
