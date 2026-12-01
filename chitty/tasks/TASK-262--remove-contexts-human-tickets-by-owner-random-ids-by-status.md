---
title: "Remove contexts: human tickets by owner, random IDs by status"
status: planning
labels:
  - needs-minor
owner: plan-loop
created: 2026-11-11
---

## Description

- Contexts serve two narrow uses. The human chose to replace both on 2026-11-11, and to remove contexts entirely.
- `human`: scrap it. A ticket for the human is `owner: human`. It needs review like any other; the human reviews it or forces it.
- Tickets created off `main` get a random ID with prefix `BACKLOG` and an alphanumeric suffix, clearly unlike a number, for example `BACKLOG-K3F9X2AB`. Suffixes are upper-case like prefixes, so the existing case rules apply. Tickets created on `main` get sequential IDs, whatever their status.
- A `BACKLOG-` ticket gets a sequential ID when it leaves `backlog`, in the main checkout only, normally during triage.
- No migration. Chitty stops creating old-style tickets, and existing `HUMAN-` and `BACKLOG-` tickets keep their IDs until they are archived. Any prefix must keep working.
- Children, smallest first; each is planned on its own.

## Notes

Decided by the person, 2026-11-30: contexts are being dropped. Number bankruptcy (`TASK-10053`) is already built per context; `TASK-267` now moves `old_prefixes` to the top level.

## History

- 2026-11-11T11:24:46Z vivid-yellowhammer → backlog
- 2026-11-11T11:35:11Z vivid-yellowhammer: changed description
- 2026-11-11T13:43:32Z vivid-yellowhammer: changed description
- 2026-11-30T20:35:38Z sunny-bronze-yellowhammer: changed notes
- 2026-11-30T21:38:03Z sunny-bronze-yellowhammer: replaced notes
- 2026-11-30T21:38:04Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:40:31Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T22:02:46Z plan-loop: changed owner
- 2026-12-01T22:02:46Z plan-loop to-plan → planning
