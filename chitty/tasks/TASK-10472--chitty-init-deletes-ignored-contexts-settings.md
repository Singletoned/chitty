---
title: '`chitty init` deletes ignored `[contexts.*]` settings'
status: done
labels:
  - needs-minor
priority: medium
created: 2026-12-11
moved_from: TASK-GRB9Y6
---

## Description

Since contexts were removed, every `[contexts.*]` key except the default context's `prefix`/`old_prefixes` (when there is no top-level `prefix`) is ignored, and whole-repository `chitty check` warns about them (`ignored_context_keys` in `src/chitty/config.py`). Each repository then needs a hand edit; this repository needed three rounds of check-and-delete on 2026-12-11. `chitty init` is the upgrade path and already rewrites the configuration, so it should delete them.

Change: in `upgrade_config` (`src/chitty/store.py`), after the top-level `prefix` is added, delete every key `ignored_context_keys` reports for the resulting settings, then every `[contexts.*]` table left empty, keeping comments and other tables unchanged. `chitty init` prints one line per deleted key, `removed contexts.human.review (ignored since contexts were removed)`, after its usual output. The removal is part of init's usual setup changes and commit policy. The check warning stays, for keys added by hand later. Update the existing upgrade properties in `tests/test_config_upgrade.py`, which assert that `contexts` and every old setting survive: they must instead assert that no ignored context key remains, the effective `prefix` and `old_prefixes` are unchanged, every other setting survives, and upgrading twice gives the same text.

## Acceptance Criteria

- [x] `tests/test_config_upgrade.py::test_init_deletes_ignored_context_keys`: a configuration with top-level `prefix = "TASK"`, `[contexts.tasks]` with `prefix`, `[contexts.human]` with `prefix` and `review = false`, `[contexts.backlog]` with `prefix` and `random_ids = true`, and a following `[agent_commands]` table with a comment: after `chitty init`, no `[contexts.*]` table remains, `[agent_commands]` and its comment are unchanged, one `removed contexts.<table>.<key> ...` line is printed per deleted key, and whole-repository `chitty check` reports no ignored keys.
- [x] `tests/test_config_upgrade.py::test_init_keeps_default_context_prefix`: a configuration with no top-level `prefix` whose default context sets `prefix = "NEW"` and `old_prefixes = ["OLD"]` gets top-level `prefix = "NEW"` and `old_prefixes = ["OLD"]` and loses the context table; existing tickets `NEW-1` and `OLD-1` still resolve.
- [x] `tests/test_config_upgrade.py::test_upgrade_moves_prefix_to_top_level` and `tests/test_config_upgrade.py::test_upgrade_keeps_old_config` pass with the updated assertions described above.

## Plan

Add a failing regression for interleaved pyproject tables, then remove context tables safely while preserving unrelated tables; run formatting, checks and tests.

## Notes

### 2026-12-12T10:59:59Z open-jade-marten

Both new init regression tests failed before the fix: ignored context tables remained, including the default prefix table.

### 2026-12-12T11:11:34Z open-jade-marten

Decided: comments attached to removed context tables and keys -> retain them as standalone comments at the start of the configuration, because their TOML entries no longer exist. Full test run initially found six fixture assumptions about retained context tables; updated those fixtures and the affected tests pass.

### 2026-12-12T11:21:06Z quick-quartz-falcon

Review failed (work): Upgrade does not remove all empty context tables and moves comments belonging to the following table.
1: pass - `.venv/bin/pytest -q tests/test_config_upgrade.py` passed; on the merge base with the branch tests and `PYTHONPATH="$D/src:$D"`, this test failed because context tables remained.
2: pass - same branch test run passed; on the merge base the test failed because `contexts.tasks` remained after copying both prefixes.
3: pass - both updated properties passed on the branch and failed on the merge base because `ignored_context_keys` still returned prefixes. `make check` passed.
defect: fail - Calling `upgrade_config` with `format = 1`, `prefix = "TASK"`, `autocommit = false`, and an empty `[contexts.empty]` followed by `[agent_commands]` leaves `[contexts.empty]` in the output. Remove every empty context table, including those initially empty, as the description requires.
defect: fail - Calling `upgrade_config` with `[contexts.tasks]`, `prefix = "TASK"`, then `# agent settings` immediately before `[agent_commands]` moves `# agent settings` to the start of the file, away from the table it describes. Preserve comments for other tables in place and add coverage for both cases.

### 2026-12-12T11:24:55Z youthful-coral-urchin

Both new regression tests failed before the fix: an empty context table remained, and the comment preceding agent_commands moved to the beginning of the file.

### 2026-12-12T11:29:36Z youthful-coral-urchin

Full test run exposed a layout expectation that placed a trailing comment away from the following table; updating it to reflect the required comment preservation.

### 2026-12-12T11:41:15Z honest-white-dormouse

Review failed (work): Valid interleaved pyproject tables crash the upgrade.
1: pass - `.venv/bin/pytest -q tests/test_config_upgrade.py` passed; applying the branch test file on merge base dca961f and running it with `PYTHONPATH` failed because context tables remained.
2: pass - the same branch test passed; on the merge base it failed because `contexts.tasks` remained.
3: pass - both updated properties passed; on the merge base both failed because ignored prefixes remained. `make check` and `make test` passed (1974 tests).
The previous review's empty-table and following-comment examples now pass.
defect: fail - `upgrade_config` raises `IndexError: list index out of range` at `del contexts[name]` for valid interleaved TOML. Reproduced using `.venv/bin/python` with `load_repo_config` and `upgrade_config` on a `pyproject.toml` containing `[tool.chitty]` with `format = 1`, `prefix = "TASK"`, `autocommit = false`, then `[tool.chitty.contexts.tasks]` with `prefix = "TASK"`, `[tool.other]` with `a = 1`, and `[tool.chitty.contexts.human]` with `prefix = "HUMAN"`. Remove both context tables without crashing or altering the other table; add coverage.

### 2026-12-12T11:45:16Z kind-ebony-ibis

Interleaved pyproject regression failed before the fix with IndexError in tomlkit OutOfOrderTableProxy deletion, as reported by review.

### 2026-12-12T11:57:58Z youthful-umber-toad

Review failed (work): Interleaved context tables still move comments belonging to unrelated tables; the 11:21 review's following-table comment finding is not fully resolved.
1: pass - `.venv/bin/pytest -q tests/test_config_upgrade.py` passed; the test failed on the merge base with branch tests because context tables remained.
2: pass - the same test run passed; on the merge base the default context table remained.
3: pass - both updated properties passed; on the merge base both failed because ignored prefix keys remained. `make check` and `make test` passed (1975 tests).
defect: fail - Running `upgrade_config` on `format = 1`, `prefix = "TASK"`, `autocommit = false`, `[contexts.tasks]`, `prefix = "TASK"`, `# other settings`, `[other]`, `x = 1`, `[contexts.human]`, `prefix = "HUMAN"` moves `# other settings` to the start of the file instead of leaving it immediately before `[other]`. Reproduced with `.venv/bin/python` using `load_repo_config` and `upgrade_config` on a temporary `chitty.toml`. Preserve following-table comments for every removed context table, not just the final one, and add coverage.

Escalated to human review: failed review 3 times. A human should decide how to proceed, then unblock it.

### 2026-12-12T21:38:21Z golden-jade-jay

Decided by the person: accept as is. Only about five repositories use Chitty, so a comment that moves in an unusual interleaved layout is fixed by hand, not by another review round. The three acceptance criteria passed in every review.

### 2026-12-12T21:53:15Z lively-ochre-otter

Reviewed: Accepted the person's explicit decision to tolerate the comment relocation documented in the 11:57 review. `make check` and `make test` passed (1999 tests).
1: pass - `make test` passed; branch test applied to the merge base failed because context tables remained.
2: pass - `make test` passed; branch test on the merge base failed because the default context table remained.
3: pass - both properties passed in `make test`; on the merge base both failed on remaining ignored context keys.

## Summary

Failed review 3 times: Review failed (work): Interleaved context tables still move comments belonging to unrelated tables; the 11:21 review's following-table comment finding is not fully resolved.

## History

- 2026-12-11T23:47:24Z youthful-russet-wren → planning
- 2026-12-11T23:49:41Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:50:02Z youthful-russet-wren: cold read
- 2026-12-11T23:50:03Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:51:50Z youthful-russet-wren: changed description
- 2026-12-11T23:51:56Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T23:52:03Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T23:52:12Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T23:54:32Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:55:01Z youthful-russet-wren: cold read
- 2026-12-11T23:55:03Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:57:06Z youthful-russet-wren planning → todo
- 2026-12-12T00:02:21Z youthful-russet-wren: renumbered from TASK-GRB9Y6
- 2026-12-12T10:56:27Z open-jade-marten todo → doing
- 2026-12-12T10:58:42Z open-jade-marten: ran work with agent_command
- 2026-12-12T10:59:06Z open-jade-marten: wrote the plan
- 2026-12-12T10:59:59Z open-jade-marten: changed notes
- 2026-12-12T11:11:34Z open-jade-marten: changed notes
- 2026-12-12T11:13:59Z open-jade-marten: changed summary
- 2026-12-12T11:16:07Z open-jade-marten: changed owner
- 2026-12-12T11:16:07Z open-jade-marten doing → review
- 2026-12-12T11:19:30Z quick-quartz-falcon: ran review with agent_command
- 2026-12-12T11:21:06Z quick-quartz-falcon: changed notes
- 2026-12-12T11:21:06Z quick-quartz-falcon review → doing
- 2026-12-12T11:24:21Z youthful-coral-urchin: ran work with agent_command
- 2026-12-12T11:24:32Z youthful-coral-urchin: wrote the plan
- 2026-12-12T11:24:55Z youthful-coral-urchin: changed notes
- 2026-12-12T11:29:36Z youthful-coral-urchin: changed notes
- 2026-12-12T11:34:32Z youthful-coral-urchin: changed owner, summary
- 2026-12-12T11:34:32Z youthful-coral-urchin doing → review
- 2026-12-12T11:37:57Z honest-white-dormouse: ran review with agent_command
- 2026-12-12T11:41:15Z honest-white-dormouse: changed notes
- 2026-12-12T11:41:15Z honest-white-dormouse review → doing
- 2026-12-12T11:44:48Z kind-ebony-ibis: ran work with agent_command
- 2026-12-12T11:45:01Z kind-ebony-ibis: wrote the plan
- 2026-12-12T11:45:16Z kind-ebony-ibis: changed notes
- 2026-12-12T11:48:35Z kind-ebony-ibis: changed summary
- 2026-12-12T11:50:59Z kind-ebony-ibis: changed owner
- 2026-12-12T11:50:59Z kind-ebony-ibis doing → review
- 2026-12-12T11:54:16Z youthful-umber-toad: ran review with agent_command
- 2026-12-12T11:57:58Z youthful-umber-toad: changed owner, notes, summary
- 2026-12-12T11:57:58Z youthful-umber-toad review → blocked
- 2026-12-12T21:38:21Z golden-jade-jay: changed notes
- 2026-12-12T21:41:41Z golden-jade-jay: changed owner
- 2026-12-12T21:41:41Z golden-jade-jay blocked → review
- 2026-12-12T21:50:19Z lively-ochre-otter: ran review with agent_command
- 2026-12-12T21:53:15Z lively-ochre-otter: changed notes; ticked acceptance criteria
- 2026-12-12T21:53:15Z lively-ochre-otter review → done
