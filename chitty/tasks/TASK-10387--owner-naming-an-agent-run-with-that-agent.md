---
title: 'Owner naming an agent: run with that agent'
status: done
labels:
  - epic:owner-labels
  - needs-minor
depends_on:
  - TASK-10389
created: 2026-12-07
moved_from: TASK-CM2NHA
---

## Description

The owner says who acts on a ticket's current step; it is cleared or changed as the ticket moves on. If the owner is the name of a merged `[agent_commands]` entry, the runner takes the ticket and runs that step with that agent. Any other owner (a person, `human`) holds the ticket for that person. This replaces `untestable_agent`, which only worked for one hard-coded label.

- `src/chitty/selection.py`: in `skip_reason` (line 160) and `empty_queue_summary` (line 204), replace `untestable_agent: bool` with `agent_owners: frozenset[str]`, the merged `[agent_commands]` names passed from `store.py:3283, 3420, 3437`. A `todo` or `doing` ticket whose owner is in `agent_owners` is not skipped for its owner. Review is unchanged: entering `review` clears the owner (`store.py:2363`) unless a person is named, so the normal reviewer runs it. Leave the `untestable` handling in `selection_owner` as it is (`TASK-10390` removes it).
- `src/chitty/run.py` near lines 303-310: replace the `untestable` check. When `--agent` is not given and the ticket's owner is an `[agent_commands]` name, the session runs with that agent. `chitty run --owner X` (line 265) refuses an `X` that is not a merged `[agent_commands]` name, because only agents are run; with no matching ticket it reports an empty queue as now.
- `src/chitty/planning.py` near line 215: `chitty join` on a ticket with no planning record no longer checks for `untestable`. It uses the `[join_commands]` entry for the agent of the ticket's latest work attempt: `last_agent(task, "work")` from `TASK-10389` returns `agent_commands.<name>`, and `<name>` is the key. It fails clearly when there is no such entry, when the work ran with the plain `agent_command`, or when the agent has no join command.
- `src/chitty/config.py`: remove `untestable_agent`. Unknown keys are only warned about today (`_remove_unknown_configuration_keys`, near line 526), so add an explicit check before them: a config that sets `untestable_agent` is refused with an error saying to set the ticket owner to the agent name instead.
- Update `docs/plan/config.md` (the `untestable_agent` and `[join_commands]` paragraphs) and the `untestable` bullet in `docs/plan/pipeline-and-feedback.md`. Rewrite or delete the `untestable_agent` tests in `tests/test_run_untestable_agent.py`, `tests/test_next.py`, `tests/test_config.py` and `tests/test_join_work.py`.

Out of scope: the rule that an unowned ticket labelled `untestable` counts as owned (`selection_owner`), the `/review` page, and the `human` context; other tickets in `epic:owner-labels` handle them.

## Acceptance Criteria

- [x] A Hypothesis property test in `tests/test_selection_agent_owner.py` calling `skip_reason` directly: for any `todo` or `doing` ticket with an owner, no lock, conflict or unfinished dependency, and outside the `human` context, it returns `None` when the owner is in `agent_owners` and a held reason when it is not.
- [x] `tests/test_run_agent_owner.py::test_run_uses_owner_agent`: `chitty run` with no `--ticket` picks a `todo` ticket owned by `writer` and runs the `agent_commands.writer` command; with `--agent other` it runs `other`; `chitty run --owner alice` fails because `alice` is not an agent.
- [x] `tests/test_config.py::test_untestable_agent_refused`: loading a `chitty.toml` that sets `untestable_agent` fails with an error that names the setting.

## Plan

Replace the legacy untestable-agent configuration with merged agent-owner selection and dispatch; resolve work joins from recorded agent history, update documentation and cover selection, dispatch, configuration and joining with tests.

## Notes

### 2026-12-08T10:29:17Z calm-lilac-urchin

Confirmed the configuration regression test fails on the original implementation when the named agent exists, and passes after refusing the removed setting. Decided: an implicit untestable owner remains held even if an agent has that name, because only an explicit ticket owner should dispatch that agent.

### 2026-12-08T10:34:32Z calm-lilac-urchin

Against the original implementation, the selection property fails because agent_owners is unsupported and the runner integration fails with 1 owned; both pass with the change. The full suite passed (1819 tests), then a focused plain-agent join error test was added and passed.

### 2026-12-08T10:44:09Z open-indigo-newt

Reviewed: make check and make test passed (1820 tests). Verified the three criterion tests against the merge base in a detached worktree, then removed it.
1: pass - test_agent_owner_is_selectable passes; on the base it fails with unexpected agent_owners keyword.
2: pass - test_run_uses_owner_agent passes; on the base it fails with no next ticket, 1 owned.
3: pass - test_untestable_agent_refused passes; on the base it fails with DID NOT RAISE ChittyError.

## Summary

Agent-owned work is selectable and runs with the named agent unless overridden; joins use the latest recorded work agent. Removed untestable_agent with a migration error. Checks and the full test suite pass; new selection, runner and configuration tests were verified against the original behavior.

## History

- 2026-12-07T17:33:16Z plucky-ebony-falcon → planning
- 2026-12-07T17:33:56Z plucky-ebony-falcon planning → cold-read
- 2026-12-07T17:36:12Z plucky-ebony-falcon cold-read → planning
- 2026-12-07T21:11:17Z plucky-ebony-falcon: changed dependencies, description
- 2026-12-07T21:11:20Z plucky-ebony-falcon: changed acceptance criteria
- 2026-12-07T21:11:43Z plucky-ebony-falcon planning → cold-read
- 2026-12-07T21:13:54Z plucky-ebony-falcon: changed description
- 2026-12-07T21:13:54Z plucky-ebony-falcon cold-read → planning
- 2026-12-07T21:13:56Z plucky-ebony-falcon: changed acceptance criteria
- 2026-12-07T21:14:15Z plucky-ebony-falcon: changed description
- 2026-12-07T21:14:29Z plucky-ebony-falcon planning → todo
- 2026-12-07T21:14:53Z plucky-ebony-falcon: renumbered from TASK-CM2NHA
- 2026-12-08T10:02:11Z calm-lilac-urchin todo → doing
- 2026-12-08T10:21:59Z calm-lilac-urchin: ran work with agent_command
- 2026-12-08T10:22:16Z calm-lilac-urchin: wrote the plan
- 2026-12-08T10:29:17Z calm-lilac-urchin: changed notes
- 2026-12-08T10:34:32Z calm-lilac-urchin: changed notes
- 2026-12-08T10:34:45Z calm-lilac-urchin: changed summary
- 2026-12-08T10:37:20Z calm-lilac-urchin: changed owner
- 2026-12-08T10:37:20Z calm-lilac-urchin doing → review
- 2026-12-08T10:40:44Z open-indigo-newt: ran review with agent_command
- 2026-12-08T10:44:09Z open-indigo-newt: changed notes; ticked acceptance criteria
- 2026-12-08T10:44:09Z open-indigo-newt review → done
