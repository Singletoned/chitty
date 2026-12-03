---
title: "Cold-reader agent: follow the checkout the guide names"
status: todo
labels:
  - untestable
  - epic:TASK-376
depends_on:
  - TASK-10069
created: 2026-12-03
moved_from: TASK-JHMT2E
---

## Description

Once `TASK-10069` lands, `chitty guide cold-read <ID>` run in the main checkout names the worktree that holds the ticket and the Chitty command to run there. Step 1 of `.claude/agents/cold-reader.md` still tells the reader to work in "the checkout named in the prompt" and to use `.venv/bin/chitty` for every command, which fails with exit 127 in plan worktrees (they have no `.venv`).

Rewrite step 1 to: run `.venv/bin/chitty guide cold-read <ID>` in the main checkout (the first path `git worktree list` prints), then work in the checkout and with the Chitty command the guide names. Drop the two phrases above. Keep step 1 the same length or shorter: agents read this file every cold read.

Out of scope: the cold-read trial note in `AGENTS.md`; `src/chitty/roles/cold-read.md`.

## History

- 2026-12-03T09:09:34Z plan-loop → to-approve
- 2026-12-03T09:10:43Z plan-loop: renumbered from TASK-JHMT2E
- 2026-12-03T11:39:47Z human: changed owner
- 2026-12-03T11:39:47Z human to-approve → todo
