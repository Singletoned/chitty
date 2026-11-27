---
title: Task rendering rejects valid single-line control characters
status: planning
created: 2026-11-27
---

## Description

Hypothesis found new_task rejects owner strings containing DEL or NEL, although single-line validation accepts them: DEL produces invalid YAML and NEL splits the rendered frontmatter. Escape these characters when rendering and add regression tests.

## Notes

Suggestion origin: chitty

## History

- 2026-11-27T08:49:10Z mellow-amber-wren → backlog
- 2026-11-27T08:49:11Z mellow-amber-wren: changed notes
- 2026-11-27T10:37:09Z eager-bronze-dormouse backlog → planning
