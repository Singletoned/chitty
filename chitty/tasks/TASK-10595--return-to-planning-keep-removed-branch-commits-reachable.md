---
title: 'Return to planning: keep removed branch commits reachable'
status: planning
labels:
  - bug
priority: medium
created: 2026-12-21
moved_from: TASK-VT4BHV
---

## Description

`_return_to_planning` in `src/chitty/run.py` force-deletes the ticket branch and writes a note saying "Earlier work, oldest first (git cherry-pick if useful)" with commit SHAs. Those commits then have no ref and no reflog: for TASK-10501, `git for-each-ref --contains cd1302172` and `git reflog --all | grep cd13021` both find nothing. `git gc` prunes unreachable objects after `gc.pruneExpire` (two weeks by default), so the promised cherry-pick can silently stop working. TASK-10501 now tells its next worker to cherry-pick `cd1302172`. Suggest keeping a ref (for example under `refs/chitty/returned/<id>`) when the branch is removed, and naming it in the note.

## Notes

### 2026-12-21T20:41:53Z quick-zinc-ibis

Suggestion origin: chitty

## History

- 2026-12-21T20:41:53Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:53Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:41Z quick-zinc-ibis: changed labels, priority
- 2026-12-21T20:47:41Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-VT4BHV
- 2026-12-21T21:49:24Z plan-loop to-plan → planning
