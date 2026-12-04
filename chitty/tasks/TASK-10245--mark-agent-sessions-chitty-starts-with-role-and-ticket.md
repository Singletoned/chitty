---
title: Mark agent sessions Chitty starts, with role and ticket
status: planning
owner: plan-loop
created: 2026-12-02
---

## Description

Tools that mine local agent session history (tiro's planned session import, its TASK-4) need to tell sessions Chitty started apart from human-driven ones, and today can only guess from working directories.

Decided (the person, 2026-12-04): put one fixed, documented marker line at the start of every prompt Chitty passes to an agent: work, review, repair, rebase, continuation and stop-reason prompts in `src/chitty/run.py`, `chitty cold-read` and the triage prompt. Every agent stores the prompt as the first user message, so this works for any agent tool. The marker carries useful metadata, at least: the role (work, review, repair, rebase, cold-read, triage), the ticket ID, the project name, and the Chitty version. Choose a format that is easy to match and parse, and document it for importers.

## Notes

### 2026-12-02T15:48:32Z kind-ebony-gannet

Suggestion origin: tiro

## History

- 2026-12-02T15:48:32Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:32Z kind-ebony-gannet: changed notes
- 2026-12-04T11:56:05Z kind-ebony-gannet: changed title, description
- 2026-12-04T11:56:05Z kind-ebony-gannet backlog → to-plan
- 2026-12-04T12:13:56Z plan-loop: changed owner
- 2026-12-04T12:13:56Z plan-loop to-plan → planning
