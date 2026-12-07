---
title: 'Docs: one `tasks` context, no random IDs'
status: done
labels:
  - epic:TASK-262
difficulty: low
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

## Plan

Update docs/plan/config.md, layout.md, ids.md, cli.md, and README.md to document the single tasks context, ignored legacy [contexts.\*] settings, and read/edit/archive-only handling of tickets in other chitty/ directories; note that random_ids text in principles.md and README.md was already removed.

## Notes

### 2026-12-06T22:04:10Z youthful-umber-vole

Decided: docs/plan/principles.md -> left unchanged, because it no longer contained any random_ids or backlog-context sentence.

### 2026-12-07T09:19:03Z open-white-jay

Reviewed: The requested docs describe the single tasks context and legacy ticket handling; the principles wording was already absent. Inspected the complete diff and ran `make check` successfully. No numbered acceptance criteria or test requirements.

## Summary

Updated docs/plan/config.md, layout.md, ids.md, cli.md, and README.md to document the single tasks context, ignored legacy [contexts.\*] settings, and read/edit/archive-only handling for tickets in other chitty/ directories.

## History

- 2026-12-06T00:51:40Z plan-loop → planning
- 2026-12-06T01:01:11Z plan-loop planning → to-approve
- 2026-12-06T09:48:34Z witty-silver-jay: renumbered from TASK-BWP8K5
- 2026-12-06T13:16:32Z human: changed owner
- 2026-12-06T13:16:32Z human to-approve → todo
- 2026-12-06T21:59:56Z youthful-umber-vole: changed owner
- 2026-12-06T21:59:56Z youthful-umber-vole todo → doing
- 2026-12-06T22:00:36Z youthful-umber-vole: wrote the plan
- 2026-12-06T22:04:10Z youthful-umber-vole: changed owner, notes, summary
- 2026-12-06T22:04:10Z youthful-umber-vole doing → review
- 2026-12-07T08:48:07Z human: changed labels
- 2026-12-07T09:19:03Z open-white-jay: changed notes
- 2026-12-07T09:19:03Z open-white-jay review → done
