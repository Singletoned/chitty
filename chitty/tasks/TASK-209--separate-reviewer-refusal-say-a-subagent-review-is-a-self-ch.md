---
title: 'Separate-reviewer refusal: say a subagent review is a self-check'
status: done
labels:
  - epic:TASK-283
created: 2026-11-06
---

## Description

A reviewing subagent shares its parent session's actor, so the separate-reviewer check in `check_edit` (`src/chitty/store.py`, the `task.review_work(reviewer)` branch) refuses its `review → done`, `review → doing` or `review → to-plan` move. Agents then reach for `--override-review-independence` or invent a `CHITTY_ACTOR` (seen in echonomicon `TASK-29` and spend-model `TASK-67`).

The person decided on 2026-11-01 that a subagent counts as its parent: its review is a self-check, and only a different session may pass or fail the ticket. This ticket keeps that rule and makes the refusal say it, so the agent that hits it learns what to do at that moment.

Keep the message up to and including `<actor> cannot review this task: <work>; ` unchanged (tests match that prefix and the `;`). Replace only the trailing `leave the review to another agent` with text that says, in substance: a subagent counts as its parent session, so treat this review as a self-check and leave the ticket in `review` for a different session. The text must contain the phrases `subagent`, `self-check` and `different session`; the rest of the wording is free. Chitty cannot tell a subagent from its parent, so every refusal gets this fixed text; add no detection.

Out of scope: a project setting that turns the refusal into a warning; giving subagents their own actor; changing `--override-review-independence`; changing `src/chitty/roles/review.md` or other guides (the refusal reaches the agent exactly when it needs this, at no cost to every session's context).

Property test: none; the change is fixed message text.

## Acceptance Criteria

- [x] Add assertions to `tests/test_store.py::TestStore::test_review_must_be_independent_and_can_be_explicitly_overridden` that the refusal contains `subagent`, `self-check` and `different session` and no longer contains `leave the review to another agent`; they fail before the change.
- [x] Regression tests: `tests/test_store.py::TestStore::test_combined_edit_history_still_marks_review_involvement`, `tests/test_cli.py::TestReviewStatus::test_self_review_requires_an_explicit_override_flag` and `tests/test_return_to_planning.py` still pass.

## Plan

Add focused assertions to the existing independence test and verify they fail, then update only the refusal suffix. Run the specified regression tests, format and run make check before committing.

## Notes

### 2026-12-01T23:37:07Z brisk-pearl-gannet

The added independence-message assertions failed before the fix: the refusal lacked subagent and still used the old suffix.

### 2026-12-01T23:44:58Z upbeat-jade-otter

Reviewed: The refusal preserves its prefix and explains the separate-session rule.
1: pass - The focused pytest passes; applying the test diff to the merge base and running it with PYTHONPATH pointing to the base fails: 'subagent' not found in the old refusal.
2: pass - pytest on the three specified regression targets and the focused test: 11 passed, 4 subtests passed.

## Summary

Updated the independent-review refusal to explain that subagent reviews are self-checks and require a different session. Confirmed the new assertion fails before the fix; focused regressions and make check pass.

## History

- 2026-11-06T13:43:46Z youthful-toad → backlog
- 2026-11-06T13:43:47Z youthful-toad: changed notes
- 2026-11-11T10:18:38Z vivid-yellowhammer: changed title, description, notes
- 2026-11-30T20:31:18Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T22:10:56Z sunny-bronze-yellowhammer: changed notes
- 2026-12-01T16:40:21Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T20:11:32Z plan-loop: changed owner
- 2026-12-01T20:11:32Z plan-loop to-plan → planning
- 2026-12-01T20:12:21Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-01T20:12:21Z plan-loop planning → cold-read
- 2026-12-01T20:13:14Z plan-loop: changed description, acceptance criteria
- 2026-12-01T20:13:27Z plan-loop cold-read → planning
- 2026-12-01T20:13:39Z plan-loop planning → to-approve
- 2026-12-01T21:58:57Z human: changed owner
- 2026-12-01T21:58:57Z human to-approve → todo
- 2026-12-01T23:34:35Z brisk-pearl-gannet todo → doing
- 2026-12-01T23:36:52Z brisk-pearl-gannet: wrote the plan
- 2026-12-01T23:37:07Z brisk-pearl-gannet: changed notes
- 2026-12-01T23:39:22Z brisk-pearl-gannet: changed summary; ticked acceptance criteria
- 2026-12-01T23:41:24Z brisk-pearl-gannet doing → review
- 2026-12-01T23:44:58Z upbeat-jade-otter: changed notes
- 2026-12-01T23:44:58Z upbeat-jade-otter review → done
