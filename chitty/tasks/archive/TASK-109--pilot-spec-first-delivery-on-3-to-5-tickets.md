---
title: Pilot spec-first delivery on 3 to 5 tickets
status: backlog
labels:
  - epic:TASK-106
priority: high
depends_on:
  - TASK-108
  - TASK-107
  - TASK-124
  - TASK-126
  - TASK-120
  - TASK-127
  - TASK-136
  - TASK-149
  - TASK-147
  - TASK-153
created: 2026-11-03
---

## Description

Try the pipeline in `PLAN.md` ("Pipeline and feedback") by hand, on existing statuses, with no pipeline code, and use the result to decide which stages are worth building.

`TASK-107` must be done first, and `TASK-105` should be: Chitty runs from the ticket's worktree during the pilot, because running it from `main` forks a ticket that is on a branch.

Each pilot ticket gets the label `spec-first`, and a different session for every stage. Mapping onto today's statuses:

1. **Design** (`backlog`): written with the human to the ready definition. A fresh session then does the cold read, recorded with `--note`.
2. **Tests** (`backlog`): a fresh session writes failing tests from the ticket alone, on the ticket's branch, and notes the commit. The scripted check is that each test fails for the expected reason, not an import or setup error.
3. **Review-ticket** (`backlog` → `todo`): the human reads the ticket and tests together. Promotion to `todo` is the sign-off. A failure goes back with a note giving the cause.
4. **Work** (`todo` → `doing`): at most one ticket in `doing`, merged before the next starts. Before setting `review`, `git diff --exit-code <tests-commit> HEAD -- <test paths>` must pass and the tests must be green.
5. **Review-work** (`review`): a failure uses `Review failed (<cause>): ...`, its finding becomes a new criterion, and the next attempt is a fresh session. Stop for the human after the second failure on a ticket, ahead of the code's limit of three.

Sequence: use good models throughout on the first two tickets and label them `example`. Then use a cheap model for tests and work on the rest, to see what breaks. Candidates: `TASK-63`, `TASK-67`, `TASK-73`, `TASK-50`.

Decided with the human (2026-11-03): one ticket in work at a time. The human's available time is the limiting factor, so the pilot runs at the pace of review-ticket, with no deadline.

## Acceptance Criteria

- [ ] At least 3 tickets complete the full sequence, with at least one using a cheap model for tests and work
- [ ] Each pilot ticket records in `--summary` the model per stage, review rounds and failure causes, cold-read mismatches, predicted versus changed files, and approximate human time
- [ ] The report compares results with the `TASK-108` baseline, and gives a keep, change or drop decision for every stage, agreed with the human
- [ ] A retro is run on the pilot, including a check of what each spec test would have caught

## Notes

Model and cost per session now come from the `TASK-127` log, so the summary for each pilot ticket need only record the rest.

Rebase rewrites commits, so a tests-commit hash stops being on the branch after `chitty run` rebases. The old object stays available for `git diff`, so the check in step 4 still works, unless `main` changed the same test files.

Also needs `TASK-131`, split from `TASK-120`.

Also needs `TASK-136`, so the pilot's costs are measured without extensions a worker does not need.

Also needs `TASK-143`, and through it `TASK-141` and `TASK-142`, by the human's decision on 2026-11-04: the pilot should measure workers with the instructions they will keep.

Also needs `TASK-149` and `TASK-152`, the last parts of the split `TASK-127` and `TASK-131`, and `TASK-147`.

Also needs `TASK-153`: without it, every passed review stops an unattended loop.

Dependencies trimmed on 2026-11-06 at the human's request: the pilot runs by hand, so it doesn't need landing automation (`TASK-131`, `TASK-152`) or the smaller guide block (`TASK-143`). Every other dependency is done. Another candidate: `TASK-221` (pure edit validation with property tests), which suits spec-first well.

Archived in backlog triage (human approved, 2026-11-11): the spec-first pilot never ran; practice moved on, and TASK-255 is the pipeline change now.

## History

- 2026-11-03T10:27:47Z lively-panda → backlog
- 2026-11-03T10:28:26Z lively-panda: changed dependencies, acceptance criteria
- 2026-11-03T10:41:01Z lively-panda: changed dependencies, description
- 2026-11-03T12:40:41Z lively-panda: changed dependencies
- 2026-11-03T16:30:18Z lively-panda: changed dependencies
- 2026-11-03T16:46:07Z lively-panda: changed dependencies, notes
- 2026-11-03T17:26:54Z lively-panda: changed notes
- 2026-11-03T20:46:23Z lively-panda: changed dependencies, notes
- 2026-11-04T09:25:41Z lively-panda: changed dependencies, notes
- 2026-11-04T11:56:21Z lively-panda: changed dependencies, notes
- 2026-11-04T15:11:38Z mellow-newt: changed dependencies, notes
- 2026-11-04T15:12:08Z mellow-newt: changed dependencies, notes
- 2026-11-06T19:18:24Z youthful-toad: changed dependencies, notes
- 2026-11-11T10:17:01Z vivid-yellowhammer: changed notes
- 2026-11-11T10:17:01Z vivid-yellowhammer backlog → archived
