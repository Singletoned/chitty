---
title: Landing renames planning records of renumbered tickets
status: done
created: 2026-12-07
moved_from: TASK-NW39T6
---

## Description

The plan loop writes one record per ticket to `<git common dir>/chitty/plan/<ID>.yaml` (`plan_directory` in `src/chitty/planning.py`). A plan session often splits off tickets, which get provisional IDs, and writes their records under those IDs. `chitty land` (`land` in `src/chitty/land.py`) then renumbers them with `repo.renumber_provisional()`, but the records keep the old file name and `id`. `chitty serve` and the loop look records up by ticket ID, so the person never sees a `to-approve` ticket's record.

Change:

- Add two functions to `src/chitty/planning.py`. `mapping` maps old ID to new ID (strings), as renumbering produces it: new IDs are unique and no new ID is also an old ID.
  - `check_record_targets(directory, mapping)` raises `ChittyError` naming both paths if any old ID has a `<old>.yaml` and its `<new>.yaml` already exists. Old IDs with no record are ignored.
  - `rename_records(directory, mapping)` calls `check_record_targets` and reads every record to move (so bad YAML fails before any change), then for each old ID with a `<old>.yaml`, writes `<new>.yaml` with the same data and `id` set to the new ID, and deletes `<old>.yaml`. Write with `yaml.safe_dump(record, allow_unicode=True, sort_keys=False)`, as `src/chitty/page.py` already does.
- In `land`, build `mapping` from the `ProvisionalRenumbering` result: each change's `change.task.task.frontmatter.moved_from` to `str(change.task.id)`, as `cli.py` `renumber` reports them. Call `check_record_targets(plan_directory(main_root), mapping)` straight after `renumber_provisional`, so a collision refuses the landing and the existing reset undoes it. Set `landed = True` straight after `git.fast_forward`, then call `rename_records` with the same arguments, so a later failure raises loudly without resetting the landed branch; the person renames the record by hand.

Out of scope:

- Rewriting ticket IDs inside other records' free text (`changes` and so on).
- The runner's landing (`_renumber_and_fast_forward` in `src/chitty/run.py`) and `chitty renumber`: only plan sessions write records, and they land with `chitty land`.
- `.lock` files in the plan directory.

## Acceptance Criteria

- [x] New property test `tests/test_planning.py::test_rename_records` (Hypothesis): for a generated plan directory (some `<ID>.yaml` records, some `.lock` files) and a generated mapping meeting the contract above, with no `<new>.yaml` present for a mapped record, after `rename_records` every mapped record is at `<new>.yaml` with the same data except `id`, which is the new ID; no `<old>.yaml` remains for mapped IDs; every other file is byte-for-byte unchanged; the file count is unchanged. When a mapped record's `<new>.yaml` already exists (generate this alongside other movable records), it raises `ChittyError` and no file changes.
- [x] New test `tests/test_land.py::test_land_renames_planning_record`: a `plan/` branch adds provisional `TASK-ABCDEF` and the plan directory holds `TASK-ABCDEF.yaml` with `id: TASK-ABCDEF`; after `land`, the record is at `<final ID>.yaml` with `id` set to the final ID, and `TASK-ABCDEF.yaml` is gone. With a record already at the final ID's file name (the ID the success case assigns in the same fixture), `land` raises `ChittyError`, `main` does not move and both record files are unchanged.
- [x] `make check` passes.

## Plan

Add generated record migration and landing collision tests, verify they fail, then implement preflight collision checks and post-fast-forward record migration. Run formatting, checks and tests before handoff.

## Notes

### 2026-12-07T21:40:20Z kind-ochre-toad

Suggestion origin: chitty

### 2026-12-09T09:32:10Z vivid-quartz-stoat

Before the fix, the new migration tests failed because rename_records did not exist and landing left the final record missing. All three pass after the fix.

### 2026-12-09T10:07:48Z eager-pearl-falcon

Reviewed: Planning records migrate after landing, with collision preflight.
1: pass - test_rename_records passes; on the merge base with branch tests and PYTHONPATH set to base/src, pytest fails with AttributeError for missing rename_records.
2: pass - test_land_renames_planning_record passes; on the merge base the same test fails with FileNotFoundError for the final record.
3: pass - make check reports all checks passed and zero pyright errors.

## Summary

Landing preflights record collisions and renames planning records after fast-forward; malformed YAML is read before any migration. Generated and landing tests cover preservation, collisions and failure behavior. make check and make test passed.

## History

- 2026-12-07T21:40:20Z kind-ochre-toad → backlog
- 2026-12-07T21:40:20Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-NW39T6
- 2026-12-07T22:20:59Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:15:53Z plan-loop: changed owner
- 2026-12-07T23:15:53Z plan-loop to-plan → planning
- 2026-12-07T23:16:11Z plan-loop: changed owner
- 2026-12-07T23:16:11Z plan-loop planning → to-plan
- 2026-12-07T23:25:51Z plan-loop: changed owner
- 2026-12-07T23:25:51Z plan-loop to-plan → planning
- 2026-12-07T23:27:15Z plan-loop: changed title, description, acceptance criteria
- 2026-12-07T23:27:26Z plan-loop planning → cold-read
- 2026-12-07T23:27:55Z plan-loop: cold read
- 2026-12-07T23:27:59Z plan-loop cold-read → planning
- 2026-12-07T23:28:19Z plan-loop: changed description, acceptance criteria
- 2026-12-07T23:28:34Z plan-loop: changed description, acceptance criteria
- 2026-12-07T23:28:42Z plan-loop planning → cold-read
- 2026-12-07T23:29:06Z plan-loop: cold read
- 2026-12-07T23:29:09Z plan-loop cold-read → planning
- 2026-12-07T23:29:22Z plan-loop: changed description, acceptance criteria
- 2026-12-07T23:29:34Z plan-loop planning → to-approve
- 2026-12-09T08:28:06Z human: changed owner
- 2026-12-09T08:28:06Z human to-approve → todo
- 2026-12-09T09:28:28Z vivid-quartz-stoat todo → doing
- 2026-12-09T09:30:51Z vivid-quartz-stoat: ran work with agent_command
- 2026-12-09T09:31:06Z vivid-quartz-stoat: wrote the plan
- 2026-12-09T09:32:10Z vivid-quartz-stoat: changed notes
- 2026-12-09T09:48:41Z vivid-quartz-stoat: changed summary
- 2026-12-09T10:03:17Z vivid-quartz-stoat: changed owner
- 2026-12-09T10:03:17Z vivid-quartz-stoat doing → review
- 2026-12-09T10:06:42Z eager-pearl-falcon: ran review with agent_command
- 2026-12-09T10:07:48Z eager-pearl-falcon: changed notes; ticked acceptance criteria
- 2026-12-09T10:07:48Z eager-pearl-falcon review → done
