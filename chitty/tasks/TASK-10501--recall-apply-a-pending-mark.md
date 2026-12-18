---
title: 'Recall: apply a pending mark'
status: done
labels:
  - epic:recall
created: 2026-12-12
moved_from: TASK-P5ZXRR
---

## Description

`chitty edit --recall` (TASK-10502, done) writes a recall mark (`recalls/<ID>` under the Git common directory, `src/chitty/recall.py`) when the ticket is held or its newest copy is on a branch. Nothing applies marks yet; follow-up tickets will call this operation from `chitty run` startup, the runner and the planning loop.

Change: an operation in `run.py` or `store.py` (not `cli.py`) that applies every pending mark, or one ticket's mark. For each mark it takes, without waiting, the ticket's run lock (`src/chitty/locks.py`) and planning session lock (`<plan dir>/<ID>.lock`); if either is held elsewhere it skips that ticket, keeping the mark. Applying one mark:

- **Ticket `done` on `main`:** change nothing; fail naming the ticket, who recalled it and why, and saying to revert the landed commit or add a replacement ticket; delete the mark.
- **Ticket branch exists** (with or without a worktree; create one if missing): make the recall edit (below) on the branch copy first, so `main` never receives the branch's `done`; then use `_return_to_planning` (`src/chitty/run.py`): code commits listed in a note, ticket file on `main`, branch and worktree removed, code never on `main`. Uncommitted changes or an unfinished rebase in the worktree: change nothing, keep the mark, fail.
- **Plan worktree exists:** keep it, add its path to the note, remove the ticket's `<plan dir>/<ID>.yaml` and `.session`.
- **Recall edit** (on `main` if no ticket branch): the ticket becomes `planning`, owned and claimed by the mark's actor, with the mark's text as the note, unchanged (it is already escaped). No escalation to a human. The mark is deleted last.

A failed mark does not stop the others; afterwards one `ChittyError` names every failure. A caller applying a ticket's existing mark therefore sees: an error (failed), or no error and the mark gone (applied), or no error and the mark still there (skipped because held).

Safe to repeat: interrupted at any point, applying again ends the same, with one recall note and one code-commit note (none for a ticket-only branch). Cherry-pick `cd1302172` (on no branch), which makes `_return_to_planning` resume after copying the ticket.

Out of scope: callers (separate tickets).

## Acceptance Criteria

- [x] `tests/test_recall.py::test_apply_recall_branch`: for a ticket in `doing`, `review`, `blocked`, and `done` on its branch, with a code branch, a ticket-only branch, and a branch with no worktree, applying leaves it `planning` on `main`, owned and claimed by the recaller, with the note; code not on `main`; branch, worktree and mark gone. A ticket whose run or planning lock another process holds is skipped, no error, mark kept.
- [x] `tests/test_recall.py::test_apply_recall_plan_worktree`: a `planning` ticket with a plan worktree and record ends `planning` on `main`, claimed by the recaller, with the note and worktree path; worktree kept; its record, session file and mark gone; another ticket's record stays.
- [x] `tests/test_recall.py::test_apply_recall_recovery`: parametrised over each interruption point (after the branch recall edit, after the code-commit note, after the copy to `main`, after worktree removal, after branch deletion, before mark deletion), for a code branch and a ticket-only branch, applying again ends as in criterion 1 with one recall note and the right number of code-commit notes. Not a property test: the points are a small fixed set.
- [x] `tests/test_recall.py::test_apply_recall_failures`: with three marks (a ticket worktree that is dirty, or in a second run stopped mid-rebase, a ticket `done` on `main`, and a clean ticket), one error names the dirty paths and the landed ticket's recaller, reason and revert-or-replace; the dirty ticket is unchanged with its mark kept; the landed ticket is unchanged with its mark deleted; the clean ticket is recalled.
- [x] `tests/test_recall.py::test_apply_recall_note_text`: a Hypothesis property test over valid note text (Markdown, asterisks, Unicode): a held recall then applied leaves the same note text and actor, once, as an unheld recall of the same text.

## Plan

Cherry-pick return-to-planning recovery; implement nonblocking locked mark application with resumable branch cleanup and preserved stamped notes, then exercise branch, plan, failure and interruption cases.

## Notes

### 2026-12-18T15:12:35Z lively-ginger-wren

Cherry-picked cd1302172 as 76c68a234; make check passes. Pending recall application and acceptance tests remain unimplemented.

### 2026-12-18T15:22:32Z lively-ginger-wren

Decided: the code-commit-note interruption for a ticket-only branch -> interrupt after its recall edit, because no code-commit note exists for that branch. The new branch test failed against the pre-implementation code at import: apply_recalls did not exist.

### 2026-12-18T15:32:12Z lively-ginger-wren

Decided: record an applied-recall history event keyed by the mark file identity, because the same actor can create multiple recalls in one second and note headings alone cannot distinguish a retry from a new recall. Plan-loop worktrees are also found by their conventional branch when the record has not yet been written.

### 2026-12-18T15:52:07Z sunny-silver-zander

Reviewed: checks and full suite pass; pre-implementation tests fail to collect because apply_recalls is absent.
1: pass - test_apply_recall_branch covers statuses, branch kinds and both locks; pytest tests/test_recall.py passed.
2: pass - test_apply_recall_plan_worktree verifies claim, retained worktree and record cleanup.
3: pass - test_apply_recall_recovery covers all specified interruption points for both branch kinds.
4: pass - test_apply_recall_failures covers dirty and rebasing branches alongside landed and clean tickets.
5: pass - test_apply_recall_note_text compares held and unheld recalls across generated text.
Baseline: applied test diff to detached 26b4e9fff; pytest tests/test_recall.py -q failed collection with ImportError: cannot import name apply_recalls. make check passed; make test passed (2183 tests).

## Summary

Implemented nonblocking application of one or all pending recalls, including resumable branch return, planning-session cleanup, and aggregated failures. Added branch, lock, recovery, failure, note-text and planning-worktree tests. Verified make check and make test (2182 passed; coverage 93.69%).

## History

- 2026-12-12T21:43:46Z plan-loop → planning
- 2026-12-12T21:46:25Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:47:24Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:52:07Z plan-loop planning → cold-read
- 2026-12-12T21:52:38Z plan-loop: cold read
- 2026-12-12T21:52:39Z plan-loop cold-read → planning
- 2026-12-12T21:52:53Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:52:55Z plan-loop planning → cold-read
- 2026-12-12T21:53:20Z plan-loop: cold read
- 2026-12-12T21:53:22Z plan-loop cold-read → planning
- 2026-12-12T21:53:34Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:53:36Z plan-loop planning → cold-read
- 2026-12-12T21:54:01Z plan-loop: cold read
- 2026-12-12T21:54:02Z plan-loop cold-read → planning
- 2026-12-12T21:54:10Z plan-loop: changed description, acceptance criteria
- 2026-12-12T21:54:11Z plan-loop planning → cold-read
- 2026-12-12T21:55:06Z plan-loop: cold read
- 2026-12-12T21:55:07Z plan-loop cold-read → planning
- 2026-12-12T22:16:29Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:16:31Z plan-loop planning → cold-read
- 2026-12-12T22:16:57Z plan-loop: cold read
- 2026-12-12T22:16:59Z plan-loop cold-read → planning
- 2026-12-12T22:17:07Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:17:08Z plan-loop planning → cold-read
- 2026-12-12T22:17:42Z plan-loop: cold read
- 2026-12-12T22:17:43Z plan-loop cold-read → planning
- 2026-12-12T22:17:50Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:17:51Z plan-loop planning → cold-read
- 2026-12-12T22:18:24Z plan-loop: cold read
- 2026-12-12T22:18:25Z plan-loop cold-read → planning
- 2026-12-12T22:18:40Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:18:48Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:18:51Z plan-loop planning → cold-read
- 2026-12-12T22:19:17Z plan-loop: cold read
- 2026-12-12T22:19:19Z plan-loop cold-read → planning
- 2026-12-12T22:19:26Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:19:27Z plan-loop planning → cold-read
- 2026-12-12T22:20:03Z plan-loop: cold read
- 2026-12-12T22:20:04Z plan-loop cold-read → planning
- 2026-12-12T22:20:12Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:20:13Z plan-loop planning → cold-read
- 2026-12-12T22:20:41Z plan-loop: cold read
- 2026-12-12T22:20:42Z plan-loop cold-read → planning
- 2026-12-12T22:20:56Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:20:59Z plan-loop planning → cold-read
- 2026-12-12T22:21:32Z plan-loop: cold read
- 2026-12-12T22:21:33Z plan-loop cold-read → planning
- 2026-12-12T22:21:39Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:21:41Z plan-loop planning → cold-read
- 2026-12-12T22:22:16Z plan-loop: cold read
- 2026-12-12T22:22:17Z plan-loop cold-read → planning
- 2026-12-12T22:23:03Z plan-loop: changed title, description, acceptance criteria
- 2026-12-12T22:23:10Z plan-loop planning → cold-read
- 2026-12-12T22:23:39Z plan-loop: cold read
- 2026-12-12T22:23:40Z plan-loop cold-read → planning
- 2026-12-12T22:23:59Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:24:00Z plan-loop planning → cold-read
- 2026-12-12T22:24:31Z plan-loop: cold read
- 2026-12-12T22:24:33Z plan-loop cold-read → planning
- 2026-12-12T22:25:14Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:25:15Z plan-loop planning → cold-read
- 2026-12-12T22:25:45Z plan-loop: cold read
- 2026-12-12T22:25:47Z plan-loop cold-read → planning
- 2026-12-12T22:26:11Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:26:13Z plan-loop planning → cold-read
- 2026-12-12T22:26:39Z plan-loop: cold read
- 2026-12-12T22:26:41Z plan-loop cold-read → planning
- 2026-12-12T22:27:06Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:27:07Z plan-loop planning → cold-read
- 2026-12-12T22:27:35Z plan-loop: cold read
- 2026-12-12T22:27:36Z plan-loop cold-read → planning
- 2026-12-12T22:28:09Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:28:10Z plan-loop planning → cold-read
- 2026-12-12T22:28:43Z plan-loop: cold read
- 2026-12-12T22:28:44Z plan-loop cold-read → planning
- 2026-12-12T22:29:03Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:29:05Z plan-loop planning → cold-read
- 2026-12-12T22:29:32Z plan-loop: cold read
- 2026-12-12T22:29:34Z plan-loop cold-read → planning
- 2026-12-12T22:29:56Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:29:58Z plan-loop planning → cold-read
- 2026-12-12T22:30:26Z plan-loop: cold read
- 2026-12-12T22:30:27Z plan-loop cold-read → planning
- 2026-12-12T22:37:07Z plan-loop: replaced notes
- 2026-12-12T22:37:07Z plan-loop planning → to-approve
- 2026-12-12T22:37:17Z plan-loop: renumbered from TASK-P5ZXRR
- 2026-12-12T23:39:56Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:40:54Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:40:54Z plan-loop to-approve → planning
- 2026-12-12T23:41:16Z plan-loop planning → cold-read
- 2026-12-12T23:41:48Z plan-loop: cold read
- 2026-12-12T23:41:49Z plan-loop cold-read → planning
- 2026-12-12T23:42:32Z plan-loop: changed title, description, acceptance criteria
- 2026-12-12T23:42:35Z plan-loop planning → cold-read
- 2026-12-12T23:43:04Z plan-loop: cold read
- 2026-12-12T23:43:05Z plan-loop cold-read → planning
- 2026-12-12T23:43:25Z plan-loop: changed description, acceptance criteria
- 2026-12-12T23:43:27Z plan-loop planning → cold-read
- 2026-12-12T23:44:02Z plan-loop: cold read
- 2026-12-12T23:44:03Z plan-loop cold-read → planning
- 2026-12-12T23:45:50Z plan-loop: replaced notes
- 2026-12-12T23:45:50Z plan-loop planning → to-approve
- 2026-12-17T17:35:00Z human to-approve → todo
- 2026-12-18T02:11:04Z plucky-jade-badger todo → doing
- 2026-12-18T02:15:04Z plucky-jade-badger: ran work with agent_command
- 2026-12-18T02:15:29Z plucky-jade-badger: wrote the plan
- 2026-12-18T02:16:35Z plucky-jade-badger: changed notes
- 2026-12-18T02:18:38Z plucky-jade-badger: changed owner, notes
- 2026-12-18T02:18:38Z plucky-jade-badger doing → to-plan
- 2026-12-18T02:18:54Z plucky-jade-badger: changed notes
- 2026-12-18T08:46:50Z plan-loop: changed owner
- 2026-12-18T08:46:50Z plan-loop to-plan → planning
- 2026-12-18T08:48:10Z plan-loop: replaced notes; changed title, dependencies, description, acceptance criteria
- 2026-12-18T08:48:48Z plan-loop planning → cold-read
- 2026-12-18T08:49:25Z plan-loop: cold read
- 2026-12-18T08:49:27Z plan-loop cold-read → planning
- 2026-12-18T08:53:23Z plan-loop: changed description, acceptance criteria
- 2026-12-18T08:53:40Z plan-loop planning → cold-read
- 2026-12-18T08:54:26Z plan-loop: cold read
- 2026-12-18T08:54:29Z plan-loop cold-read → planning
- 2026-12-18T08:57:33Z plan-loop: changed description, acceptance criteria
- 2026-12-18T08:57:44Z plan-loop planning → cold-read
- 2026-12-18T08:58:23Z plan-loop: cold read
- 2026-12-18T08:58:25Z plan-loop cold-read → planning
- 2026-12-18T09:01:08Z plan-loop: changed description, acceptance criteria
- 2026-12-18T09:01:18Z plan-loop planning → cold-read
- 2026-12-18T09:02:00Z plan-loop: cold read
- 2026-12-18T09:02:02Z plan-loop cold-read → planning
- 2026-12-18T09:03:38Z plan-loop: changed description, acceptance criteria
- 2026-12-18T09:04:05Z plan-loop planning → cold-read
- 2026-12-18T09:04:42Z plan-loop: cold read
- 2026-12-18T09:04:49Z plan-loop cold-read → planning
- 2026-12-18T09:06:06Z plan-loop: changed description
- 2026-12-18T09:06:23Z plan-loop: changed acceptance criteria
- 2026-12-18T09:06:31Z plan-loop planning → cold-read
- 2026-12-18T09:07:24Z plan-loop: cold read
- 2026-12-18T09:07:31Z plan-loop cold-read → planning
- 2026-12-18T09:07:48Z plan-loop: changed description, acceptance criteria
- 2026-12-18T09:07:50Z plan-loop planning → cold-read
- 2026-12-18T09:08:25Z plan-loop: cold read
- 2026-12-18T09:08:27Z plan-loop cold-read → planning
- 2026-12-18T09:08:35Z plan-loop planning → to-approve
- 2026-12-18T09:09:44Z plan-loop: changed owner
- 2026-12-18T15:07:41Z human to-approve → todo
- 2026-12-18T15:08:58Z lively-ginger-wren todo → doing
- 2026-12-18T15:11:38Z lively-ginger-wren: ran work with agent_command
- 2026-12-18T15:12:04Z lively-ginger-wren: wrote the plan
- 2026-12-18T15:12:35Z lively-ginger-wren: changed notes
- 2026-12-18T15:22:32Z lively-ginger-wren: changed notes
- 2026-12-18T15:32:12Z lively-ginger-wren: changed notes
- 2026-12-18T15:34:48Z lively-ginger-wren: changed summary
- 2026-12-18T15:37:24Z lively-ginger-wren: changed owner
- 2026-12-18T15:37:24Z lively-ginger-wren doing → review
- 2026-12-18T15:45:15Z sunny-silver-zander: ran review with agent_command
- 2026-12-18T15:52:07Z sunny-silver-zander: changed notes; ticked acceptance criteria
- 2026-12-18T15:52:07Z sunny-silver-zander review → done
