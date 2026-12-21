---
title: 'Repair with no code change: keep the ticket in `review`'
status: todo
labels:
  - bug
priority: medium
created: 2026-12-21
moved_from: TASK-V7R5Z2
---

## Description

When a repair agent under `chitty run --errors` returns a ticket to `review` and the ticket's branch changes only ticket files, the runner overrides it and sets the ticket to `blocked`. This is wrong when the cause was outside the repository, or when the ticket needs no code.

This happened to plinth `TASK-13`, which only runs checks. Its reviewer stopped for lack of authorization, so the ticket went to `error`. The owner fixed that in their global agent instructions. The repair agent then ran every check successfully and set `review`, but the runner blocked the ticket. A person had to read the log and move it back, and the next review passed.

The rule was added (TASK-364) to avoid reviews with nothing to review. Since TASK-10479, reviewers accept such tickets: they judge a ticket-only change on its notes and the evidence, and fail it back to `doing` if the work is not done.

Change, in the `if repairing:` part of `_run_ticket_with_log` (`src/chitty/run.py`):

- Remove the rule. A repair that commits `review` leaves the ticket in `review`, whatever files the branch changes.
- Still block a repair that writes `review` to the ticket file without committing it (the status at branch HEAD is not `review`), which the old rule also caught when the branch had no code. Otherwise the runner would report `error → review` while the branch still says `error`, and the next `chitty run --errors` would stop on the uncommitted file. This now applies whether or not the branch has code. The note says `repair agent set <ID> to review without committing it`, followed by the worktree, branch HEAD and run log as today.

Keep `has_work_beyond_tickets`: other code uses it. Update the sentence about error repairs under "Success means" in `docs/plan/next-action-and-runner.md`.

Out of scope: a repair that ends in `blocked` or an invalid status, the text of the `error → blocked` console line, and uncommitted code left beside a committed `review` (the next review run already blocks that).

No property test: the cases are a small fixed set and the behaviour is in Git and an agent process.

## Acceptance Criteria

- [ ] In `tests/test_repair_requires_work.py`, a repair agent that only runs `chitty edit <ID> -s review` leaves the ticket in `review`, and `chitty run --errors` prints `<ID>: error → review`. This replaces the `edit` case's current expectation of `blocked`, and fails without the change.
- [ ] In the same file, a repair agent that writes `status: review` without committing it ends in `blocked` with the new note, both when the branch has no code and when the agent has committed a code file. Both cases fail without the change. Regression tests: the existing `code` and `blocked` cases still pass.

## History

- 2026-12-21T20:41:47Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:47Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:43Z quick-zinc-ibis: changed priority
- 2026-12-21T20:47:43Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-V7R5Z2
- 2026-12-21T22:38:06Z plan-loop to-plan → planning
- 2026-12-21T22:40:54Z plan-loop: replaced notes; changed title, labels, description, acceptance criteria
- 2026-12-21T22:41:00Z plan-loop planning → cold-read
- 2026-12-21T22:41:18Z plan-loop: cold read
- 2026-12-21T22:41:20Z plan-loop cold-read → planning
- 2026-12-21T22:41:32Z plan-loop: changed description
- 2026-12-21T22:41:32Z plan-loop planning → to-approve
- 2026-12-21T23:25:32Z human to-approve → todo
