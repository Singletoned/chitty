---
title: Dismiss inbox observations with a reason
status: done
labels:
  - epic:TASK-635
created: 2026-12-07
moved_from: TASK-PNMX8B
---

## Description

Observations pile up in the inbox with no way to clear them. `chitty inbox --observations` lists them, but `--dismiss` refuses `--observations`, and `--pull` refuses it too. On 2026-12-04 a triager filed a ticket from an observation by hand and still could not clear it, and 15 observations were waiting, several already ticketed.

Observations never become tickets (decided with the person, 2026-11-27, `TASK-117`), so `--pull --observations` stays refused. Instead, let `chitty inbox --observations --id ID [--id ID ...] --dismiss REASON` dismiss observations exactly as `--dismiss` dismisses suggestions (`TASK-10250`).

Changes:

1. `src/chitty/inbox.py`:
   - `parse_suggestion_id` and `claim_selected` take the kind (`suggestion` or `observation`). An ID is accepted bare (32 hex digits) or in the form the matching listing prints: `chitty inbox` prints the bare hex, `chitty inbox --observations` prints `observation-<hex>`. `pull` and `withdraw` keep the suggestion kind.
   - `dismiss(repo, ids, reason, *, observations: bool)` (keyword-only, no default) claims files of that kind and returns IDs as the listing prints them, once each in first-given order. Name each record after its source file (`suggestion-<hex>.md` or `observation-<hex>.md`) in `dismissed_path(project)`. Today the record name is built as `suggestion-{item['id']}.md`, which for an observation would give `suggestion-observation-<hex>.md`.
2. `src/chitty/cli.py` `inbox`: allow `--observations` with `--dismiss` and pass it through. Still refuse `--dismiss` without `--id`, or with `--pull` or `PROJECT`. Change the `--pull --observations` refusal to say how to clear them: observations never become tickets; file one with `chitty add` if needed, then run `chitty inbox --observations --id ID --dismiss REASON`. Change the `--id` help to "Select this inbox ID (repeatable)."
3. `src/chitty/mcp.py` `inbox`: pass `observations=False`. The MCP tool still does not handle observations (`TASK-117`).
4. `README.md`: one line beside `chitty inbox --id ID --dismiss REASON`, and `docs/plan/cli.md` line 18: say `--observations --dismiss` clears them.

Out of scope: pulling observations, MCP support for observations, listing or restoring dismissed records, `suggest --withdraw` for observations.

## Acceptance Criteria

- [ ] Hypothesis property test `tests/test_property_inbox.py::test_dismiss_observations_keeps_suggestions`: for any set of waiting suggestions and observations, and any non-empty selection of observation IDs (each given bare or as listed, repeats allowed), `dismiss(..., observations=True)` returns the selected IDs as `list_observations` prints them, once each in first-given order; afterwards `list_observations` holds exactly the others, `list_waiting` is unchanged, and `dismissed_path` holds `observation-<hex>.md` for each selected one. Adding a waiting suggestion's bare ID (which matches no observation) to the selection raises and changes nothing. Extend `test_parse_suggestion_id` to cover the observation kind and to refuse the other kind's prefix.
- [ ] `tests/test_cli.py::test_inbox_dismiss_observation`: after two `chitty suggest --observation` calls, `chitty inbox --observations --id <first listed ID> --dismiss reason` prints `dismissed <that ID>` and leaves only the other observation listed (listing order is by random file name, not creation); `chitty inbox --observations --pull` exits 2 and its message contains `--dismiss`. (Fixed CLI options, so an example.)
- [ ] Regression tests: the rest of `tests/test_property_inbox.py`, `tests/test_inbox.py` and `tests/test_mcp.py::test_inbox_dismiss` pass, with direct calls updated for the new signatures; `tests/test_cli.py::test_inbox_dismiss` passes with its `--observations` refusal case removed; `make check` passes.

## Plan

Generalize selected inbox claims by kind, preserve listing IDs and source filenames on dismissal, wire the CLI and MCP, and cover atomicity and mixed ID forms with property and CLI tests.

## Notes

### 2026-12-09T10:33:07Z zesty-amber-eel

The observation dismissal property test failed before the fix because dismiss did not accept observations; it now passes. make check and make test pass.

### 2026-12-09T10:39:33Z calm-hazel-adder

Reviewed: observation dismissal and CLI integration meet the criteria.
1: pass - property tests pass; on the merge base with branch tests applied, test_dismiss_observations_keeps_suggestions and test_parse_suggestion_id fail with TypeError for the new signatures.
2: pass - test_inbox_dismiss_observation passes; on the merge base it fails because --dismiss rejects --observations.
3: pass - make check and pytest tests/test_property_inbox.py tests/test_inbox.py tests/test_mcp.py::test_inbox_dismiss tests/test_cli.py::test_inbox_dismiss tests/test_cli.py::test_inbox_dismiss_observation: 43 passed, 6 subtests passed.

## Summary

Observation dismissal accepts bare or listed IDs, records the reason under the source filename, and leaves suggestions untouched. CLI guidance explains how to clear observations; MCP remains suggestion-only.

## History

- 2026-12-07T21:40:21Z kind-ochre-toad → backlog
- 2026-12-07T21:40:21Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-PNMX8B
- 2026-12-07T22:21:07Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:35:54Z plan-loop: changed owner
- 2026-12-07T23:35:54Z plan-loop to-plan → planning
- 2026-12-07T23:37:08Z plan-loop: replaced notes; changed title, labels, description, acceptance criteria
- 2026-12-07T23:37:23Z plan-loop planning → cold-read
- 2026-12-07T23:37:48Z plan-loop: cold read
- 2026-12-07T23:37:51Z plan-loop cold-read → planning
- 2026-12-07T23:38:03Z plan-loop: changed acceptance criteria
- 2026-12-07T23:38:07Z plan-loop planning → to-approve
- 2026-12-07T23:38:18Z plan-loop: changed acceptance criteria
- 2026-12-09T09:22:06Z human: changed owner
- 2026-12-09T09:22:06Z human to-approve → todo
- 2026-12-09T10:26:43Z zesty-amber-eel todo → doing
- 2026-12-09T10:28:58Z zesty-amber-eel: ran work with agent_command
- 2026-12-09T10:29:12Z zesty-amber-eel: wrote the plan
- 2026-12-09T10:33:07Z zesty-amber-eel: changed notes, summary
- 2026-12-09T10:35:18Z zesty-amber-eel: changed owner
- 2026-12-09T10:35:18Z zesty-amber-eel doing → review
- 2026-12-09T10:38:34Z calm-hazel-adder: ran review with agent_command
- 2026-12-09T10:39:33Z calm-hazel-adder: changed notes
- 2026-12-09T10:39:33Z calm-hazel-adder review → done
