---
title: '`inbox --pull PROJECT` adopts an ownerless inbox'
status: todo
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

- [ ] New Hypothesis property test `tests/test_property_inbox.py::test_adopt_ownerless_inbox`: generate an ownerless inbox of suggestions and observations, waiting requests for both projects, and one operation: pull (all, or a subset of suggestion IDs, duplicates allowed) or dismiss (a subset of suggestion IDs, or of observation IDs with `--observations`), run with PROJECT from a linked worktree of another project. Each pulled suggestion becomes exactly one backlog ticket with its title and `Suggestion origin` note; dismiss creates none and writes each item's dismissal record, with the reason, under PROJECT's dismissed directory; exactly the selected items leave; no request changes; the current project's inbox is unchanged; after the operation the directory is gone if `repo` was its only entry left and kept otherwise, including when an extra file is left in it.
- [ ] New test `tests/test_inbox.py::test_project_pull_and_dismiss_refusals`: `--pull` or `--dismiss` with a project owned by another checkout, with the current project, with a path, with an unknown name, or with a `REQ-` ID (alone or with a suggestion ID) exits non-zero with an error naming the cause (the owner path for owned projects) and leaves every inbox unchanged; after an adopted inbox is removed, `chitty suggest` to its name fails as unknown. Update `tests/test_inbox.py::test_inbox_lists_named_project_and_path_outside_repo` and `tests/test_mcp.py::test_inbox_lists_named_project_and_refuses_pull_with_project`, which expect the old refusal.
- [ ] New test `tests/test_mcp.py::test_inbox_adopts_ownerless_project`: MCP `inbox` with `project` and `pull=True` imports an ownerless inbox's suggestion, and with `project`, `ids` and `dismiss` dismisses one.
- [ ] Regression tests: `tests/test_inbox.py` and `tests/test_mcp.py::test_inbox_dismiss` pass.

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
