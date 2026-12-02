---
title: Let `chitty guide setup` run before `workflow = "runner"` is set
status: todo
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

- [ ] In `tests/test_guide_workflow.py::TestRoleGuidesUnderTickets`, `test_direct_guide_refuses_non_runner_workflows`, `test_each_role_guide_is_refused` and `test_planning_guides` treat `setup` like `plan` and `cold-read`: under `tickets`, `chitty guide setup` exits 0 and prints exactly `guide("setup", directory=self.root, workflow="runner")`, and `chitty guide setup TASK-1` still fails with `does not take a ticket ID`. The setup case fails without the change.
- [ ] `tests/test_guide_workflow.py::TestRoleGuidesUnderTickets::test_general_guide_and_help` removes `setup` from the set of role names that must not appear (making it `set(ROLE_NAMES) - {"plan", "cold-read", "setup"}`) and asserts `chitty guide setup` appears in `chitty guide --help` under `tickets`.
- [ ] Regression tests: `tests/test_guide_setup.py` and the rest of `tests/test_guide_workflow.py` pass.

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
