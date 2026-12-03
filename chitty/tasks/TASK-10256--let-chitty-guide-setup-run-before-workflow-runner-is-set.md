---
title: Let `chitty guide setup` run before `workflow = "runner"` is set
status: done
labels:
  - bug
created: 2026-12-02
---

## Description

Under `workflow = "tickets"`, `chitty guide setup` refuses with `chitty guide setup needs workflow = "runner" in the Chitty config`. The setup guide is what tells a person how to turn the runner on, so the refusal blocks the very step it asks for. Decided by the person (2026-12-02): `chitty guide setup` only prints information, so it must work under any workflow.

Change:

- `src/chitty/store.py`: add `"setup"` to `TICKETS_ROLE_NAMES` (line 96). `guide("setup", ...)` then returns the same text under `tickets` as under `runner`. The existing check in `guide` that refuses a ticket ID for `setup` stays as it is. Other runner roles (`work`, `review`, `rebase`, `repair`, `triage`) still refuse under `tickets`.
- `src/chitty/cli.py`: add the line `chitty guide setup              Configure chitty run in a repository` to `TICKETS_GUIDE_HELP`, as in the runner help, so `chitty guide --help` under `tickets` names it.
- `src/chitty/roles/setup.md` step 2: add `workflow = "runner"` as the first line of the TOML example and to the list of required settings, and add one sentence at the end of step 2: after changing `workflow`, run `chitty init` from the main checkout to refresh the `AGENTS.md` managed block (`chitty check` reports it as stale until then). Leave step 1 as it is. This adds one missing required setting, so nothing is cut.
- `README.md` lines 87–88: rewrite the sentence so it says that under `workflow = "tickets"` only plain `chitty guide` and the `plan`, `cold-read` and `setup` guides work, and the other role guides refuse.

Out of scope: adding a `workflow` line to the config `chitty init` writes. `TASK-331` (Choose and migrate the workflow in `chitty init`) covers that.

No property test: the input is a small fixed set of roles and workflows, already looped over in the tests below.

## Acceptance Criteria

- [x] In `tests/test_guide_workflow.py::TestRoleGuidesUnderTickets`, `test_direct_guide_refuses_non_runner_workflows`, `test_each_role_guide_is_refused` and `test_planning_guides` treat `setup` like `plan` and `cold-read`: under `tickets`, `chitty guide setup` exits 0 and prints exactly `guide("setup", directory=self.root, workflow="runner")`, and `chitty guide setup TASK-1` still fails with `does not take a ticket ID`. The setup case fails without the change.
- [x] `tests/test_guide_workflow.py::TestRoleGuidesUnderTickets::test_general_guide_and_help` removes `setup` from the set of role names that must not appear (making it `set(ROLE_NAMES) - {"plan", "cold-read", "setup"}`) and asserts `chitty guide setup` appears in `chitty guide --help` under `tickets`.
- [x] Regression tests: `tests/test_guide_setup.py` and the rest of `tests/test_guide_workflow.py` pass.

## Plan

Extend the tickets workflow guide tests first and confirm the setup cases fail; then allow setup, expose it in help, update the setup guide and workflow documentation, and run formatting and checks.

## Notes

### 2026-12-03T01:00:11Z vivid-hazel-gannet

Before the fix, .venv/bin/pytest -q tests/test_guide_workflow.py failed on setup access, setup ticket-ID validation, and the missing help entry, as expected.

### 2026-12-03T01:06:22Z intrepid-fawn-otter

Reviewed: Setup guide access and documentation match the requested change.
1: pass - pytest tests/test_guide_workflow.py passes; applying the changed tests at the merge base fails on setup access and ticket-ID validation with the runner-required error.
2: pass - test_general_guide_and_help passes; at the merge base it fails because chitty guide setup is absent from help.
3: pass - .venv/bin/pytest -q tests/test_guide_setup.py tests/test_guide_workflow.py: 9 passed, 77 subtests passed.

## Summary

Setup guidance now works under the tickets workflow, appears in help, and explains enabling runner and refreshing the managed block. Added workflow coverage; setup and workflow tests and make check pass.

## History

- 2026-12-02T15:48:37Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:37Z kind-ebony-gannet: changed notes
- 2026-12-02T15:51:12Z kind-ebony-gannet: changed labels
- 2026-12-02T18:10:22Z kind-ebony-gannet: changed notes
- 2026-12-02T18:10:22Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T22:44:46Z plan-loop: changed owner
- 2026-12-02T22:44:46Z plan-loop to-plan → planning
- 2026-12-02T22:45:47Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-02T22:45:47Z plan-loop planning → cold-read
- 2026-12-02T22:46:28Z plan-loop: changed description, acceptance criteria
- 2026-12-02T22:46:28Z plan-loop cold-read → planning
- 2026-12-02T22:46:36Z plan-loop planning → to-approve
- 2026-12-02T22:47:14Z human: changed owner
- 2026-12-02T22:47:14Z human to-approve → todo
- 2026-12-03T00:57:43Z vivid-hazel-gannet todo → doing
- 2026-12-03T00:59:49Z vivid-hazel-gannet: wrote the plan
- 2026-12-03T01:00:11Z vivid-hazel-gannet: changed notes
- 2026-12-03T01:00:52Z vivid-hazel-gannet: changed summary
- 2026-12-03T01:02:50Z vivid-hazel-gannet doing → review
- 2026-12-03T01:06:22Z intrepid-fawn-otter: changed notes; ticked acceptance criteria
- 2026-12-03T01:06:22Z intrepid-fawn-otter review → done
