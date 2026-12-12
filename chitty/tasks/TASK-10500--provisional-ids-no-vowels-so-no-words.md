---
title: 'Provisional IDs: no vowels, so no words'
status: planning
labels:
  - owner:plan-loop
priority: medium
created: 2026-12-12
moved_from: TASK-N9W9W5
---

## Description

Provisional ticket IDs can spell words. circuitry got `CIRCUIT-GAYSEX` on 2026-12-12. The suffix is drawn by `provisional_suffix` in `src/chitty/ids.py` from `PROVISIONAL_LETTERS` (`ABCDEFGHJKMNPQRSTVWXYZ`, which already leaves out `I`, `L`, `O` and `U`) and `PROVISIONAL_DIGITS`.

Change: also leave out `A`, `E` and `Y`, so no suffix has a vowel and real words cannot appear. Parsing still accepts any letters, so existing IDs keep working.

Out of scope: lists of banned words, and changing IDs already given out.

## Notes

### 2026-12-12T21:48:25Z golden-jade-jay

Suggestion origin: circuitry

## History

- 2026-12-12T21:48:24Z golden-jade-jay → backlog
- 2026-12-12T21:48:25Z golden-jade-jay: changed notes
- 2026-12-12T21:50:20Z golden-jade-jay: changed title, priority, description
- 2026-12-12T21:50:20Z golden-jade-jay backlog → to-plan
- 2026-12-12T21:50:57Z golden-jade-jay: renumbered from TASK-N9W9W5
- 2026-12-12T23:09:36Z plan-loop: changed owner
- 2026-12-12T23:09:36Z plan-loop to-plan → planning
