---
title: "Plan commands: `[plan_commands]` setting"
status: todo
labels:
  - epic:plan-loop
created: 2026-12-05
moved_from: TASK-NFJQ4E
---

## Description

The plan loop is moving from `scripts/plan_loop.py` into `chitty run --mode plan` (parent `TASK-10157`). It needs agent commands that can start a session with a known ID, resume it with a prompt, and let a person join it. The runner's `agent_command` cannot do that, and the script hard-codes Claude.

Add a `[plan_commands]` table to the repository config (`RepoConfig` in `src/chitty/config.py`) with three optional string keys:

- `start`: must contain `{session}` and `{prompt}`. Starts a planning session.
- `resume`: must contain `{session}` and `{prompt}`. Resumes a session without a person, with a prompt.
- `join`: must contain `{session}`. Opens the session for a person.

Validate at load: a missing placeholder, a blank value, or an unknown key inside `[plan_commands]` is a config error naming the key (top-level unknown keys keep warning, as now). Expose it as `RepoConfig.plan_commands`, a frozen model, or `None` when the table is absent. Leave `CONFIG_LAYOUT` alone: it lists top-level keys; the layout puts the table after `[agent_commands]`. `chitty init`'s template does not mention it. Document the table in `docs/plan/config.md` with this repository's values as the example:

```toml
[plan_commands]
start = "claude --model opus --permission-mode bypassPermissions --disallowedTools 'Bash(git push *)' --session-id {session} -p {prompt}"
resume = "claude --model opus --permission-mode bypassPermissions --disallowedTools 'Bash(git push *)' --resume {session} -p {prompt}"
join = "claude --model opus --permission-mode bypassPermissions --disallowedTools 'Bash(git push *)' --resume {session}"
```

Out of scope: using the commands (later tickets); the machine-level config (`MachineConfig`); editing this repository's `chitty.toml` (tickets never do).

## Acceptance Criteria

- [ ] New test `tests/test_config.py::test_plan_commands`, a property test with Hypothesis: for generated command strings, a `[plan_commands]` table loads when each key has its required placeholders; loading fails with an error whose text contains the key name when a required placeholder is missing, the value is blank, or the key is unknown.

## History

- 2026-12-05T08:46:09Z witty-silver-jay → planning
- 2026-12-05T08:48:35Z witty-silver-jay planning → cold-read
- 2026-12-05T08:49:57Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-05T08:49:57Z witty-silver-jay cold-read → planning
- 2026-12-05T08:53:05Z witty-silver-jay planning → cold-read
- 2026-12-05T08:55:38Z witty-silver-jay cold-read → planning
- 2026-12-05T08:55:41Z witty-silver-jay planning → todo
- 2026-12-05T08:56:46Z witty-silver-jay: renumbered from TASK-NFJQ4E
