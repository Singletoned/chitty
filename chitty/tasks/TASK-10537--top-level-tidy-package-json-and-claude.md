---
title: 'Top level: tidy package.json and .claude/'
status: backlog
labels:
  - epic:public-face
created: 2026-12-17
moved_from: TASK-DS8QS4
---

## Description

Context: Ed promotes this repository on his CV, so its GitHub page is what recruiters and hiring engineers see. It needs to look like a solid, maintained open-source project. Found in a review of github.com/singletoned on 2026-12-17. A standard public-project checklist is being written in chitty; follow it once it exists.

Root holds package.json/package-lock.json (they only pin prettier for round-trip tests), which confuses readers of a Python project, and a tracked .claude/. Move the prettier pin under tests/ or explain it in the README; decide whether .claude/ belongs in the repo. Keeping AGENTS.md and chitty/ is good: say in the README that chitty tracks its own work with chitty.

## Notes

### 2026-12-17T20:20:53Z able-zinc-jay

Suggestion origin: /Users/singletoned/src/singletoned/cv

## History

- 2026-12-17T20:20:53Z able-zinc-jay → backlog
- 2026-12-17T20:20:53Z able-zinc-jay: changed notes
- 2026-12-17T20:22:51Z able-zinc-jay: changed labels
- 2026-12-17T20:23:01Z able-zinc-jay: changed title
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-DS8QS4
