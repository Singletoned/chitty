---
title: Prompt for a retro after a batch of landed tickets, not on a timer
status: dropped
labels:
  - epic:TASK-10151
created: 2026-12-02
---

## Description

In circuitry the human wants retros to follow the amount of work done, not the calendar: "If I didn't do any work on the site for a fortnight, I wouldn't hold a retro." Retros look at what the automation dismissed (circuitry writes a review page of skipped sites and their reasons) and at runner errors, then turn patterns into fixes.

Chitty already knows when tickets reach `done`, so it is the natural place for the trigger:

- Record when the last retro happened (for example `chitty retro --done`, stored in `chitty.toml` or a small state file in `chitty/`).
- Once N tickets have reached `done` since then (N set per project in `chitty.toml`), `chitty list` and `chitty run` print one line saying a retro is due, with the count.
- Optional: `chitty guide retro` with a short checklist: runner errors and their causes, tickets that bounced to `to-plan`, review failures, and project-specific inputs named in config (for circuitry, `tmp/review.md`).

No timer: with no work done, no retro is ever due.

## Notes

### 2026-12-02T15:48:12Z kind-ebony-gannet

Suggestion origin: circuitry

## Summary

Dropped by the person: retros are something they declare now and then, not something Chitty triggers.

## History

- 2026-12-02T15:48:11Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:12Z kind-ebony-gannet: changed notes
- 2026-12-02T15:51:19Z kind-ebony-gannet: changed labels
- 2026-12-02T18:10:19Z kind-ebony-gannet: changed summary
- 2026-12-02T18:10:19Z kind-ebony-gannet backlog → dropped
