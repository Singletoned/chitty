---
title: Let `chitty add`/`chitty edit` set a task's `parent`
status: backlog
created: 2026-12-02
---

## Description

The Chitty guide block in AGENTS.md says 'Use a task's optional parent field to group flat task IDs under one goal' and also says not to hand-edit task files. But neither `chitty add` nor `chitty edit` has a `--parent` option (`chitty edit X --parent Y` fails with 'No such option'), so agents can't follow the guidance. Seen in spend-model on 2026-11-30 while grouping four tasks under TASK-WP7WRM. Add `--parent ID` to both commands, validating that the parent exists.

## Notes

### 2026-12-02T15:48:23Z kind-ebony-gannet

Suggestion origin: spend-model

## History

- 2026-12-02T15:48:23Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:23Z kind-ebony-gannet: changed notes
