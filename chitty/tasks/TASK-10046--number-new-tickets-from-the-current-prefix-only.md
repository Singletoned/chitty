---
title: Number new tickets from the current prefix only
status: done
labels:
  - epic:TASK-10053
created: 2026-11-26
moved_from: TASK-GNSWY6
---

## Description

### Why

Part of TASK-10053: after a person changes a context's `prefix` (TASK-10048), new tickets should start again at 1. Today `Repo._used_numbers` (`src/chitty/store.py`) collects the number of every file in the context whatever its prefix (`_files` scans with `allow_any_prefix=True`), so `ids.next_number` continues after the old tickets.

### Change

In `_used_numbers`, count only files whose ID prefix is the context's current `prefix`, as `_deleted_numbers` and the provisional branch of `new_id` already do. The renumbering `used` map is built from `_used_numbers`, so it follows. Mentions of old-prefix IDs never affect the new prefix's numbers, since they have another prefix.

### Out of scope

Reading old-prefix tickets (sibling ticket). The filter applies to random-ID contexts too, which is correct: a random ID collides only on its full prefix and number.

## Acceptance Criteria

- [x] In `tests/test_old_prefixes.py` (create it or add to it; no Git is needed), with tickets `TASK-1` to `TASK-3` and the `tasks` context then changed in `chitty.toml` to `prefix = "TK"` (no `old_prefixes` needed): `chitty add New -d Text.` creates `TK-1`, and a second add creates `TK-2`. Fails without the change (today `TK-4`).
- [x] In `tests/test_renumber_provisional.py`, outside Git with the same setup and one provisional ticket file `TK-AAAAAA--alpha.md` (`provisional: true`, as `TestRenumberOutsideGit.setUp` writes `TASK-AAAAAA`), bare `chitty renumber` gives it `TK-1`. Fails without the change. Regression tests: the existing numbering and renumbering tests pass. `make check` passes.

## Plan

Add CLI regressions for allocation and provisional renumbering after a prefix change, verify both fail, then filter used file numbers by the current prefix and run formatting and checks.

## Notes

Before the fix, both new CLI regression tests failed: allocation and provisional renumbering each produced TK-4 instead of TK-1.

Reviewed: Verified the full diff and both criteria.
1: pass - make check passes; running tests/test_old_prefixes.py::TestOldPrefixes::test_new_tickets_start_at_one_after_prefix_change against merge-base code with the branch tests and PYTHONPATH pointing at its src fails with TK-4 instead of TK-1.
2: pass - make check passes, including existing numbering and renumbering tests; running tests/test_renumber_provisional.py::TestCliProvisionalRenumbering::test_outside_git_after_prefix_change against merge-base code with the branch tests and PYTHONPATH pointing at its src fails with TK-4 instead of TK-1.

## Summary

Number allocation and provisional renumbering now ignore files with old prefixes. Both CLI regressions failed with TK-4 before the fix and pass afterward; make check passed.

## History

- 2026-11-26T17:52:22Z calm-ochre-quail → cold-read
- 2026-11-26T17:54:10Z calm-ochre-quail: changed dependencies, description, acceptance criteria
- 2026-11-26T17:54:10Z calm-ochre-quail cold-read → todo
- 2026-11-26T20:30:10Z intrepid-russet-falcon: renumbered from TASK-GNSWY6
- 2026-11-27T00:34:16Z jolly-white-puffin todo → doing
- 2026-11-27T00:37:32Z jolly-white-puffin: wrote the plan
- 2026-11-27T00:37:56Z jolly-white-puffin: changed notes
- 2026-11-27T00:41:36Z jolly-white-puffin: changed summary; ticked acceptance criteria
- 2026-11-27T00:44:46Z jolly-white-puffin doing → review
- 2026-11-27T00:53:14Z sunny-ginger-ibis: changed notes
- 2026-11-27T00:53:14Z sunny-ginger-ibis review → done
