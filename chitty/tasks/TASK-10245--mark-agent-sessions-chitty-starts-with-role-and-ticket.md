---
title: Mark agent sessions Chitty starts, with role and ticket
status: done
created: 2026-12-02
---

## Description

Tools that mine local agent session history (tiro TASK-4) need to tell sessions Chitty started from ones a person started; today they guess from working directories. Every agent stores its prompt as the first user message, so a marker at the start of the prompt works for any agent tool.

Decided (the person, 2026-12-04): one fixed, documented marker line at the start of every prompt Chitty passes to an agent, carrying the role, ticket ID, project name and Chitty version.

### Format

The first line of the prompt, then a blank line, then the prompt as now:

```
chitty-session: role=work ticket=TASK-12 project=chitty version=1.2.3
```

- Fields in this order, single spaces, `key=value`. Values never hold a space or `=`: roles are fixed words, ticket IDs and project names are already validated before this point, and versions are PEP 440. `session_marker` trusts its callers.
- `role` is the rendered `{mode}`: `work`, `review`, `repair`, `rebase`, `cold-read` or `triage`. In `_agent_command` that is `command_mode` (so `repair` for an `error` ticket), not `action.mode`. Continuation and stop-reason prompts carry the role of the session they resume.
- `ticket` is left out when there is none (`triage`).
- `project` is `config.project`, left out when unset.
- `version` is `chitty.__version__`.

### Change

- Add a pure function `session_marker(role: str, ticket_id: str | None, project: str | None) -> str` in `src/chitty/run.py`, returning the line above with no trailing newline.
- `render_command` in `src/chitty/run.py` expands `{prompt}` for all three callers: `_triage`, `cold_read` and `_agent_command`. Give it a required `project: str | None` argument (no default) and make it replace `{prompt}` with `session_marker(mode, ticket_id or None, project) + "\n\n" + prompt`. Each caller passes `repo.config.project`.
- Update tests that compare exact prompts: `tests/test_run_repair_mode.py::test_prompt_command_uses_repair_guide`, the `conflict` helper in `tests/test_run_work_rebases.py`, and `tests/test_next.py::test_run_runs_setup_before_claim_and_leaves_review_unchanged` (work, review and `-c` continuation prompts).
- Document the format in `README.md` beside the `{prompt}` paragraph (about line 177) and in "Agent command" in `docs/plan/next-action-and-runner.md`.

Out of scope: commands with only `{mode}` and `{id}` get no marker, since Chitty passes them no prompt. Prompts a person copies from `chitty guide` are not marked.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_session_marker.py::test_marker_holds_given_fields`: for any of the six roles, any valid ticket ID (matching `ID_RE` in `src/chitty/ids.py`) or `None`, and any valid project name (matching `PROJECT_NAME_RE` in `src/chitty/config.py`) or `None`, `session_marker` returns one line starting `chitty-session: ` with `role`, `ticket`, `project`, `version` in that order, absent ones left out, which parses back (split on spaces, then on the first `=`) to the given values and `chitty.__version__`.
- [x] `tests/test_property_render_command.py::test_replaces_placeholders_in_order` is updated to draw `ticket_id` from valid IDs or `""` and `project` from valid names or `None`, and to expect `{prompt}` to expand to `session_marker(mode, ticket_id or None, project) + "\n\n" + prompt`; it fails against the current `render_command`.
- [x] `tests/test_cold_read_command.py::test_runs_reader_with_prompt_and_checkout_executable_without_writes` removes `project` from its fixture and expects the prompt argument to be `f"chitty-session: role=cold-read ticket=TASK-1 version={chitty.__version__}\n\n"` followed by the guide and doubts as now. `tests/test_run_triage.py::test_source_output_starts_one_triage_session_before_selection` keeps its fixture's `project = "repo"` and expects the prompt to start with `f"chitty-session: role=triage project=repo version={chitty.__version__}\n\n"` followed by the triage guide. Both fail against the current code.

## Plan

Cherry-pick the earlier implementation, verify its tests demonstrate the previous behavior fails, then run formatting and checks and review the resulting changes.

## Notes

An earlier implementation, commit `09a56c10d` (`Mark agent prompts with session metadata`), matches the criteria as now written. Its branch was removed: start from `main`, `git cherry-pick 09a56c10d`, and check it rather than starting again.

### 2026-12-06T14:49:39Z eager-quartz-eel

The cold-read and triage integration tests both failed against the original renderer because the marker was absent; they pass with the implementation. The cherry-pick conflicted with newer cold-read tests and another newer work-conflict assertion needed updating.

### 2026-12-06T14:56:09Z upbeat-russet-raven

Reviewed: Complete diff inspected; focused tests and make check pass.
1: pass - pytest tests/test_session_marker.py::test_marker_holds_given_fields passes; fault injection changing version to wrong fails with AssertionError.
2: pass - pytest tests/test_property_render_command.py::test_replaces_placeholders_in_order passes; restoring unmarked prompt replacement fails with AssertionError.
3: pass - pytest tests/test_cold_read_command.py::test_runs_reader_with_prompt_and_checkout_executable tests/test_run_triage.py::test_source_output_starts_one_triage_session_before_selection passes; restoring unmarked prompt replacement fails both with AssertionError.

## Summary

Cherry-picked and adapted session markers for agent prompts, documented the format, and verified make check and make test (1760 passed).

## History

- 2026-12-02T15:48:32Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:32Z kind-ebony-gannet: changed notes
- 2026-12-04T11:56:05Z kind-ebony-gannet: changed title, description
- 2026-12-04T11:56:05Z kind-ebony-gannet backlog → to-plan
- 2026-12-04T12:13:56Z plan-loop: changed owner
- 2026-12-04T12:13:56Z plan-loop to-plan → planning
- 2026-12-04T12:15:46Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-04T12:15:46Z plan-loop planning → cold-read
- 2026-12-04T12:15:55Z plan-loop: changed description
- 2026-12-04T12:18:07Z plan-loop: changed description, acceptance criteria
- 2026-12-04T12:18:07Z plan-loop cold-read → planning
- 2026-12-04T12:18:13Z plan-loop planning → to-approve
- 2026-12-04T16:49:44Z human: changed owner
- 2026-12-04T16:49:44Z human to-approve → todo
- 2026-12-04T16:50:03Z calm-indigo-newt todo → doing
- 2026-12-04T16:52:03Z calm-indigo-newt: wrote the plan
- 2026-12-04T16:53:09Z calm-indigo-newt: changed notes
- 2026-12-04T17:00:12Z calm-indigo-newt: changed owner, notes
- 2026-12-04T17:00:12Z calm-indigo-newt doing → to-plan
- 2026-12-06T01:03:22Z plan-loop: changed owner
- 2026-12-06T01:03:22Z plan-loop to-plan → planning
- 2026-12-06T01:06:05Z plan-loop: replaced notes; changed acceptance criteria
- 2026-12-06T01:06:12Z plan-loop: changed notes
- 2026-12-06T01:06:12Z plan-loop planning → cold-read
- 2026-12-06T01:08:39Z plan-loop: changed acceptance criteria
- 2026-12-06T01:11:06Z plan-loop: changed description
- 2026-12-06T01:11:06Z plan-loop cold-read → planning
- 2026-12-06T01:11:13Z plan-loop planning → to-approve
- 2026-12-06T10:59:55Z witty-silver-jay: replaced notes
- 2026-12-06T13:15:09Z human: changed owner
- 2026-12-06T13:15:09Z human to-approve → todo
- 2026-12-06T14:42:52Z eager-quartz-eel todo → doing
- 2026-12-06T14:45:10Z eager-quartz-eel: wrote the plan
- 2026-12-06T14:49:39Z eager-quartz-eel: changed notes, summary
- 2026-12-06T14:51:38Z eager-quartz-eel: changed owner
- 2026-12-06T14:51:38Z eager-quartz-eel doing → review
- 2026-12-06T14:56:09Z upbeat-russet-raven: changed notes; ticked acceptance criteria
- 2026-12-06T14:56:09Z upbeat-russet-raven review → done
