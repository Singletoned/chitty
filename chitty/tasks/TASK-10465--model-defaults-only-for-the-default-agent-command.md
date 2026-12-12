---
title: 'Model defaults: only for the default agent_command'
status: done
labels:
  - needs-minor
  - epic:owner-labels
created: 2026-12-11
moved_from: TASK-Q7C8N6
---

## Description

`work_model`, `review_model`, `rebase_model` and `triage_model` add `--model MODEL` to every agent session whose command and forwarded arguments give no `--model`. That includes named agents from `[agent_commands]`, chosen by `--agent` or by a ticket owner. The model settings name models for one agent (here `openai-codex/gpt-6.1-terra` for Pi), so a different agent such as `agy` is given a model it does not know. Each named agent had to write its own `--model` just to avoid this.

Change: add the model settings only when the session uses the top-level `agent_command`. A named agent runs exactly as configured; with no `--model`, it uses its own default model. Argument forwarding is unchanged (triage still forwards none).

Where: `_model_arguments` in `src/chitty/run.py` and its session, logging and triage call sites. They need to know whether the command came from `agent_command` or `[agent_commands]` (`_agent_setting` already returns the setting name). The `chitty init` comments are in `src/chitty/config.py`.

Out of scope: per-agent model settings; changing how `--model` is read for logs (`session_model`).

## Acceptance Criteria

- [ ] In `tests/test_run_model_defaults.py`, `test_unqualified_work_and_review_select_independent_models` expects work and review with `agent_command` to get `--model work-model` and `--model review-model`, and review with a named agent (`agent="chosen"`, no `--model` in its command) to get no `--model`.
- [ ] A new property test in `tests/test_run_model_defaults.py` varies the mode (work, review, rebase, triage), whether the command is `agent_command` or a named agent, and whether the command or forwarded arguments give `--model X` or `--model=X`: the mode default is added only for `agent_command` with no model given, and a given model is never replaced.
- [ ] A new test in `tests/test_run_triage.py` runs triage through `chitty run` with a named agent selected and a `triage_model` set: the triage session gets no `--model`.
- [ ] `docs/plan/config.md`, `docs/plan/next-action-and-runner.md` and the model comments `chitty init` writes say the model settings apply only to `agent_command`.

## Plan

Pass the selected setting name into model-default selection at session, logging and triage call sites; test all modes and model argument forms, verify failures before the fix, and update configuration guidance.

## Notes

### 2026-12-12T12:24:35Z calm-teal-puffin

Before the fix, the new review and triage integration tests both failed: named agents received review-model and test/model respectively.

### 2026-12-12T12:26:00Z calm-teal-puffin

The new property test initially failed because its synthetic RepoConfig omitted required prefix; corrected the test fixture before proceeding.

### 2026-12-12T12:40:08Z youthful-zinc-puffin

Reviewed: make check passed; make test passed (1978 tests, 759 subtests).
1: pass - test_unqualified_work_and_review_select_independent_models passed; with the named-agent restriction removed in a detached HEAD worktree, it failed because review received --model review-model.
2: pass - test_model_defaults_follow_selected_setting passed; the same fault injection made it fail for named work without an explicit model, returning --model work-model.
3: pass - test_named_agent_triage_does_not_receive_default_model passed; the same fault injection made it fail with ['--model', 'test/model'] instead of [].
4: pass - inspected both plan documents and the generated work, review and rebase model comments in src/chitty/config.py; they restrict defaults to agent_command.
Fault-injection command: .venv/bin/pytest -q tests/test_run_model_defaults.py::test_unqualified_work_and_review_select_independent_models tests/test_run_model_defaults.py::test_model_defaults_follow_selected_setting tests/test_run_triage.py::test_named_agent_triage_does_not_receive_default_model; all three failed with the named-agent restriction removed.

## Summary

Model defaults now apply only to agent_command across work, review, rebase, triage and logging; named agents retain their configured arguments. Updated init comments and runner docs. Verified integration tests failed before the fix; make check and make test pass.

## History

- 2026-12-11T23:21:09Z brisk-ochre-falcon → planning
- 2026-12-11T23:21:14Z brisk-ochre-falcon planning → cold-read
- 2026-12-11T23:21:31Z brisk-ochre-falcon: cold read
- 2026-12-11T23:21:32Z brisk-ochre-falcon cold-read → planning
- 2026-12-11T23:21:42Z brisk-ochre-falcon: changed description, acceptance criteria
- 2026-12-11T23:21:43Z brisk-ochre-falcon planning → cold-read
- 2026-12-11T23:22:09Z brisk-ochre-falcon: cold read
- 2026-12-11T23:22:10Z brisk-ochre-falcon cold-read → planning
- 2026-12-11T23:22:23Z brisk-ochre-falcon: changed description, acceptance criteria
- 2026-12-11T23:22:24Z brisk-ochre-falcon planning → cold-read
- 2026-12-11T23:22:46Z brisk-ochre-falcon: cold read
- 2026-12-11T23:22:47Z brisk-ochre-falcon cold-read → planning
- 2026-12-11T23:22:51Z brisk-ochre-falcon planning → todo
- 2026-12-11T23:22:53Z brisk-ochre-falcon: renumbered from TASK-Q7C8N6
- 2026-12-12T12:21:25Z calm-teal-puffin todo → doing
- 2026-12-12T12:23:42Z calm-teal-puffin: ran work with agent_command
- 2026-12-12T12:23:52Z calm-teal-puffin: wrote the plan
- 2026-12-12T12:24:35Z calm-teal-puffin: changed notes
- 2026-12-12T12:26:00Z calm-teal-puffin: changed notes
- 2026-12-12T12:31:18Z calm-teal-puffin: changed summary
- 2026-12-12T12:33:25Z calm-teal-puffin: changed owner
- 2026-12-12T12:33:25Z calm-teal-puffin doing → review
- 2026-12-12T12:36:53Z youthful-zinc-puffin: ran review with agent_command
- 2026-12-12T12:40:08Z youthful-zinc-puffin: changed notes
- 2026-12-12T12:40:08Z youthful-zinc-puffin review → done
