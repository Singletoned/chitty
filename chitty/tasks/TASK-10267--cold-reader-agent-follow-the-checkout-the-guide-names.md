---
title: 'Cold-reader agent: follow the checkout the guide names'
status: done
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

## Plan

Rewrite step 1 of .claude/agents/cold-reader.md to run .venv/bin/chitty guide cold-read <ID> in the main checkout and then use the checkout and Chitty command named by the guide, keeping step 1 concise. Commit and hand off for review.

## Notes

### 2026-12-04T09:58:08Z jolly-ginger-quail

Reviewed: step 1 of `.claude/agents/cold-reader.md` rewritten, 6 lines -> 4.
1: pass - runs `.venv/bin/chitty guide cold-read <ID>` in the main checkout (first `git worktree list` path), then works in the checkout and with the command the guide names; TASK-10069 is `done`.
2: pass - "the checkout named in the prompt" and "Use that `.venv/bin/chitty` for every Chitty command" are gone.
3: pass - `AGENTS.md` and `src/chitty/roles/cold-read.md` untouched.

## Summary

Rewrote step 1 of .claude/agents/cold-reader.md (shortened from 6 to 4 lines) to run .venv/bin/chitty guide cold-read <ID> in the main checkout and then work in the checkout and with the Chitty command named by the guide.

## History

- 2026-12-03T09:09:34Z plan-loop → to-approve
- 2026-12-03T09:10:43Z plan-loop: renumbered from TASK-JHMT2E
- 2026-12-03T11:39:47Z human: changed owner
- 2026-12-03T11:39:47Z human to-approve → todo
- 2026-12-03T23:08:53Z youthful-jade-puffin: wrote the plan
- 2026-12-03T23:08:53Z youthful-jade-puffin todo → doing
- 2026-12-03T23:14:39Z youthful-jade-puffin: changed summary
- 2026-12-03T23:14:39Z youthful-jade-puffin doing → review
- 2026-12-04T09:58:08Z jolly-ginger-quail: changed notes
- 2026-12-04T09:58:08Z jolly-ginger-quail review → done
