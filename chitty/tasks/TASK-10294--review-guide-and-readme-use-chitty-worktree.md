---
title: 'Review guide and README: use `chitty worktree`'
status: done
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10290
created: 2026-12-03
moved_from: TASK-SRVV2H
---

## Description

The person decided (2026-12-03) that everything that creates a worktree should use `chitty worktree`. Reviewers make merge-base worktrees by hand and without setup, so a test there may not run. Use the detached kind from `TASK-10290`.

In `src/chitty/roles/review.md`:

- In the bullet starting "Stay inside the ticket's worktree", replace "a temporary merge-base worktree for verifying test failures" with "temporary detached worktrees".
- In the bullet starting "For each non-regression test", replace "in a temporary merge-base worktree, run it, then remove that worktree" with "in the worktree `chitty worktree detached <ID>-base --at <merge base>` prints, run it, then `git worktree remove --force <path>`". In the same bullet, replace "a quick scratch fault injection in a temp worktree" with "fault injection in one `--at HEAD`".

In `README.md`, in the paragraph starting "To develop Chitty itself", replace "run `make install` after creating a worktree before using its development commands" with "create worktrees with `chitty worktree`, which runs `make install` there".

The edits replace text, and the review guide must not gain words (`wc -w`).

Out of scope: the setup guide (`TASK-10299`), the general, work and plan guides (`TASK-10283`), the work guide's own-worktrees bullet (`TASK-567`), and preparing a review by hand (`TASK-10301`).

## Plan

Replace manual temporary worktree wording in src/chitty/roles/review.md and README.md with chitty worktree detached and chitty worktree, checking that review.md does not gain words.

## Notes

### 2026-12-07T08:57:15Z golden-khaki-eel

Reviewed: The requested text replacements are present; make check passes.
1: pass - The worktree exception names temporary detached worktrees.
2: pass - The test verification bullet uses chitty worktree detached, forced removal, and --at HEAD for fault injection.
3: pass - README directs developers to chitty worktree and its make install setup.
4: pass - wc -w reports 683 words both at main and HEAD; the complete diff stays in scope.

## Summary

Updated src/chitty/roles/review.md to use chitty worktree detached (word count unchanged at 644) and updated README.md to direct developers to chitty worktree.

## History

- 2026-12-03T15:33:20Z plan-loop → to-plan
- 2026-12-03T15:33:23Z plan-loop: renumbered from TASK-SRVV2H
- 2026-12-03T23:33:24Z plan-loop: changed owner
- 2026-12-03T23:33:24Z plan-loop to-plan → planning
- 2026-12-03T23:34:27Z plan-loop: changed title, labels, owner, description
- 2026-12-03T23:34:27Z plan-loop planning → to-approve
- 2026-12-04T09:08:24Z human: changed owner
- 2026-12-04T09:08:24Z human to-approve → todo
- 2026-12-06T21:50:47Z youthful-umber-vole: changed owner
- 2026-12-06T21:50:47Z youthful-umber-vole todo → doing
- 2026-12-06T21:51:30Z youthful-umber-vole: wrote the plan
- 2026-12-06T21:54:45Z youthful-umber-vole: changed owner, summary
- 2026-12-06T21:54:45Z youthful-umber-vole doing → review
- 2026-12-07T08:47:55Z human: changed labels
- 2026-12-07T08:57:15Z golden-khaki-eel: changed notes
- 2026-12-07T08:57:15Z golden-khaki-eel review → done
