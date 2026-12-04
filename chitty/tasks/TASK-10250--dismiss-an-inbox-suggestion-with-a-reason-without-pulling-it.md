---
title: Dismiss an inbox suggestion with a reason, without pulling it
status: done
labels:
  - epic:TASK-635
created: 2026-12-02
---

## Description

Triagers who want to record why they refused a suggestion must pull it and then drop the ticket. On 2026-12-02 triaging 56 suggestions meant pulling all of them and then 24 separate `chitty edit -s dropped` calls. `chitty suggest . --withdraw ID` removes one waiting suggestion at a time, with no reason.

Add one option (the person's choice, 2026-12-02, over a new command): `chitty inbox --id ID [--id ID ...] --dismiss REASON`. Records stay machine-local, as the inbox is.

Changes:

1. `src/chitty/inbox.py`: add `dismiss(repo: Repo, ids: Sequence[str], reason: str) -> list[str]`, which returns the dismissed IDs in first-given order, each once.
   - Before touching any file, strip the reason, then refuse empty `ids` and a reason that is empty or contains `\n`.
   - Call `check_project_owner(project, repo.root)`, then `claim_selected`, so an unknown ID refuses the whole call.
   - Create the directory and write each record, in first-given order, to `dismissed_path(project) / "suggestion-<id>.md"`: the original file with `reason` and `dismissed` (ISO date) added to its frontmatter through `render_scalar`. If any write fails, remove the records this call wrote, `release` the claims and re-raise.
   - Only after every record is written, delete the claimed `.processing` files. A failed delete raises, leaving the records and a `.processing` file, which is never listed or pulled.
2. `src/chitty/config.py`: add `dismissed_path(project)` returning `chitty_data_path() / "dismissed" / project`, outside `inbox_path` so `_dead_inbox` still hides dead registrations.
3. `src/chitty/cli.py` `inbox`: add `--dismiss REASON`; print the `actor` line as `--pull` does, then `dismissed <id>` each. `--id` requires `--pull` or `--dismiss`. Refuse `--dismiss` without `--id`, or with `--pull`, `--observations` or `PROJECT`.
4. `src/chitty/mcp.py` `inbox`: add `dismiss: str | None = None` with the matching refusals, returning the IDs. Update the tool description.
5. `README.md`: one line beside `chitty inbox --pull`.

Dismissing writes no ticket files: no write lock, no commit.

Out of scope: dismissing observations, listing or restoring dismissed suggestions, telling the sender, a file form of the reason, changing `suggest --withdraw`.

## Acceptance Criteria

- [x] Hypothesis property test `tests/test_property_inbox.py::test_dismiss_selected_ids_keeps_rest`: for any waiting suggestions and any non-empty selection of their IDs (repeats allowed), `dismiss` returns the selected IDs once each in first-given order and leaves exactly the others waiting; adding an unknown ID raises, leaving all waiting and no record.
- [x] Hypothesis property test `tests/test_property_inbox.py::test_dismiss_record_round_trip`: for any non-blank reason without `\n` (valid Unicode), and any title and description `suggest` accepts, `_read_suggestion` on the record gives the stripped reason, today as `dismissed`, and the same title, origin, created date and description as `list_waiting` gave before; blank reasons and reasons with an inner `\n` raise and leave it waiting.
- [x] `tests/test_inbox.py::test_dismiss_restores_inbox_when_record_fails`: with a directory already at the second record's path, dismissing two raises; both are waiting again, with no first record and no `.processing` file. `tests/test_inbox.py::test_dismiss_refuses_project_owned_elsewhere`: a live owner in another repository is refused and the suggestion stays waiting. (Fixed states, so examples.)
- [x] `tests/test_cli.py::test_inbox_dismiss` and `tests/test_mcp.py::test_inbox_dismiss`: dismissing two of three suggestions reports both IDs, leaves one listed and creates no ticket; `--dismiss` without `--id`, or with `--pull`, `--observations` (CLI only) or `PROJECT`, fails and dismisses nothing. (Fixed options, so examples.)

## Plan

Validate and claim selected suggestions, write reversible local dismissal records, then remove claims; expose the operation through CLI and MCP and cover selection, round trips, failures and option validation.

## Notes

### 2026-12-04T00:20:36Z able-pearl-eel

Decided: an existing dismissal record -> refuse instead of overwriting it, because rollback must never remove an earlier record. A thorough property run exposed fixture leakage when Hypothesis stopped during selection; moved the draw inside cleanup and verified the fix.

### 2026-12-04T00:27:25Z lively-lilac-stoat

Reviewed: Focused tests and make check pass; make test: 1559 passed.
1: pass - test_dismiss_selected_ids_keeps_rest passes; on merge base with branch tests, pytest fails collection because dismissed_path does not exist.
2: pass - test_dismiss_record_round_trip passes; on merge base with branch tests, pytest fails collection because dismissed_path does not exist.
3: pass - both specified test_inbox tests pass; on merge base with branch tests, pytest fails collection because dismissed_path does not exist.
4: pass - both interface tests pass; on merge base with branch tests, CLI test fails with No such option --dismiss and MCP test fails DID NOT RAISE ToolError.

## Summary

Added local, reasoned dismissal of selected inbox suggestions through CLI and MCP, with rollback on record-write failure and property and interface coverage. Verified make check, make test, focused tests and thorough property tests.

## History

- 2026-12-02T15:48:34Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:34Z kind-ebony-gannet: changed notes
- 2026-12-02T15:51:22Z kind-ebony-gannet: changed labels
- 2026-12-02T18:10:48Z kind-ebony-gannet: changed title, description
- 2026-12-03T19:44:11Z kind-ebony-gannet backlog → to-plan
- 2026-12-03T20:18:01Z plan-loop: changed owner
- 2026-12-03T20:18:01Z plan-loop to-plan → planning
- 2026-12-03T20:19:11Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-03T20:19:11Z plan-loop planning → cold-read
- 2026-12-03T20:20:33Z plan-loop: changed description, acceptance criteria
- 2026-12-03T20:20:33Z plan-loop cold-read → planning
- 2026-12-03T20:20:37Z plan-loop planning → cold-read
- 2026-12-03T20:22:03Z plan-loop: changed description, acceptance criteria
- 2026-12-03T20:22:03Z plan-loop cold-read → planning
- 2026-12-03T20:22:06Z plan-loop planning → cold-read
- 2026-12-03T20:22:08Z plan-loop cold-read → planning
- 2026-12-03T20:22:11Z plan-loop planning → to-approve
- 2026-12-03T22:47:34Z human: changed owner
- 2026-12-03T22:47:34Z human to-approve → todo
- 2026-12-04T00:14:54Z able-pearl-eel todo → doing
- 2026-12-04T00:16:39Z able-pearl-eel: wrote the plan
- 2026-12-04T00:20:36Z able-pearl-eel: changed notes
- 2026-12-04T00:20:59Z able-pearl-eel: changed summary
- 2026-12-04T00:22:25Z able-pearl-eel doing → review
- 2026-12-04T00:27:25Z lively-lilac-stoat: changed notes; ticked acceptance criteria
- 2026-12-04T00:27:25Z lively-lilac-stoat review → done
