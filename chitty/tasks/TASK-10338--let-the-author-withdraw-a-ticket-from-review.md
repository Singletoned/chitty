---
title: Let the author withdraw a ticket from `review`
status: todo
created: 2026-12-04
---

## Description

The actor who moved a ticket to `review` cannot move it back to `doing` to fix it. Seen in shelfpath (2026-12-02): after the person changed two decisions, the worker's `chitty edit` to `doing` on shelfpath `TASK-1` was refused with "<actor> cannot review this task: wrote the plan, wrote the plan, moved the task to review". The worker was withdrawing its work, not giving a verdict. The only way round it, `--override-review-independence`, records a review override in History, which is misleading.

Change `check_edit` in `src/chitty/store.py`. When an edit moves a ticket from `review` to `doing` and the actor made the ticket's most recent move into `review`, it is a withdrawal: skip the independence check and `_validate_review_verdict` inside `check_edit` itself, without adding an `Edit` field (`skip_verdicts` stays for the runner). `--note` with the reason is still required. Add a pure helper `Task.review_submitter() -> str | None` in `src/chitty/model.py`, next to `review_work`, that returns the actor of the latest History transition into `review`. Scan History with `HISTORY_LINE_RE` as `review_work` does, not `attributed_transitions()`, and return `None` when that latest transition has no actor (a date-only line), so nobody can withdraw it. Every other review transition keeps its current checks.

Also list each kind of work once in the refusal (with `dict.fromkeys(work)`), so "wrote the plan" is not repeated.

Out of scope: escalation counting (a withdrawal still counts towards `REVIEW_FAILURE_LIMIT`), runner locks, and `review` → `done` or `to-plan`.

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/test_check_edit.py::test_submitter_can_withdraw_from_review`: over tickets in `review` with at least one criterion and varied History (several actors, several moves into `review`, some date-only lines with no actor, and fewer than `REVIEW_FAILURE_LIMIT` earlier `review` → `doing` moves), `check_edit` does not raise for `Edit(status="doing", note=<a reason with no verdict lines>)` exactly when the actor made the latest move into `review`, and otherwise raises `ChittyError`.
- [ ] New test `tests/test_check_edit.py::test_review_refusal_lists_each_work_once`: an actor whose History has two "wrote the plan" events, with the move into `review` made by someone else, is refused review → `done` (with a valid `Reviewed:` note and verdict lines), and the message contains "wrote the plan" once.

## History

- 2026-12-04T20:05:31Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:31Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:03:16Z sunny-fawn-kestrel backlog → planning
- 2026-12-04T21:06:00Z sunny-fawn-kestrel: changed title, description
- 2026-12-04T21:06:04Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:06:09Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:06:13Z sunny-fawn-kestrel: replaced notes
- 2026-12-04T21:06:13Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T21:06:27Z sunny-fawn-kestrel: changed acceptance criteria
- 2026-12-04T21:07:23Z sunny-fawn-kestrel: changed description, acceptance criteria
- 2026-12-04T21:07:23Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T21:07:26Z sunny-fawn-kestrel planning → todo
- 2026-12-04T21:07:36Z sunny-fawn-kestrel: changed description
