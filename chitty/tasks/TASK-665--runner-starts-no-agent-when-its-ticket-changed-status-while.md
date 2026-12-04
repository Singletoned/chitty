---
title: Runner starts no agent when its ticket changed status while it prepared the worktree
status: done
labels:
  - bug
created: 2026-11-24
---

## Description

TASK-598, 2026-11-23: a hand session finished TASK-598 while `chitty run` was preparing it (setup and check), and moved it `doing` -> `review`. The runner then read the ticket's status (`old_status`, in `_run_ticket_with_log` in `src/chitty/run.py`, just after `_run_check`) as `review`, started a worker, and treated each session that left it in `review` as unchanged. After `MAX_CONTINUATIONS` it set the finished ticket to `error`.

Fix: where `old_status` is read, compare it with the status the runner expects: `doing` when it moved a `todo` ticket to `doing` itself (`action.mode == "work" and selected_status == "todo" and not stopped`), otherwise `selected_status`. A stopped rebase never changes the status, so it still matches and still starts its agent. If they differ, someone else changed the ticket: start no work or review agent, print `<ID> changed to `<status>` while the runner prepared it; not starting an agent` to stderr, and return `RunResult(action, expected, current)` (the CLI prints it as a transition; the loop uses only the exit code). Record nothing on the ticket.

Test, in `tests/test_run_continue.py` (reuse its fake agent and setup): a `setup` command that commits a move of the ticket from `doing` to `review` in the worktree, as a hand session would. `chitty run --ticket <ID>` on a `todo` ticket then leaves it in `review` with no runner note, the invocation log is empty, and stderr contains the message.

No property: one fixed race, reproduced by the setup command.

Out of scope: stopping the runner from picking a `doing` ticket a person is working on by hand (hand sessions take no run lock); agents started earlier in preparation (the review rebase agent); a status change during an agent session, which `_agent_sessions` already returns on.

## Acceptance Criteria

- [ ] `tests/test_run_continue.py` has a test where `setup` commits a move of the ticket to `review`: the fake agent is never run, the ticket stays `review` with no runner note, and stderr has the message above. It passes, and fails before the change (record both runs in a note)
- [ ] Regression tests: `tests/test_run_continue.py`, `tests/test_run_work_rebases.py` (stopped rebases still start their agent) and the other `tests/test_run_*.py` pass; `make check` passes

## Plan

Add a setup-driven regression reproducing the status change and confirm it fails; guard agent startup against unexpected status after preparation, then run runner regressions and make check.

## Notes

Regression before fix: pytest test_status_changed_during_setup_does_not_start_agent failed because status was error instead of review.

Regression after fix: pytest test_status_changed_during_setup_does_not_start_agent passed.

Reviewed: The preparation guard matches the specified expected status and preserves stopped-rebase behavior.
1: pass - The setup-driven test passes in the runner suite; applying its test diff to the merge-base and running PYTHONPATH=<base>/src python -m pytest -q tests/test_run_continue.py -k test_status_changed_during_setup_does_not_start_agent fails with status error != review.
2: pass - TEST_TIER=check .venv/bin/python -m pytest -q -n auto tests/test_run\_\*.py: 148 passed; make check: 1347 passed, 705 subtests passed. A first serial runner-suite invocation timed out; the parallel rerun completed.

## Summary

Guard agent startup when ticket status changes during preparation; preserve the changed status and report the transition. The setup race regression failed before the fix and passes after it. All runner tests and make check pass.

## History

- 2026-11-24T22:21:28Z zesty-coral-newt → backlog
- 2026-11-24T22:21:29Z zesty-coral-newt: changed notes
- 2026-11-24T22:40:42Z zesty-coral-newt: changed labels
- 2026-11-27T10:31:21Z mellow-umber-urchin backlog → planning
- 2026-11-27T10:32:37Z mellow-umber-urchin: replaced notes; changed title, description, acceptance criteria
- 2026-11-27T10:32:57Z mellow-umber-urchin planning → cold-read
- 2026-11-27T10:34:51Z mellow-umber-urchin: changed description, acceptance criteria
- 2026-11-27T10:34:51Z mellow-umber-urchin cold-read → planning
- 2026-11-27T10:35:26Z mellow-umber-urchin planning → todo
- 2026-11-27T10:40:59Z intrepid-hazel-badger todo → doing
- 2026-11-27T10:46:34Z intrepid-hazel-badger: wrote the plan
- 2026-11-27T10:47:07Z intrepid-hazel-badger: changed notes
- 2026-11-27T10:47:28Z intrepid-hazel-badger: changed notes
- 2026-11-27T11:03:03Z intrepid-hazel-badger: changed summary
- 2026-11-27T11:08:06Z intrepid-hazel-badger doing → review
- 2026-11-27T11:28:51Z nimble-ebony-vole: changed notes
- 2026-11-27T11:28:51Z nimble-ebony-vole review → done
