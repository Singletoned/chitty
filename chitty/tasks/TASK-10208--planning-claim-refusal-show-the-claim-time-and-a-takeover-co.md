---
title: 'Planning claim refusal: show the claim time and a takeover command'
status: done
labels:
  - bug
created: 2026-12-02
---

## Description

When another agent has a ticket in `planning`, edits are refused with `<ID> is being planned by <actor>; leave it alone, or release it with ...`. The message does not say how old the claim is. In shelfpath, claims left by ended sessions (one from 2026-11-23) looked the same as live ones. It also gives only the release command, so the reader must work out that a second edit claims the ticket.

Change the message built by `claim_refusal` in `src/chitty/model.py` to this single line, including the backticks:

```text
<ID> is being planned by <actor>, who claimed it at <time>; leave it alone, or take it over with `chitty edit <ID> -s to-plan --note <reason> && chitty edit <ID> -s planning`
```

`<reason>` stays as literal text, and the other placeholders are filled in. `<time>` is the timestamp of the last move into `planning` in file order, the move that names `<actor>`. Format it `%Y-%m-%dT%H:%M:%SZ`, as `check_edit` in `src/chitty/store.py` does. `attributed_transitions()` already returns it as the first value of each tuple; it skips date-only History lines, and that stays.

`claim_refusal` is called by `_edit_stored`, `move` and `_set_archived` in `src/chitty/store.py`. They only pass the message on, so they do not change. History already records the release, its note and both claims.

Out of scope: changing which edits are refused, claim expiry, a new takeover option or command, and the `check_edit` refusal for planned tickets.

Regression tests: `tests/test_check_edit.py::test_planning_claim`, `tests/test_cli.py::test_planning_claim_refuses_other_actor_writes_until_released`.

## Acceptance Criteria

- [x] New Hypothesis property `tests/test_check_edit.py::test_planning_claim_names_time_and_takeover` passes and fails without the change. It varies the History of a ticket whose status is `planning` (one or more moves into `planning`, with other moves before or between them; chosen actors; whole-second UTC times in any order) and the editing actor, and calls `claim_refusal` with `TASK-1` and `releasing=False`. Property: when the last timed `planning` move in file order was made by another actor and the editing actor is not `human`, it returns exactly the message in the description, with that move's actor and time; otherwise it returns `None`.

## Plan

Add a property exercising file-ordered timed planning claims and verify it fails against the existing message; update the refusal to include the claim time and takeover command, then run regression tests and checks.

## Notes

### 2026-12-04T19:58:13Z zesty-hazel-badger

The new property failed against the unfixed implementation: the refusal omitted the timestamp and takeover command.

### 2026-12-04T20:05:53Z friendly-yellow-raven

Reviewed: Planning claim refusals show the claim time and takeover command.
1: pass - The new property and both named regression tests pass (3 passed); applying the test to the merge-base and running `PYTHONPATH="$tmp/src" "$venv/bin/python" -m pytest -q tests/test_check_edit.py::test_planning_claim_names_time_and_takeover` fails with the old refusal missing the time and takeover command.

## Summary

Planning claim refusals now show the last timed claim and the complete takeover command. The new property failed before the fix and passes alongside the existing regressions, make check and make test.

## History

- 2026-12-02T15:48:13Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:14Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:16Z kind-ebony-gannet: changed labels
- 2026-12-02T15:51:26Z kind-ebony-gannet: changed notes
- 2026-12-03T19:42:40Z kind-ebony-gannet backlog → to-plan
- 2026-12-03T19:50:56Z plan-loop: changed owner
- 2026-12-03T19:50:56Z plan-loop to-plan → planning
- 2026-12-03T19:51:57Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-03T19:51:57Z plan-loop planning → cold-read
- 2026-12-03T19:53:11Z plan-loop: changed description, acceptance criteria
- 2026-12-03T19:53:11Z plan-loop cold-read → planning
- 2026-12-03T19:53:14Z plan-loop planning → cold-read
- 2026-12-03T19:54:12Z plan-loop: changed acceptance criteria
- 2026-12-03T19:54:12Z plan-loop cold-read → planning
- 2026-12-03T19:54:15Z plan-loop planning → to-approve
- 2026-12-04T19:54:41Z human: changed owner
- 2026-12-04T19:54:41Z human to-approve → todo
- 2026-12-04T19:55:42Z zesty-hazel-badger todo → doing
- 2026-12-04T19:57:43Z zesty-hazel-badger: wrote the plan
- 2026-12-04T19:58:13Z zesty-hazel-badger: changed notes
- 2026-12-04T20:00:23Z zesty-hazel-badger: changed summary
- 2026-12-04T20:02:08Z zesty-hazel-badger doing → review
- 2026-12-04T20:05:53Z friendly-yellow-raven: changed notes; ticked acceptance criteria
- 2026-12-04T20:05:53Z friendly-yellow-raven review → done
