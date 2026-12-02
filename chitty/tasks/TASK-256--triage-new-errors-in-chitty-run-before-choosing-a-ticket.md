---
title: Triage new errors in `chitty run` before choosing a ticket
status: done
labels:
  - plan-next
  - epic:TASK-10153
depends_on:
  - TASK-10179
  - TASK-10178
created: 2026-11-11
---

## Description

Errors reported through `error_reporter` wait until a person notices them. `chitty run` will check the configured `error_source` before it chooses a ticket. If the source has new errors, the runner starts one triage agent session, which turns them into tickets. Small bugs become `todo` tickets labelled `bug`, which are chosen first (TASK-692). TASK-10178 adds the `error_source` and `triage_model` settings, and TASK-10179 adds the `triage` role guide.

In `run()` (`src/chitty/run.py`), when no `--ticket` is given and `error_source` is set, run the triage step just before `_land_pending`, so it also runs when that call lands a ticket and returns early. Set `context["phase"] = "triage"` meanwhile; `--mode` has no effect. The triage step:

1. Take a new triage lock: `TRIAGE_LOCK = "triage.lock"` and a context manager `triage_lock(root)` in `src/chitty/locks.py`, like `landing_lock` but with `LOCK_NB`, yielding whether it got the lock (catch only `BlockingIOError`). If another runner holds it, skip triage. Hold it while the source and the session run.
2. Run `error_source` in the main checkout with `command_environment()` and `command_timeout`. If it exits non-zero or times out, raise `ChittyError` with its status and stderr.
3. If stdout is not blank, run the selected agent command (`--agent` or `agent_command`, from `_agent_setting`) once in the main checkout, rendered with `render_command(words, "triage", "", prompt)`. The prompt is `guide("triage", None, directory=main_repo.root, workflow=main_repo.config.workflow)`, a blank line, then the source's stdout with surrounding whitespace stripped. Move the PATH lookup and path checks at the end of `_agent_command` into a helper `_resolve_argv(repo, setting, rendered)` that both call. Triage skips the `{mode}`/`{id}` check; `_preflight` already requires `{prompt}`. Add `"triage": triage_model` to the table in `_model_arguments`. It inherits the runner's stdout and stderr and uses `agent_timeout`. A non-zero exit or a timeout raises `ChittyError` naming the setting (`agent_command` or `agent_commands.<name>`) and the status, not the rendered command.
4. Select a ticket as usual. Selection sees the tickets triage added, because they are committed on `main`.

Document it in `README.md` beside the `error_source` paragraph.

Out of scope: a `chitty fetch-errors` command, parsing any source's format, and configuring this repository (HUMAN-17).

No property test: the step runs external commands and has no pure core. Add the tests to `tests/test_run_triage.py::TestRunTriage`, using fake source and agent scripts as `tests/test_run_error_reporter.py` does. Use `agent_command = "<fake> {mode} {prompt}"`, so the fake can tell a triage session from a work session. The fake adds tickets with `Path(sys.executable).parent / "chitty"`.

## Acceptance Criteria

- [x] `tests/test_run_triage.py::TestRunTriage::test_source_output_starts_one_triage_session_before_selection`: the source prints errors. The fake agent records one `triage` call in the main checkout. Its prompt starts with the `triage` guide and ends with the source output, and it gets `--model <triage_model>`. The fake adds a `todo` ticket labelled `bug`, and `chitty run` then starts a `work` session for that ticket.
- [x] `tests/test_run_triage.py::TestRunTriage::test_failing_source_or_triage_session_stops_the_run`: in one subtest the source exits 3; in the other it prints one line and the agent exits 4 in `triage` mode. Each makes `chitty run` exit non-zero with an error naming `error_source` or `agent_command` and that status. `error_reporter` gets `phase` `triage`, and no ticket is claimed.
- [x] Regression tests: `tests/test_run_triage.py::TestRunTriage::test_blank_source_output_starts_no_triage_session` and `test_triage_skipped_when_lock_held_or_ticket_named`. In the first, whitespace-only output starts no `triage` session. In the second, one subtest holds `triage_lock` and another passes `--ticket`: the source does not run. In every case the `work` session still runs.

## Plan

Add a nonblocking shared triage lock and run the configured source and triage agent before landing and selection; reuse agent resolution and model selection, document the behavior, and cover success, failures and skips with real command scripts.

## Notes

### 2026-12-02T12:12:08Z upbeat-coral-vole

The success and both failure subtests fail against the original runner because it never invokes triage; all pass with the change. make check passed.

### 2026-12-02T12:20:25Z honest-yellow-jay

Reviewed: make check passed (1570 tests); inspected the complete diff.
1: pass - success test passes; at merge base with branch test and lock helper, pytest reports no next ticket for --mode work.
2: pass - failure test passes; at merge base both source and agent subtests report exit 3 instead of 1, no next ticket.
3: pass - both regression tests pass in make check.

## Summary

Added nonblocking error triage before landing and ticket selection, with shared agent resolution, model selection, documentation and integration tests.

## History

- 2026-11-11T10:02:52Z jolly-heron → backlog
- 2026-11-30T20:29:51Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:31:39Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:35:41Z sunny-bronze-yellowhammer: changed notes
- 2026-11-30T20:41:05Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T21:38:09Z sunny-bronze-yellowhammer: replaced notes
- 2026-11-30T21:38:11Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T21:47:55Z sunny-bronze-yellowhammer: replaced notes
- 2026-12-01T16:40:24Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T20:14:26Z plan-loop: changed owner
- 2026-12-01T20:14:26Z plan-loop to-plan → planning
- 2026-12-01T20:17:00Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-01T20:17:00Z plan-loop planning → cold-read
- 2026-12-01T20:17:40Z plan-loop: changed dependencies, description
- 2026-12-01T20:20:01Z plan-loop: changed description, acceptance criteria
- 2026-12-01T20:20:29Z plan-loop: changed dependencies, description, acceptance criteria
- 2026-12-01T20:20:40Z plan-loop: changed description
- 2026-12-01T20:21:51Z plan-loop: changed description, acceptance criteria
- 2026-12-01T20:21:51Z plan-loop cold-read → planning
- 2026-12-01T20:22:02Z plan-loop: changed description
- 2026-12-01T20:22:14Z plan-loop planning → to-approve
- 2026-12-01T21:55:56Z human: changed owner
- 2026-12-01T21:55:56Z human to-approve → todo
- 2026-12-02T12:04:54Z upbeat-coral-vole todo → doing
- 2026-12-02T12:07:19Z upbeat-coral-vole: wrote the plan
- 2026-12-02T12:12:08Z upbeat-coral-vole: changed notes, summary
- 2026-12-02T12:14:18Z upbeat-coral-vole doing → review
- 2026-12-02T12:20:25Z honest-yellow-jay: changed notes; ticked acceptance criteria
- 2026-12-02T12:20:25Z honest-yellow-jay review → done
