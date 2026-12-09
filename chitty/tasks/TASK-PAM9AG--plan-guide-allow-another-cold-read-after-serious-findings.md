---
title: 'Plan guide: allow another cold read after serious findings'
status: dropped
created: 2026-12-09
provisional: true
---

## Description

`chitty guide plan` says: "Cap cold reads at **1–2 rounds**: stop after one if it finds no blockers; re-read only after substantive edits. If round two still finds serious problems, simplify, narrow, or split."

In taidy on 2026-12-07/08, round two of `TASK-40` found three real blockers (a test oracle that matched non-span text, cross-line spans, unspecified fences). I fixed them and landed the ticket without another read, citing the cap. The maintainer corrected this: if a round has significant findings, fixing them is worth another read. Their global rule is only "run a second only after fixing what the first one found". A later question from the maintainer then exposed another gap (several spans on one line), which a third read was needed to check.

Suggested wording: "Stop when a round finds no blockers. After a round with blockers, fix them and read again. If rounds keep finding serious problems, simplify, narrow, or split the ticket instead of patching it."

## Notes

### 2026-12-09T21:08:21Z quick-white-gannet

Suggestion origin: taidy

## Summary

Already done: the plan guide now says there is no fixed limit on cold reads.

## History

- 2026-12-09T21:08:21Z quick-white-gannet → backlog
- 2026-12-09T21:08:21Z quick-white-gannet: changed notes
- 2026-12-09T21:18:10Z quick-white-gannet: changed summary
- 2026-12-09T21:18:10Z quick-white-gannet backlog → dropped
