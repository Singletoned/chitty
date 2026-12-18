---
title: '`inbox --pull PROJECT` adopts an ownerless inbox'
status: done
labels:
  - epic:cross-project
priority: medium
created: 2026-12-16
moved_from: TASK-QQXP7P
---

## Description

`chitty suggest <name> --create` makes an inbox with an empty `repo` file (no owner checkout). Its suggestions can only be listed: `chitty inbox <name>` refuses `--pull` and `--dismiss` with a project, so they wait forever. Example: `~/.local/share/chitty/inbox/mate/` holds three suggestions meant for `make-mate`, and sends to `mate` keep landing there.

Let the current repository adopt an ownerless inbox:

- `chitty inbox PROJECT --pull [--id ID ...]` imports PROJECT's waiting suggestions into the current repository through the existing pull code, so they become backlog tickets with the origin note. Requests are never claimed: `REQ-` IDs with PROJECT are refused before any change, even mixed with suggestion IDs.
- `chitty inbox PROJECT --id ID --dismiss REASON` (with or without `--observations`) dismisses PROJECT's items as `--dismiss` does today, recording them under PROJECT's dismissed directory.
- After either, remove PROJECT's inbox directory when `repo` is its only entry, so later sends to that name fail as an unknown project.
- PROJECT must be a registered name whose `repo` file is empty. Anything else is refused before changing files: a project owned by a checkout (this one included) names its owner; a path or unknown name gets a clear error.
- The MCP `inbox` tool accepts `project` with `pull` or `dismiss` under the same rules (suggestions only; it has no observations option). Keep the logic in `src/chitty/inbox.py`.
- Update the `inbox` line in `docs/plan/cli.md`.

Out of scope: warning about misnamed projects when sending (`TASK-10529`); `chitty insist`; the existing `mate` inbox (the person adopts it once this lands).

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_property_inbox.py::test_adopt_ownerless_inbox`: generate an ownerless inbox of suggestions and observations, waiting requests for both projects, and one operation: pull (all, or a subset of suggestion IDs, duplicates allowed) or dismiss (a subset of suggestion IDs, or of observation IDs with `--observations`), run with PROJECT from a linked worktree of another project. Each pulled suggestion becomes exactly one backlog ticket with its title and `Suggestion origin` note; dismiss creates none and writes each item's dismissal record, with the reason, under PROJECT's dismissed directory; exactly the selected items leave; no request changes; the current project's inbox is unchanged; after the operation the directory is gone if `repo` was its only entry left and kept otherwise, including when an extra file is left in it.
- [x] New test `tests/test_inbox.py::test_project_pull_and_dismiss_refusals`: `--pull` or `--dismiss` with a project owned by another checkout, with the current project, with a path, with an unknown name, or with a `REQ-` ID (alone or with a suggestion ID) exits non-zero with an error naming the cause (the owner path for owned projects) and leaves every inbox unchanged; after an adopted inbox is removed, `chitty suggest` to its name fails as unknown. Update `tests/test_inbox.py::test_inbox_lists_named_project_and_path_outside_repo` and `tests/test_mcp.py::test_inbox_lists_named_project_and_refuses_pull_with_project`, which expect the old refusal.
- [x] New test `tests/test_mcp.py::test_inbox_adopts_ownerless_project`: MCP `inbox` with `project` and `pull=True` imports an ownerless inbox's suggestion, and with `project`, `ids` and `dismiss` dismisses one.
- [x] Regression tests: `tests/test_inbox.py` and `tests/test_mcp.py::test_inbox_dismiss` pass.

## Plan

Strengthen the existing property and refusal tests to assert exact ticket multiplicities and complete inbox snapshots, then run formatting, checks, and targeted tests.

## Notes

### 2026-12-18T01:35:18Z daring-umber-urchin

Regression test test_adopt_ownerless failed before the fix: pull rejected the project argument with TypeError.

### 2026-12-18T01:56:17Z golden-navy-gannet

Review failed (tests): The required property and refusal tests do not verify all specified invariants.
1: fail - `test_adopt_ownerless_inbox` checks only that each created title belongs to the selected set, not that every selected title appears exactly once; it never checks that dismiss creates no tickets, and checks only that the current inbox item exists, not that the inbox is unchanged. Assert exact title multiplicities, zero created tickets on dismiss, and a full current-inbox snapshot. On the merge base, the new test fails with `TypeError: pull() got an unexpected keyword argument 'project'` and the same for dismiss; it passes on this branch.
2: fail - `test_project_pull_and_dismiss_refusals` checks only that the orphan suggestion still exists, not that every inbox remains unchanged after each refusal. Snapshot all relevant inboxes and compare their full contents after each attempt. On the merge base this test fails because the old error says `--pull cannot be combined with PROJECT` instead of naming the owner; it passes on this branch.
3: pass - `test_inbox_adopts_ownerless_project` passes; on the merge base it fails with `pull cannot be combined with project`.
4: pass - `.venv/bin/pytest -q tests/test_inbox.py tests/test_mcp.py::test_inbox_dismiss` passes. `make check` passes.

### 2026-12-18T02:16:00Z jolly-amber-lapwing

Reviewed: Previous test gaps are resolved; complete branch diff inspected.
1: pass - `test_adopt_ownerless_inbox` passes; with branch tests applied to the merge base and `PYTHONPATH=src`, it fails with unexpected `project` arguments for pull and dismiss.
2: pass - `test_project_pull_and_dismiss_refusals` passes and snapshots all inboxes; on the merge base it fails because the error does not name the owner. Earlier review's snapshot finding is resolved.
3: pass - `test_inbox_adopts_ownerless_project` passes; on the merge base it fails with `pull cannot be combined with project`.
4: pass - `.venv/bin/pytest -q tests/test_property_inbox.py::test_adopt_ownerless_inbox tests/test_inbox.py tests/test_mcp.py::test_inbox_adopts_ownerless_project tests/test_mcp.py::test_inbox_dismiss` reports 38 passed, 6 subtests passed. `make check` passes.

## Summary

Ownerless named inbox adoption works through CLI and MCP. Strengthened property and refusal tests to verify exact created titles, no tickets on dismissal, and complete inbox snapshots. Targeted tests and make check pass.

## History

- 2026-12-16T20:54:24Z golden-white-urchin → backlog
- 2026-12-16T20:54:26Z golden-white-urchin: changed notes
- 2026-12-16T20:59:13Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:59:13Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-QQXP7P
- 2026-12-17T12:48:09Z plan-loop: changed owner
- 2026-12-17T12:48:09Z plan-loop to-plan → planning
- 2026-12-17T12:49:29Z plan-loop: changed title, description, acceptance criteria
- 2026-12-17T12:49:55Z plan-loop: replaced notes
- 2026-12-17T12:50:11Z plan-loop planning → cold-read
- 2026-12-17T12:50:45Z plan-loop: cold read
- 2026-12-17T12:50:48Z plan-loop cold-read → planning
- 2026-12-17T12:51:22Z plan-loop planning → cold-read
- 2026-12-17T12:51:55Z plan-loop: cold read
- 2026-12-17T12:52:03Z plan-loop cold-read → planning
- 2026-12-17T12:52:34Z plan-loop: changed description, acceptance criteria
- 2026-12-17T12:52:42Z plan-loop planning → cold-read
- 2026-12-17T12:53:36Z plan-loop: cold read
- 2026-12-17T12:53:37Z plan-loop cold-read → planning
- 2026-12-17T12:54:02Z plan-loop: changed description, acceptance criteria
- 2026-12-17T12:54:05Z plan-loop planning → cold-read
- 2026-12-17T12:54:40Z plan-loop: cold read
- 2026-12-17T12:54:41Z plan-loop cold-read → planning
- 2026-12-17T12:54:57Z plan-loop: changed description, acceptance criteria
- 2026-12-17T12:55:00Z plan-loop planning → cold-read
- 2026-12-17T12:55:27Z plan-loop: cold read
- 2026-12-17T12:55:28Z plan-loop cold-read → planning
- 2026-12-17T12:55:34Z plan-loop: changed description, acceptance criteria
- 2026-12-17T12:55:35Z plan-loop planning → cold-read
- 2026-12-17T12:56:03Z plan-loop: cold read
- 2026-12-17T12:56:06Z plan-loop cold-read → planning
- 2026-12-17T12:56:12Z plan-loop planning → to-approve
- 2026-12-17T12:56:59Z plan-loop: changed owner
- 2026-12-17T17:34:08Z human to-approve → todo
- 2026-12-18T01:29:57Z daring-umber-urchin todo → doing
- 2026-12-18T01:34:38Z daring-umber-urchin: ran work with agent_command
- 2026-12-18T01:34:52Z daring-umber-urchin: wrote the plan
- 2026-12-18T01:35:18Z daring-umber-urchin: changed notes
- 2026-12-18T01:50:08Z daring-umber-urchin: changed owner, summary
- 2026-12-18T01:50:08Z daring-umber-urchin doing → review
- 2026-12-18T01:54:46Z golden-navy-gannet: ran review with agent_command
- 2026-12-18T01:56:17Z golden-navy-gannet: changed acceptance criteria, notes
- 2026-12-18T01:56:17Z golden-navy-gannet review → doing
- 2026-12-18T02:04:02Z tidy-bronze-otter: ran work with agent_command
- 2026-12-18T02:04:12Z tidy-bronze-otter: wrote the plan
- 2026-12-18T02:09:54Z tidy-bronze-otter: changed owner, summary
- 2026-12-18T02:09:54Z tidy-bronze-otter doing → review
- 2026-12-18T02:13:55Z jolly-amber-lapwing: ran review with agent_command
- 2026-12-18T02:16:00Z jolly-amber-lapwing: changed notes; ticked acceptance criteria
- 2026-12-18T02:16:00Z jolly-amber-lapwing review → done
