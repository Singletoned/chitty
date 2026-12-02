---
title: "Worker guide: allow workers their own extra worktrees"
status: todo
labels:
  - quick-win
  - guide
  - untestable
created: 2026-11-22
---

## Description

Workers may use extra worktrees of their own, but the work guide reads as if they may not. Reword one bullet so it says what the owner decided.

On 2026-11-21 TASK-505 asked its worker to check behaviour in a detached worktree at another commit. The worker returned the ticket to `planning`, citing this bullet in `src/chitty/roles/work.md` (lines 15-16):

> Stay inside the ticket's worktree (temp dirs for tests and reading other branches via Git or `chitty` are fine).

That is a fair reading. The owner's rule (2026-11-21): workers must not change the main checkout or anyone else's worktree, but they may have more than one worktree if they need it.

### Change

Replace that bullet in `src/chitty/roles/work.md` with one of about the same length that says:

- change files only in the ticket's worktree, worktrees you create, and temp dirs; reading other branches via Git or `chitty` is fine;
- you may add your own worktrees (for example a detached one at another commit, to show a test fails there), and must remove them before handing off;
- never change the main checkout or another agent's worktree.

This replaces the bullet rather than adding one, so the guide grows by at most a line. Keep the wording general: the guide reaches every repository that uses Chitty.

### Out of scope

- `src/chitty/roles/review.md` (lines 17-19) already lets reviewers add a temporary merge-base worktree; leave it alone.
- Other guides and any code.

## History

- 2026-11-22T09:47:36Z friendly-jade-stoat → backlog
- 2026-11-22T09:47:36Z friendly-jade-stoat: changed notes
- 2026-11-30T20:31:32Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:31:42Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:38Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T14:35:40Z plan-loop: changed owner
- 2026-12-02T14:35:40Z plan-loop to-plan → planning
- 2026-12-02T14:36:28Z plan-loop: replaced notes; changed labels, owner, description
- 2026-12-02T14:36:28Z plan-loop planning → to-approve
- 2026-12-02T15:11:28Z human: changed owner
- 2026-12-02T15:11:28Z human to-approve → todo
