---
title: 'Public face: add the sprint check to release'
status: done
labels:
  - epic:public-face
depends_on:
  - TASK-10533
created: 2026-12-17
moved_from: TASK-JGZBVQ
---

## Description

Context: Ed promotes this repository on his CV, so its GitHub page is what recruiters and hiring engineers see. It needs to look like a solid, maintained open-source project. Found in a review of github.com/singletoned on 2026-12-17. A standard public-project checklist is being written in chitty; follow it once it exists.

Ed wants each project to have an end-of-sprint session (possibly part of the release cycle) checking that the public face is current: main pushed, CI green, About box, badges, README, changelog/GitHub Release, PyPI metadata, tidy top level. Add this step to the project's release or sprint process, using the shared checklist chitty is writing when it lands.

## Notes

### 2026-12-17T20:20:48Z able-zinc-jay

Suggestion origin: /Users/singletoned/src/singletoned/cv

## Summary

Done on hotfix/public-face: make release runs scripts/public_check.py last and fails loudly if the public face is not presentable.

## History

- 2026-12-17T20:20:48Z able-zinc-jay → backlog
- 2026-12-17T20:20:48Z able-zinc-jay: changed notes
- 2026-12-17T20:22:43Z able-zinc-jay: changed labels
- 2026-12-17T20:22:53Z able-zinc-jay: changed title, dependencies
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-JGZBVQ
- 2026-12-17T20:54:04Z human: changed summary
- 2026-12-17T20:54:04Z human backlog → done
