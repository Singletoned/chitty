---
title: chitty init migration misses ticket branches, so list stays broken
status: planning
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

Chitty 0.10.0, project shelfpath. `chitty list` on `main` failed with:

`Error: task-5:chitty/tasks/TASK-5--let-users-manage-their-personal-shelves.md: parent was replaced by epic:<ID> labels; run chitty init in the main checkout to migrate`

`chitty init` had already been run on `main` (commit "chitty: initialize and enable autocommit" converted every `parent:` to an `epic:` label). Running it again printed "Already up to date", but `list` still failed. The stale files were on the open ticket branches `task-1`, `task-5` and `task-7` (worktrees under `.worktrees/`). Those branches were cut before the migration and still had `parent:` in all their task files. The `task-5:` prefix in the error is the branch name, but it reads like a ticket ID, so the error's advice pointed the wrong way.

Manual fix: rebase each branch onto `main`. `task-1` rebased cleanly. `task-5` and `task-7` conflicted on frontmatter (branch `status:` change against the new `labels:` block), and every commit in the branch hit the same conflict. With `-X theirs` the `parent:` line went away but so did the `epic:` label, which then had to be re-added with `chitty edit --add-label`. That re-add was refused for TASK-7 because another agent holds its planning claim, so TASK-7 is left without its `epic:TASK-5` label.

What would have prevented it:
1. `chitty init` also migrates every open ticket branch or worktree (or at least lists the ones that need it).
2. Reads of ticket branches accept legacy `parent:` and treat it as `epic:<ID>`, so one stale branch cannot break `chitty list` for the whole project.
3. The error says "on branch task-5" explicitly and says how to fix that branch, not "run init in the main checkout".

## Notes

### 2026-12-02T15:48:25Z kind-ebony-gannet

Suggestion origin: shelfpath

### 2026-12-03T19:42:34Z kind-ebony-gannet

Reopened (the person, 2026-12-03): the drop was wrong. `chitty list --all` fails in the Chitty repository because `task-384-before-rebuild` still has `parent` in `TASK-384`, and the error advises `chitty init`.

## History

- 2026-12-02T15:48:25Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:25Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:34Z kind-ebony-gannet: changed labels
- 2026-12-02T17:14:08Z kind-ebony-gannet: changed summary
- 2026-12-02T17:14:08Z kind-ebony-gannet backlog → dropped
- 2026-12-03T19:42:34Z kind-ebony-gannet: changed labels, notes, summary
- 2026-12-03T19:42:34Z kind-ebony-gannet dropped → to-plan
- 2026-12-03T20:04:55Z plan-loop: changed owner
- 2026-12-03T20:04:55Z plan-loop to-plan → planning
