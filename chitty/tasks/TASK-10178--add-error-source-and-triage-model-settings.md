---
title: Add `error_source` and `triage_model` settings
status: done
labels:
  - epic:TASK-10153
created: 2026-12-01
moved_from: TASK-N3PGAR
---

## Description

`chitty run` will triage new errors before it chooses a ticket (TASK-256). This ticket adds the two settings it reads, their checks, and their docs. Nothing uses them yet.

- New optional settings in `RepoConfig` (`src/chitty/config.py`), placed (in the class, `CONFIG_LAYOUT` and `tests/config_strategies.py`) with `error_source` after `error_reporter` and `triage_model` after `rebase_model`:
  - `error_source`: a command, split with `shlex` like `error_reporter` and run without a shell. It prints new errors on stdout, and empty or whitespace-only output means there are none. Reject a blank value, using the existing `_command` validator.
  - `triage_model`: the model for triage sessions. Reject a blank value, using the existing `_model` validator.
- `_preflight` (`src/chitty/run.py`): when `error_source` is set and the selected agent command exists but lacks `{prompt}`, append a problem naming `error_source` and `{prompt}` to its `problems` list. Triage passes its errors in the prompt. Do not call `_agent_setting` there: it raises on its own when no command is set, and the existing problem already covers that.
- Docs: the settings block and its text in `docs/plan/config.md`, and in `README.md` a paragraph after the `error_reporter` one.

Out of scope: running the source or a triage session (TASK-256), and machine-wide defaults for `triage_model` (leave the machine-wide key lists in `README.md` and `docs/plan/config.md` as they are).

No property test: both checks reuse validators that are already tested, so example tests are enough. Put the tests in a new `tests/test_run_triage.py::TestRunTriage(CliTestCase)`. TASK-256 adds to that class.

## Acceptance Criteria

- [x] `tests/test_run_triage.py::TestRunTriage::test_blank_triage_settings_are_rejected`: a blank `error_source` or `triage_model` (`"  "`) in `chitty.toml` makes `Repo.open` raise `ChittyError` naming the setting.
- [x] `tests/test_run_triage.py::TestRunTriage::test_preflight_refuses_source_without_prompt_command`: in a Git repository on `main` with `autocommit = true`, `setup = "true"`, `check` set (as `tests/test_next.py` does around line 1157), `error_source` set and `agent_command = "pi --chitty-{mode} {id}"`, `chitty run` exits non-zero with a message naming `error_source` and `{prompt}`, and `.worktrees` is not created.

## Plan

Add the two repository settings using existing validators and configuration layout, reject incompatible agent commands during preflight, and document their intended future use. Add focused example tests, verify they fail before implementation, then run formatting and checks.

## Notes

### 2026-12-02T01:58:21Z zesty-amber-crane

Before implementation, the focused tests failed: both blank values were accepted and run proceeded past preflight with the source ignored. After implementation all focused tests pass.

### 2026-12-02T02:08:21Z zesty-indigo-quail

Reviewed:
1: pass - `make check` passed; applying the test to the merge base and running `PYTHONPATH="$d/src:$d" .venv/bin/python -m pytest tests/test_run_triage.py -q` failed for both settings with `ChittyError not raised`.
2: pass - `make check` passed; the same merge-base test run failed with exit code 3 and `no next ticket` instead of the required preflight error. The selected-agent test also failed without the change.

## Summary

Added repository error source and triage model settings, validation, preflight prompt check, and documentation. Focused tests failed before the change and pass afterward; make check passed.

## History

- 2026-12-01T20:20:16Z plan-loop → planning
- 2026-12-01T20:20:47Z plan-loop planning → cold-read
- 2026-12-01T20:21:38Z plan-loop: changed description, acceptance criteria
- 2026-12-01T20:22:11Z plan-loop cold-read → planning
- 2026-12-01T20:22:13Z plan-loop planning → to-approve
- 2026-12-01T20:22:17Z plan-loop: renumbered from TASK-N3PGAR
- 2026-12-01T21:51:46Z human: changed owner
- 2026-12-01T21:51:46Z human to-approve → todo
- 2026-12-02T01:55:02Z zesty-amber-crane todo → doing
- 2026-12-02T01:57:19Z zesty-amber-crane: wrote the plan
- 2026-12-02T01:58:21Z zesty-amber-crane: changed notes
- 2026-12-02T02:00:32Z zesty-amber-crane: changed summary; ticked acceptance criteria
- 2026-12-02T02:02:40Z zesty-amber-crane doing → review
- 2026-12-02T02:08:21Z zesty-indigo-quail: changed notes
- 2026-12-02T02:08:21Z zesty-indigo-quail review → done
