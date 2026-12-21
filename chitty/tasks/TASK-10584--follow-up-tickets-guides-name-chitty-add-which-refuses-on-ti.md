---
title: 'Follow-up tickets: guides name `chitty add`, which refuses on ticket branches'
status: planning
labels:
  - bug
priority: high
created: 2026-12-21
moved_from: TASK-NMNCR2
---

## Description

Need: `chitty land` on a task branch should accept a follow-up ticket created on that branch with `chitty add --depends-on <ID>`, or the guides should say where such a follow-up must be created.

Why: `chitty guide review` says "add a follow-up of the current ticket with `chitty add --depends-on <ID>`", and workers do the same. But `chitty land` then refuses the branch, so a passed review cannot land and the ticket sits `done` on an unlanded branch.

Evidence (echonomicon, 2026-12-21): branch `task-286` held TASK-286 edits plus a new provisional ticket `TASK-R983MG` ("Delete the old Netlify site for echonomicon.app", `depends_on: TASK-286`), created by the worker with `chitty add`. After the reviewer set TASK-286 to `done`, `chitty land` in the worktree printed:
`Error: changes outside TASK-286: chitty/tasks/TASK-301--delete-the-old-netlify-site-for-echonomicon-app.md`
`chitty land --help` offers no option. The agent had no documented way forward other than hand-moving files, which the guides forbid.

Suggested: allow new tickets whose `depends_on` includes the landing ticket (they are its follow-ups), or have `chitty add` on a task branch refuse and point to `chitty worktree plan`.

## Notes

### 2026-12-21T20:41:52Z quick-zinc-ibis

Suggestion origin: echonomicon

### 2026-12-21T20:47:39Z quick-zinc-ibis

Since TASK-10488, `chitty add` refuses on a ticket branch, but `src/chitty/roles/review.md` and `src/chitty/roles/work.md` still say to add a follow-up with `chitty add --depends-on <ID>`.

## History

- 2026-12-21T20:41:51Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:52Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:39Z quick-zinc-ibis: changed title, labels, priority, notes
- 2026-12-21T20:47:39Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-NMNCR2
- 2026-12-21T21:10:33Z plan-loop to-plan → planning
