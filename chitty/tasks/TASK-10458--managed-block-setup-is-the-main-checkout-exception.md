---
title: 'Managed block: setup is the main-checkout exception'
status: todo
labels:
  - untestable
  - owner:agy
priority: high
difficulty: low
created: 2026-12-11
moved_from: TASK-FYJYW7
---

## Description

The managed `AGENTS.md` block (`src/chitty/guide.md`) says: "Never commit your changes on `main`", and to use a `plan/` or `hotfix/` worktree outside ticket work. But `chitty init` refuses linked worktrees (`src/chitty/store.py`, "cannot run in linked worktree"), and `chitty guide setup` says setup changes belong in the main checkout. In plinth on 2026-12-09 an agent made a useless `plan/runner-setup` worktree and then had to break the rule to set up the runner.

Change: add one sentence to that paragraph of `src/chitty/guide.md`: repository setup changes (`chitty init` and the config edits `chitty guide setup` describes) are the exception, and are made and committed in the main checkout. Do not change the setup guide's own steps, such as trying commands in a throwaway worktree. Every agent reads the block, so cut words elsewhere in the same paragraph to keep its length about the same.

Out of scope: letting `chitty init` run in a worktree.

## History

- 2026-12-11T09:39:33Z youthful-russet-wren → backlog
- 2026-12-11T09:39:33Z youthful-russet-wren: changed notes
- 2026-12-11T09:42:38Z youthful-russet-wren backlog → planning
- 2026-12-11T09:42:51Z youthful-russet-wren: replaced notes; changed title, labels, priority, difficulty, description
- 2026-12-11T09:44:01Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:44:24Z youthful-russet-wren: cold read
- 2026-12-11T09:44:27Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:45:24Z youthful-russet-wren: changed description
- 2026-12-11T09:46:33Z youthful-russet-wren planning → cold-read
- 2026-12-11T09:46:47Z youthful-russet-wren: cold read
- 2026-12-11T09:46:50Z youthful-russet-wren cold-read → planning
- 2026-12-11T09:49:29Z youthful-russet-wren: changed owner
- 2026-12-11T09:49:29Z youthful-russet-wren planning → todo
- 2026-12-11T09:49:36Z youthful-russet-wren: renumbered from TASK-FYJYW7
