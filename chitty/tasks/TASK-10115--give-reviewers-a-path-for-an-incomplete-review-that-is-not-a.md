---
title: Give reviewers a path for an incomplete review that is not a fail
status: planning
labels:
  - epic:TASK-10148
owner: plan-loop
created: 2026-11-28
---

## Description

In circuitry, the 2026-11-23 review of CIRCUIT-106 recorded `Review failed (integration)` and set `blocked`, while its own note said "No implementation defect was found" and its screenshots showed criterion 3 met. Its only reason was that the reviewer had not finished the `design/REVIEW.md` checks it was meant to run itself. That breaks the review guide rule "Fail only for an unmet criterion or demonstrated defect", but the guide offers only pass, fail, or `blocked` for an external obstacle, so an unfinished review gets recorded as a failure of the work and needs a human to unpick it.

Suggested fix: in `chitty guide review`, say that the reviewer must finish the review it was given; not finishing is never a fail or a block. If it truly cannot continue, it leaves the ticket in `review`, changes nothing, and exits with a non-zero/explicit "review incomplete" result, so the runner retries the review instead of treating the ticket as defective. Optionally, have `chitty edit -s doing|blocked` warn when a review note has no `fail` line naming an unmet criterion or defect.

## Notes

Suggestion origin: circuitry

Decided with the person, 2026-11-28: make this a guide-wording (`untestable`) ticket: in `chitty guide review`, not finishing a review is never a fail or a block; a reviewer that cannot continue leaves the ticket in `review`, changes nothing, and says why. No runner change.

## History

- 2026-11-28T13:02:06Z mellow-pearl-adder → backlog
- 2026-11-28T13:02:06Z mellow-pearl-adder: changed notes
- 2026-11-28T20:23:01Z mellow-pearl-adder: changed notes
- 2026-11-30T20:30:13Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:42:06Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:42:28Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T10:50:59Z plan-loop: changed owner
- 2026-12-03T10:50:59Z plan-loop to-plan → planning
