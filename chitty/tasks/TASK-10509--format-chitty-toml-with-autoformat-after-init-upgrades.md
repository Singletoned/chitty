---
title: Format chitty.toml with autoformat after init upgrades
status: backlog
priority: low
created: 2026-12-16
moved_from: TASK-F95NPV
---

## Description

In echonomicon, chitty.toml (last written by 'chitty init' upgrade commits) uses aligned inline comments and single-space '#' that taidy 0.1.3's TOML formatter rewrites. Every fresh worktree's 'mate format' / 'mate check' then dirtied chitty.toml, which ticket workers are forbidden to edit (two inbox suggestions on 2026-12-14). Fixed once in echonomicon by committing taidy's output, but the next 'chitty init' upgrade will likely reintroduce it. Suggest: when the project configures 'autoformat', run it on chitty.toml (and any other file init writes) before committing setup changes.

## Notes

### 2026-12-16T20:55:02Z golden-white-urchin

Suggestion origin: echonomicon

### 2026-12-16T20:59:38Z golden-white-urchin

Triage: `TASK-10448` (done) made `chitty init` write comments on their own lines; check whether an upgrade still leaves old aligned comments before building this.

## History

- 2026-12-16T20:55:01Z golden-white-urchin → backlog
- 2026-12-16T20:55:02Z golden-white-urchin: changed notes
- 2026-12-16T20:59:38Z golden-white-urchin: changed priority, notes
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-F95NPV
