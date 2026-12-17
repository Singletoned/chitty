---
title: '`list --search` fails on stale backup branches'
status: planning
labels:
  - bug
  - owner:plan-loop
created: 2026-12-17
moved_from: TASK-H49J7J
---

## Description

In taidy on 2026-12-17, `chitty list --all --search release` (and `--search rust`) aborted with: Error: backup/task-4-pre-rebase:chitty/tasks/TASK-4--...md: unknown frontmatter key 'owner' ... on another branch rebase onto the main branch. The repo has 15 old `backup/task-*` branches from earlier rebases. Search reads every branch's newest copy, so one old-format ticket on an abandoned branch breaks the whole search, and the advice (rebase that branch) is wrong for a backup branch. Cost: had to fall back to grep and `chitty show` while triaging. Suggested: when scanning other branches, skip (with a one-line warning) copies that fail to parse, or ignore branches whose ticket copy is older than main's.

## Notes

### 2026-12-17T20:21:00Z able-zinc-jay

Suggestion origin: taidy

## History

- 2026-12-17T20:21:00Z able-zinc-jay → backlog
- 2026-12-17T20:21:00Z able-zinc-jay: changed notes
- 2026-12-17T20:22:20Z able-zinc-jay: changed labels
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-H49J7J
- 2026-12-17T20:29:49Z able-zinc-jay backlog → to-plan
- 2026-12-17T21:24:41Z plan-loop: changed owner
- 2026-12-17T21:24:41Z plan-loop to-plan → planning
