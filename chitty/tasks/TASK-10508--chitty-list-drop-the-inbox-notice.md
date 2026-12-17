---
title: '`chitty list`: drop the inbox notice'
status: todo
labels:
  - bug
priority: medium
created: 2026-12-16
moved_from: TASK-DMQPW9
---

## Description

`chitty list` prints `suggestions waiting: run chitty inbox --pull in a plan worktree` on stderr whenever the project's inbox holds suggestions. Agents run `chitty list` often and almost never act on this line, so it is noise in their context. Remove it.

Scope: the notice in `list_` in `src/chitty/cli.py`, and any import that becomes unused. `chitty list` output is otherwise unchanged.

Out of scope: `chitty inbox` and its own messages, such as `no suggestions waiting`.

## Acceptance Criteria

- [ ] A test in `tests/test_inbox.py` puts a suggestion in the project's inbox, runs `chitty list`, and shows that it succeeds and that neither stdout nor stderr contains `suggestions waiting`.

## History

- 2026-12-16T20:54:58Z golden-white-urchin → backlog
- 2026-12-16T20:54:59Z golden-white-urchin: changed notes
- 2026-12-16T20:59:05Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:59:05Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-DMQPW9
- 2026-12-17T11:10:41Z plan-loop: changed owner
- 2026-12-17T11:10:41Z plan-loop to-plan → planning
- 2026-12-17T17:32:16Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-17T17:32:22Z plan-loop planning → cold-read
- 2026-12-17T17:32:40Z plan-loop: cold read
- 2026-12-17T17:32:42Z plan-loop cold-read → planning
- 2026-12-17T17:32:47Z plan-loop: changed acceptance criteria
- 2026-12-17T17:32:49Z plan-loop planning → cold-read
- 2026-12-17T17:33:06Z plan-loop: cold read
- 2026-12-17T17:33:08Z plan-loop cold-read → planning
- 2026-12-17T17:33:15Z plan-loop planning → to-approve
- 2026-12-17T17:33:30Z plan-loop: changed owner
- 2026-12-17T17:36:01Z human to-approve → todo
