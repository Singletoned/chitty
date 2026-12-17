---
title: GitHub Releases and a CHANGELOG
status: done
labels:
  - epic:public-face
created: 2026-12-17
moved_from: TASK-SNCFJS
---

## Description

Context: Ed promotes this repository on his CV, so its GitHub page is what recruiters and hiring engineers see. It needs to look like a solid, maintained open-source project. Found in a review of github.com/singletoned on 2026-12-17. A standard public-project checklist is being written in chitty; follow it once it exists.

Check and release workflows are green, but there are no GitHub Releases and no CHANGELOG. Have the release workflow create a GitHub Release with notes for each tag, and keep a CHANGELOG.md.

## Notes

### 2026-12-17T20:21:01Z able-zinc-jay

Suggestion origin: /Users/singletoned/src/singletoned/cv

## Summary

Done on hotfix/public-face: make release writes CHANGELOG.md from Task trailers (src/chitty_dev/release_notes.py); the release workflow creates each tag's GitHub Release. Releases were created for all 38 existing tags.

## History

- 2026-12-17T20:21:00Z able-zinc-jay → backlog
- 2026-12-17T20:21:01Z able-zinc-jay: changed notes
- 2026-12-17T20:22:46Z able-zinc-jay: changed labels
- 2026-12-17T20:22:56Z able-zinc-jay: changed title
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-SNCFJS
- 2026-12-17T20:53:56Z human: changed summary
- 2026-12-17T20:53:56Z human backlog → done
