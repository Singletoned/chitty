---
title: Run output names ticket titles
status: done
created: 2026-12-02
---

## Description

`chitty run` names tickets only by ID, so a person watching cannot tell what a ticket is about. Add the ticket title, in brackets after the ID, to the two lines that start or report a ticket's run, in `src/chitty/run.py`:

- `_run_check` prints the first line of every work or review attempt: `TASK-12: running check in <path>...`. It becomes `TASK-12 (Fix the parser): running check in <path>...`. Read the title from the ticket in `branch_repo`.
- `_land_pending` prints `landed TASK-12` when it lands a ticket left `done` by an earlier run. It becomes `landed TASK-12 (Fix the parser)`. Read the title from `stored`.

Print the title as stored; do not shorten it.

Out of scope: the final `TASK-12: review → done` summary line that `chitty run` in `src/chitty/cli.py` prints to stdout (about 60 tests match it exactly, and the check line above already names the ticket in the same run), `Check passed; ... agent is working on TASK-12...`, and error and warning lines.

No property test: the change is fixed output text for two lines.

## Acceptance Criteria

- [ ] New test `tests/test_next.py::test_run_names_title_when_checking` uses the `next_repo` fixture to run `chitty run` on a `todo` ticket and asserts stderr contains `TASK-1 (<title>): running check in`.
- [ ] Change the exact stdout match in `tests/test_landing.py::test_run_lands_pending_before_agent_and_next_run_selects_work` to start `landed TASK-1 (<title>)`, using that ticket's title.

## Plan

Add focused output assertions for check and pending landing, verify they fail, then print the stored titles at both reporting sites and run checks and tests.

## Notes

### 2026-12-06T00:02:28Z friendly-khaki-vole

Both focused output tests failed on the original code and passed after the change. The full suite exposed an existing exact progress-line assertion, which was updated.

### 2026-12-06T00:36:04Z upbeat-violet-yellowhammer

Reviewed: Output changes and complete diff checked; make check passed.
1: pass - test_run_names_title_when_checking passes on the branch; pytest on the merge base with the test changes failed because the title was absent from stderr.
2: pass - test_run_lands_pending_before_agent_and_next_run_selects_work passes on the branch; pytest on the merge base with the test changes failed with `landed TASK-1` instead of `landed TASK-1 (Landing)`.

## Summary

Runner check and pending landing output now include full ticket titles. Focused tests, make check, and make test pass.

## History

- 2026-12-02T15:48:20Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:20Z kind-ebony-gannet: changed notes
- 2026-12-04T11:56:10Z kind-ebony-gannet: changed description
- 2026-12-04T11:56:10Z kind-ebony-gannet backlog → to-plan
- 2026-12-04T12:11:28Z plan-loop: changed owner
- 2026-12-04T12:11:28Z plan-loop to-plan → planning
- 2026-12-04T12:12:36Z plan-loop: replaced notes; changed title, description
- 2026-12-04T12:12:36Z plan-loop planning → cold-read
- 2026-12-04T12:12:57Z plan-loop: changed acceptance criteria
- 2026-12-04T12:13:33Z plan-loop: changed acceptance criteria
- 2026-12-04T12:13:33Z plan-loop cold-read → planning
- 2026-12-04T12:13:36Z plan-loop planning → to-approve
- 2026-12-05T23:40:52Z human: changed owner
- 2026-12-05T23:40:52Z human to-approve → todo
- 2026-12-05T23:55:20Z friendly-khaki-vole todo → doing
- 2026-12-05T23:57:35Z friendly-khaki-vole: wrote the plan
- 2026-12-06T00:02:28Z friendly-khaki-vole: changed notes, summary
- 2026-12-06T00:07:59Z friendly-khaki-vole: changed owner
- 2026-12-06T00:07:59Z friendly-khaki-vole doing → review
- 2026-12-06T00:36:04Z upbeat-violet-yellowhammer: changed notes
- 2026-12-06T00:36:04Z upbeat-violet-yellowhammer review → done
