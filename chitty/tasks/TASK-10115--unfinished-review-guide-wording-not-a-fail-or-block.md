---
title: 'Unfinished review guide wording: not a fail or block'
status: done
labels:
  - epic:TASK-10148
created: 2026-11-28
---

## Description

In circuitry, a review of `circuitry CIRCUIT-106` recorded `Review failed (integration)` and set `blocked`, although its note said no implementation defect was found and its screenshots showed the criterion met. The only reason was that the reviewer had not finished the `design/REVIEW.md` checks it was meant to run itself. The review guide offers only pass, fail, or `blocked` for an external obstacle, so the unfinished review was recorded as a failure of the work and a person had to unpick it.

Change `src/chitty/roles/review.md` (served by `chitty guide review`) so it says, in about these words:

> Finish the review you were given, including checks you were told to run yourself; not finishing is never a fail or `blocked`. If you truly cannot go on, leave the ticket in `review`, change nothing, and say why in your reply.

Put it beside the sentence "If missing resources limit verification, report the limit ..." in the "Inspect every acceptance criterion" bullet, which covers the related case. `blocked` for a real external obstacle stays as it is.

No runner change is needed: when a review agent leaves its ticket in `review`, `_agent_sessions` in `src/chitty/run.py` resumes it once with `continuation_prompt`, then asks for `Stopped because: <reason>`, then records the ticket as `error` with that output for a repair agent or person. The guide grows by about two lines; this is justified because the missing rule cost a person a manual unpick, and no existing line covers it to cut.

Out of scope: runner changes, changing `continuation_prompt`, and a warning on `chitty edit -s doing|blocked` for notes without a `fail` line. The wider review verdict design stays with the parent, `TASK-10148`.

## Plan

Add the unfinished-review rule beside the missing-resources sentence in src/chitty/roles/review.md, verify checks and tests pass, commit, and move to review.

## Notes

### 2026-12-07T08:52:49Z jolly-jade-adder

Reviewed: Guide wording and placement match the requested rule; the existing external-obstacle guidance remains unchanged. The checkout guide command serves the new text. make check passed; make test passed (1783 tests, 757 subtests). No numbered acceptance criteria or new tests were specified.

## Summary

Added the unfinished-review rule beside the missing-resources sentence in src/chitty/roles/review.md so unfinished reviews stay in review rather than failing or blocking the ticket.

## History

- 2026-11-28T13:02:06Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:06Z mellow-pearl-adder: changed notes
- 2026-11-28T20:23:01Z mellow-pearl-adder: changed notes
- 2026-11-30T20:30:13Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:42:06Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:28Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T10:50:59Z plan-loop: changed owner
- 2026-12-03T10:50:59Z plan-loop to-plan → planning
- 2026-12-03T10:52:02Z plan-loop: replaced notes; changed title, labels, owner, description
- 2026-12-03T10:52:02Z plan-loop planning → to-approve
- 2026-12-05T23:19:28Z human: changed owner
- 2026-12-05T23:19:28Z human to-approve → todo
- 2026-12-06T21:47:38Z youthful-umber-vole: changed owner
- 2026-12-06T21:47:38Z youthful-umber-vole todo → doing
- 2026-12-06T21:48:16Z youthful-umber-vole: wrote the plan
- 2026-12-06T21:51:58Z youthful-umber-vole: changed owner, summary
- 2026-12-06T21:51:58Z youthful-umber-vole doing → review
- 2026-12-07T08:47:52Z human: changed labels
- 2026-12-07T08:52:49Z jolly-jade-adder: changed notes
- 2026-12-07T08:52:49Z jolly-jade-adder review → done
