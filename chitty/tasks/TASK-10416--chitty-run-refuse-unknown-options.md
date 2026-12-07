---
title: '`chitty run`: refuse unknown options'
status: todo
labels:
  - needs-minor
created: 2026-12-07
moved_from: TASK-QT6X5K
---

## Description

`chitty run` is declared with `ignore_unknown_options` (`src/chitty/cli.py`, the `run` command), so a mistyped or removed option is passed to the agent and a real run starts. While verifying `TASK-10324`, a worker ran `chitty run --check-setup` after that option was removed: it took `TASK-10325`, started an agent that exited 1, and the runner returned the ticket to `todo`.

Remove `ignore_unknown_options` from the `run` command's `context_settings`, keeping `allow_extra_args`, so Click refuses an unknown option before `--` with its usual `No such option` usage error (exit 2) and agent options go only after `--`, as `README.md` already shows (`chitty run -- --model MODEL`). Change the docstring to `Run the next ticket, or the one named by --ticket; arguments after -- go to the agent.` Labelled `needs-minor`: anyone passing agent options without `--` must add it.

Out of scope: bare words without `--`, which Click still forwards (`chitty run foo` passes `foo`); any option-like token before `--` is refused.

## Acceptance Criteria

- [ ] New test `tests/test_next.py::test_run_refuses_unknown_option`: in a repository with one `todo` ticket and an agent command that would change it, `chitty run --check-setup` exits 2 with `No such option` in its output, the ticket is still `todo`, and the agent did not run. Fails today because the agent runs. No property: one fixed option-parsing case.
- [ ] Regression tests: `tests/test_next.py::test_run_mode_selects_only_its_own_tickets_and_is_not_forwarded`, `tests/test_next.py::test_run_agent_selects_command_and_forwards_arguments` and `tests/test_next.py::test_run_forwards_arguments_and_uses_a_fresh_actor_per_invocation` (arguments after `--` still reach the agent).

## Notes

### 2026-12-07T21:40:16Z kind-ochre-toad

Suggestion origin: chitty

## History

- 2026-12-07T21:40:15Z kind-ochre-toad → backlog
- 2026-12-07T21:40:16Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-QT6X5K
- 2026-12-07T22:27:14Z kind-ochre-toad backlog → planning
- 2026-12-07T22:27:16Z kind-ochre-toad: changed title, labels, description, acceptance criteria
- 2026-12-07T22:27:19Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:28:21Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:28:23Z kind-ochre-toad: changed description
- 2026-12-07T22:28:23Z kind-ochre-toad planning → todo
