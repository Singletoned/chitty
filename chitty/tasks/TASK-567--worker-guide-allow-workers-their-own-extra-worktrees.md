---
title: 'Worker guide: allow workers their own extra worktrees'
status: done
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

## Plan

Replace the worker guide worktree bullet with concise permissions and cleanup requirements, then format, run checks, and hand off for review.

## Notes

### 2026-12-02T18:17:34Z upbeat-coral-stoat

Runner picked this up by mistake: approving on the plan-loop page cleared the untestable owner. The person killed the run. Pi's commit befc3876d is left on this branch for the person to keep or discard.

### 2026-12-04T09:57:56Z jolly-ginger-quail

Reviewed: one bullet in `src/chitty/roles/work.md` replaced (2 lines -> 3), commit befc3876d.
1: pass - `git diff main...task-567 -- src` limits changes to the ticket worktree, own worktrees and temp dirs, and keeps reading other branches via Git or `chitty`.
2: pass - allows own extra worktrees and requires removing them before handoff.
3: pass - "Never change the main checkout or another agent's worktree."
4: pass - grows the guide by one line, wording stays general; `review.md` and code untouched.
Note: TASK-10283 edits the adjacent `work.md` bullet, so whichever lands second needs a trivial rebase.

### 2026-12-04T23:13:22Z witty-hazel-quail

Sump triage: the 2026-12-04 10:06 UTC runner attempt refused to reuse `.worktrees/task-567` while it had an unfinished rebase. The ticket subsequently landed (`76700591b`), and that worktree is no longer registered. This refusal protected an unfinished Git operation; no runner defect was established.

## Summary

Verified existing commit befc3876d in src/chitty/roles/work.md: permits owned extra worktrees, requires removing them before handoff, protects the main checkout and other agents' worktrees, and grows the guide by one line.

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
- 2026-12-02T17:07:27Z kind-ochre-stoat todo → doing
- 2026-12-02T18:12:37Z honest-amber-puffin: wrote the plan
- 2026-12-02T18:14:55Z honest-amber-puffin: changed summary
- 2026-12-02T18:17:34Z upbeat-coral-stoat: changed owner, notes
- 2026-12-02T18:17:34Z upbeat-coral-stoat doing → todo
- 2026-12-03T22:57:03Z youthful-jade-puffin: changed summary
- 2026-12-03T22:57:03Z youthful-jade-puffin todo → doing
- 2026-12-03T23:03:19Z youthful-jade-puffin doing → review
- 2026-12-04T09:57:56Z jolly-ginger-quail: changed notes
- 2026-12-04T09:57:56Z jolly-ginger-quail review → done
- 2026-12-04T23:13:22Z witty-hazel-quail: changed notes
- 2026-12-07T21:37:16Z plucky-ebony-falcon: changed owner
