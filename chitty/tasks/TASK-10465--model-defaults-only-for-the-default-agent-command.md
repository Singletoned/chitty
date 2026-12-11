---
title: 'Model defaults: only for the default agent_command'
status: todo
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
