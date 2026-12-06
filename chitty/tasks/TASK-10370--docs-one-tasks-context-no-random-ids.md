---
title: 'Docs: one `tasks` context, no random IDs'
status: todo
labels:
  - epic:TASK-262
  - untestable
difficulty: low
owner: untestable
depends_on:
  - TASK-10185
created: 2026-12-06
moved_from: TASK-BWP8K5
---

## Description

- Part of removing contexts (`TASK-262`), split from `TASK-10185`. After `TASK-10185`, a repository has one configured context, `tasks`, in `chitty/tasks/`; every `[contexts.*]` setting except the selected prefix and old prefixes is ignored, so `random_ids` and a context's own `review` do nothing. The docs still describe several contexts, random IDs and the `backlog` context.
- Rewrite these to match: `docs/plan/config.md`, `docs/plan/layout.md`, `docs/plan/ids.md` (random IDs and the `backlog` context), `docs/plan/principles.md` (the `random_ids` sentence), `docs/plan/cli.md` (the random-ID words in the `renumber` part) and the `random_ids` paragraph in `README.md`. Say that tickets in other `chitty/` directories, such as `HUMAN-` and `BACKLOG-` tickets, keep their IDs and can be shown, listed, edited and archived, but `chitty next` and `chitty run` never select them.
- Keep each change short: delete what is no longer true rather than adding history. Git keeps the history.
- Out of scope: `chitty move`, which `TASK-10183` removes along with its docs, and `src/chitty/guide.md` and `src/chitty/roles/`.

## History

- 2026-12-06T00:51:40Z plan-loop → planning
- 2026-12-06T01:01:11Z plan-loop planning → to-approve
- 2026-12-06T09:48:34Z witty-silver-jay: renumbered from TASK-BWP8K5
- 2026-12-06T13:16:32Z human: changed owner
- 2026-12-06T13:16:32Z human to-approve → todo
