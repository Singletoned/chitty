---
title: 'Flaky tests are bugs: say so in the work and review guides'
status: todo
labels:
  - untestable
  - guide
  - epic:TASK-10152
  - owner:agy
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
