---
title: 'Flaky tests are bugs: say so in the work and review guides'
status: done
labels:
  - untestable
  - guide
  - epic:TASK-10152
  - owner:human
created: 2026-11-22
---

## Description

The person's rule: a test that passes and fails on the same code is a bug, in the code or in the test. Never rerun it to get a pass. Neither `src/chitty/roles/work.md` nor `src/chitty/roles/review.md` mentions flaky tests today, so agents rerun until green and the bug stays.

Add one bullet to each guide. Guides reach every repository, so the wording stays general.

In `src/chitty/roles/work.md`, after the bullet "For a bug-fix test, confirm it fails without the fix and note the result.":

> - A test that passes and fails on the same code is a bug, in the code or in the test: never rerun it to get a pass. Note the test, its input and its output with `--note`. Fix it if your change caused it; otherwise `chitty suggest` a bug, and if it stops `-s review`, set `-s blocked`.

The worker uses `chitty suggest`, not `chitty add`, because the same guide forbids adding tickets on a ticket branch. A flake outside the change is an external obstacle, which that guide already sends to `blocked`.

In `src/chitty/roles/review.md`, after the bullet starting "Fail only for an unmet criterion or demonstrated defect.":

> - A test that passes and fails on the same code is a bug, in the code or in the test: never rerun it to get a pass. Put the test, its input and its output in the note. Fail the review if the ticket's change caused it; otherwise file a bug with `chitty add` and judge the ticket on the rest.

Each guide grows by about three lines and nothing is cut: no existing bullet covers flaky tests, and rerunning to green hides real bugs in every repository that uses Chitty.

Out of scope: the runner's own handling of flaky failures on `main` (children of TASK-10149), and any other guide.

## Plan

Replace the flaky-test bullets in `src/chitty/roles/work.md` and `src/chitty/roles/review.md` with the shorter, clearer wording requested in the review note (using "don't rerun it just to get a pass" and tightening both bullets while preserving all requirements). Verify with `make check`, `make test`, and rendering both guides.

## Notes

### 2026-12-11T11:10:42Z mellow-dusky-crane

Review failed (work): "never rerun it to get a pass" is too strongly worded (it can be read as "never rerun it", even to reproduce or diagnose) and both bullets can be tightened while keeping every requirement.
defect: fail - Replace the new bullets with this clearer, shorter wording:

In `src/chitty/roles/work.md`:
- A test that passes and fails on the same code is a bug (code or test): don't
  rerun it just to get a pass. Note the test, input and output with `--note`;
  fix it if your change caused it, else `chitty suggest` a bug (and `-s blocked`
  if it stops `-s review`).

In `src/chitty/roles/review.md`:
- A test that passes and fails on the same code is a bug (code or test): don't
  rerun it just to get a pass. Put the test, input and output in the note. Fail
  if the ticket caused it; else file a bug with `chitty add` and judge the rest.

### 2026-12-11T16:13:22Z mellow-dusky-crane

Reviewed: Both `src/chitty/roles/work.md` and `src/chitty/roles/review.md` now carry the clearer, shorter flaky-test bullets in the right positions, keeping every requirement from the ticket and replacing "never rerun it to get a pass" with "don't rerun it just to get a pass". Worktree is clean and no unintended files were changed.

## Summary

Updated the flaky-test bullets in `src/chitty/roles/work.md` (after the bug-fix test bullet) and `src/chitty/roles/review.md` (after the "Fail only for an unmet criterion or demonstrated defect." bullet) using the shorter, clearer wording requested in the review note ("don't rerun it just to get a pass").

Verified rendered guides with `.venv/bin/chitty guide work` and `.venv/bin/chitty guide review`, and verified `make check` and `make test` pass (1924 passed, 759 subtests passed).

## History

- 2026-11-22T17:16:40Z plucky-umber-wren → backlog
- 2026-11-30T20:30:07Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:31:45Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:49Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T22:11:31Z sunny-bronze-yellowhammer: changed title
- 2026-11-30T22:11:33Z sunny-bronze-yellowhammer: changed description
- 2026-11-30T22:12:08Z sunny-bronze-yellowhammer: changed title
- 2026-12-01T16:41:47Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-07T21:36:59Z plucky-ebony-falcon: changed owner
- 2026-12-07T21:41:51Z plan-loop: changed owner
- 2026-12-07T21:41:51Z plan-loop to-plan → planning
- 2026-12-07T21:42:37Z plan-loop: changed owner, description
- 2026-12-07T21:42:37Z plan-loop planning → to-approve
- 2026-12-09T22:42:40Z human: changed owner
- 2026-12-09T22:42:40Z human to-approve → todo
- 2026-12-11T09:21:46Z brisk-ochre-falcon: changed owner
- 2026-12-11T09:23:54Z brisk-jade-jay: changed owner
- 2026-12-11T09:23:54Z brisk-jade-jay todo → doing
- 2026-12-11T09:26:59Z brisk-jade-jay: ran work with agent_commands.agy
- 2026-12-11T09:28:01Z brisk-jade-jay: wrote the plan
- 2026-12-11T09:31:43Z sunny-amber-heron: ran work with agent_commands.agy
- 2026-12-11T09:36:38Z sunny-amber-heron: changed owner, summary
- 2026-12-11T09:36:38Z sunny-amber-heron doing → review
- 2026-12-11T11:10:42Z mellow-dusky-crane: changed owner, notes
- 2026-12-11T11:10:42Z mellow-dusky-crane review → doing
- 2026-12-11T11:32:20Z calm-quartz-badger: ran work with agent_commands.agy
- 2026-12-11T11:32:49Z calm-quartz-badger: wrote the plan
- 2026-12-11T11:37:38Z calm-quartz-badger: changed owner, summary
- 2026-12-11T11:37:38Z calm-quartz-badger doing → review
- 2026-12-11T16:13:22Z mellow-dusky-crane: changed notes
- 2026-12-11T16:13:22Z mellow-dusky-crane review → done
