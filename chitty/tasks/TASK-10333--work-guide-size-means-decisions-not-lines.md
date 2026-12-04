---
title: 'Work guide: size means decisions, not lines'
status: todo
labels:
  - untestable
owner: untestable
created: 2026-12-04
---

## Description

Workers sent `TASK-10195` (49 test files from `TestCase` classes to pytest functions, about 5,700 lines) and `TASK-498` (11 files, about 1,400 lines) back to `to-plan` as "too large for one session", several times. Each was mechanical: one session later finished `TASK-10195` in about 10 minutes, mostly scripted, and a Claude worker finished `TASK-498` with no plan changes. Each bounce cost a worker run, a planning round and a human approval.

In `src/chitty/roles/work.md`, under "Return to `-s to-plan` only for real blockers", replace "or a ticket clearly too large for one session (propose a split)" with wording to this effect: "or a ticket needing more independent decisions than one session can make (propose a split). Many files with the same mechanical change are not too large: script the change or work through it in batches, committing as you go."

The guide grows by about one line. That is worth it because the bounce has happened repeatedly and costs a human approval each time. Keep the wording general: no repository, language or tool names.

## History

- 2026-12-04T20:05:29Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:29Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:18Z sunny-fawn-kestrel backlog → planning
- 2026-12-04T21:07:49Z sunny-fawn-kestrel: changed title, labels, owner, description
- 2026-12-04T21:07:51Z sunny-fawn-kestrel: replaced notes
- 2026-12-04T21:07:51Z sunny-fawn-kestrel planning → todo
