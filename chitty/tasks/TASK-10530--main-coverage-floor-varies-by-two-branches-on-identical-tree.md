---
title: Main coverage floor varies by two branches on identical trees
status: dropped
labels:
  - bug
  - epic:TASK-10152
priority: high
created: 2026-12-17
moved_from: TASK-P8WRQ5
---

## Description

On 2026-12-17, the runner stopped before working on `TASK-10510`: all 2,064 tests and 767 subtests passed, but `make test` rejected 93.43991970174936% against 93.45425867507886%. The failing test tree (`f2a59330d55d0614b2bba8357739d5ee8fb4b962`) and `main` at the stop have the same `src` and `tests` hashes. Both reports cover 9,397 of 9,956 statements; the failing run covers 3,636 of 3,992 branches versus 3,638 in the saved baseline. This differs from the statement variation fixed in `TASK-10505`; which branch arcs vary and why is not yet known.

Compare full coverage reports from the same source and test trees to identify the varying arcs, then make their exercise deterministic. Keep the strict floor and saved baseline intact. `TASK-10522` tracks better diagnostics, not this coverage variation.

Evidence: failing report `.worktrees/task-10510/tmp/coverage.json` (may be overwritten), runner log `.git/chitty/run/TASK-10510-20261217175226144786Z.log`, and totals record `.git/chitty/coverage/1da2c65655ffeb929150fc6fc1edffc8ac53de54-3b7e3e413dfb3964acdb5c5c20c8ffa3164b1058.json`.

## Acceptance Criteria

- [ ] A regression test exercises the identified branches deterministically, and repeated full checks on the same source and test trees pass against the existing floor.

## Notes

### 2026-12-17T19:45:00Z friendly-dusky-badger

Recurred on 2026-12-17 at 19:06 UTC before `TASK-10510` started. All 2,064 tests and 767 subtests passed, but the floor rejected 93.43991970174936% against 93.45425867507886%, the same values as the earlier stop. Sump occurrence `cc756784b2db4cd28fcf649a5130dca8` (release `927d2752e6c5ddefe7d9d180b0d2ded861c36c21`); saved run log `.git/chitty/run/TASK-10510-20261217190345925095Z.log`. `TASK-10531` tracks runner recovery separately.

### 2026-12-17T19:52:42Z nimble-pearl-newt

Confirmed the 19:49 UTC Sump occurrence `633cb087e7184f9297a3c443af82e503` is the pre-hotfix run described in the summary. It stopped before `TASK-10532` started at release `3cc04cd23`: all 2,064 tests and 767 subtests passed, but coverage was again 93.43991970174936% against 93.45425867507886%. The saved log is `.git/chitty/run/TASK-10532-20261217194516952794Z.log`. This is not a recurrence after the fix `c38d91f8e`.

## Summary

Already fixed on main by the hotfix 'Cover worktree lookup past a detached worktree deterministically' (c38d91f8e): a new test in tests/test_git.py always covers the two worktree_for_branch branches that only a racy test reached. The 19:45 failure ran before that fix landed at 19:50.

## History

- 2026-12-17T19:03:31Z intrepid-russet-heron → backlog
- 2026-12-17T19:03:34Z intrepid-russet-heron: renumbered from TASK-P8WRQ5
- 2026-12-17T19:45:00Z friendly-dusky-badger: changed notes
- 2026-12-17T19:51:50Z friendly-indigo-yellowhammer: changed summary
- 2026-12-17T19:51:50Z friendly-indigo-yellowhammer backlog → dropped
- 2026-12-17T19:52:42Z nimble-pearl-newt: changed notes
