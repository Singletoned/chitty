---
title: Design doc still calls cold-read jobs equal
status: dropped
created: 2026-12-16
provisional: true
---

## Description

TASK-10480 changed src/chitty/roles/cold-read.md: finding blockers is now the main job, simplifying is secondary, and the report opens with a blockers/clean verdict. docs/plan/pipeline-and-feedback.md:101 still says the reader has 'two equal jobs'. Update that paragraph to match the guide (main job blockers, secondary simplifications, first-line verdict).

## Notes

### 2026-12-16T20:54:46Z golden-white-urchin

Suggestion origin: chitty

## Summary

Too small for a ticket: fixed directly in `docs/plan/pipeline-and-feedback.md` (commit 7cbd51e4a).

## History

- 2026-12-16T20:54:44Z golden-white-urchin → backlog
- 2026-12-16T20:54:46Z golden-white-urchin: changed notes
- 2026-12-16T20:58:29Z golden-white-urchin: changed summary
- 2026-12-16T20:58:29Z golden-white-urchin backlog → dropped
