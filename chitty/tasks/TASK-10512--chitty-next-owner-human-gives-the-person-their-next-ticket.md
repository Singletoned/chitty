---
title: '`chitty next --owner human` gives the person their next ticket'
status: done
labels:
  - epic:TASK-10513
priority: medium
created: 2026-12-16
moved_from: TASK-GZ36RP
---

## Description

A person asking for their next ticket runs `chitty next --owner human` and gets `--owner must name an agent, not human or empty`. `next` answers "what do I do now?", and a person needs that answer as much as an agent.

The refusal belongs in `chitty run` (`run.py`), which cannot launch a person. `next_queue` in `store.py` copies it, though nothing is launched there.

Change: with `--owner human`, `chitty next` (and the MCP `next` tool, which shares `next_queue`) gives the tickets `chitty list --needs-human` lists, in the same order, from the same contexts (discovered ones too, such as an unconfigured `human` directory). Share that selection and ordering in `store.py` so `list` and `next` cannot drift. `--count`, `--json` and `--mode` (`work`: `todo`, `doing`; `review`: `review`) work as they do now. With no matching ticket, `next` fails as it does for an empty queue, starting `no next ticket`. Output keeps its shape: the mode word is `review` for a ticket in `review`, otherwise `work`.

Update the `--owner` help, and the `chitty next` section of `docs/plan/next-action-and-runner.md` (which says `next` skips human tickets), to say `--owner human` picks tickets waiting on the person. Keep refusing an empty owner.

Out of scope: `chitty run --owner human`, which keeps its refusal; changing what `needs_human` matches.

## Acceptance Criteria

- [x] A new Hypothesis property test in `tests/test_list_needs_human.py`, with random tickets across the `tasks` and unconfigured `human` contexts as `test_lists_exactly_tickets_needing_a_person` makes, shows: the IDs from `chitty next --owner human --count N --json` are the first N IDs of `chitty list --needs-human --json` (kept to the mode's statuses when `--mode` is given); each `mode` is `review` exactly when the ticket is in `review`; with nothing left it exits non-zero with `no next ticket`.
- [x] A test in `tests/test_list_needs_human.py`, with a human-owned `review` ticket first, shows plain `chitty next --owner human` prints `review <ID>` and the MCP `next` tool with `owner="human"` returns that ticket.
- [x] Regression tests: `chitty next --owner ''` and `chitty run --owner human` still refuse with `--owner must name an agent`.

## Plan

Share the needs-human selection and ordering in store, use it for human next including mode and label filtering, and retain runner validation. Add property and CLI/MCP regression tests, verify failures before the fix, then update help and design documentation.

## Notes

### 2026-12-17T21:50:45Z youthful-silver-newt

Before the fix, the new property failed for a blocked ticket and an empty queue because next refused human; the CLI/MCP example also failed at the CLI refusal. Empty-owner and run-human regression passed.

### 2026-12-17T22:29:28Z able-russet-dormouse

Reviewed: make check and focused tests pass.
1: pass - test_human_next_matches_list passes; on the merge base with branch tests and PYTHONPATH=src it fails on human-owner refusal for both matching and empty queues.
2: pass - test_human_next_cli_and_mcp passes; on the merge base with branch tests and PYTHONPATH=src it fails with --owner must name an agent.
3: pass - test_next_empty_owner_and_run_human_refused passes.

## Summary

Human next shares needs-human selection and ordering with list, including discovered contexts, modes and labels; CLI and MCP coverage added. make check and make test passed.

## History

- 2026-12-16T20:54:50Z golden-white-urchin → backlog
- 2026-12-16T20:54:52Z golden-white-urchin: changed notes
- 2026-12-16T20:58:58Z golden-white-urchin: changed priority
- 2026-12-16T20:58:58Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-GZ36RP
- 2026-12-17T10:16:52Z golden-white-urchin: changed labels
- 2026-12-17T11:37:17Z plan-loop: changed owner
- 2026-12-17T11:37:17Z plan-loop to-plan → planning
- 2026-12-17T11:38:21Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-17T11:38:36Z plan-loop planning → cold-read
- 2026-12-17T11:38:59Z plan-loop: cold read
- 2026-12-17T11:39:01Z plan-loop cold-read → planning
- 2026-12-17T11:39:15Z plan-loop: changed description, acceptance criteria
- 2026-12-17T11:39:17Z plan-loop planning → cold-read
- 2026-12-17T11:39:46Z plan-loop: cold read
- 2026-12-17T11:39:47Z plan-loop cold-read → planning
- 2026-12-17T11:40:04Z plan-loop: changed description, acceptance criteria
- 2026-12-17T11:40:06Z plan-loop planning → cold-read
- 2026-12-17T11:40:32Z plan-loop: cold read
- 2026-12-17T11:40:33Z plan-loop cold-read → planning
- 2026-12-17T11:40:38Z plan-loop planning → to-approve
- 2026-12-17T11:40:55Z plan-loop: changed owner
- 2026-12-17T14:55:08Z human to-approve → todo
- 2026-12-17T21:41:50Z youthful-silver-newt todo → doing
- 2026-12-17T21:49:00Z youthful-silver-newt: ran work with agent_command
- 2026-12-17T21:49:16Z youthful-silver-newt: wrote the plan
- 2026-12-17T21:50:45Z youthful-silver-newt: changed notes
- 2026-12-17T22:05:12Z youthful-silver-newt: changed owner, summary
- 2026-12-17T22:05:12Z youthful-silver-newt doing → review
- 2026-12-17T22:27:36Z able-russet-dormouse: ran review with agent_command
- 2026-12-17T22:29:28Z able-russet-dormouse: changed notes; ticked acceptance criteria
- 2026-12-17T22:29:28Z able-russet-dormouse review → done
