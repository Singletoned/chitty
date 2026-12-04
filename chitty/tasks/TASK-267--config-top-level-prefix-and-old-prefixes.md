---
title: 'Config: top-level `prefix` and `old_prefixes`'
status: done
labels:
  - epic:TASK-262
  - needs-minor
created: 2026-11-11
---

## Description

- Part of removing contexts (`TASK-262`). Add a top-level `prefix` and an optional top-level `old_prefixes` to `chitty.toml` (`RepoConfig` in `src/chitty/config.py`), and put both in the first group of `CONFIG_LAYOUT`, straight after `format`. This ticket only adds the settings; `TASK-10185` then makes `tasks` the only configured context.
- Rules, checked when `load_repo_config` loads the file:
  - `prefix` and every `old_prefixes` entry match `PREFIX_RE`.
  - With top-level `prefix`, the default context (whichever `default_context` names) uses the top-level `prefix` and `old_prefixes`. Its table's own `prefix` and `old_prefixes` become optional and are ignored, not validated.
  - `default_context` becomes optional when top-level `prefix` is set; it then means `tasks`. If there is no `[contexts.tasks]` table, the loader adds a `tasks` entry to `contexts`, so `Repo.context`, `review_required` and the rest find it as they find any context (directory `chitty/tasks/`).
  - Without top-level `prefix`, nothing changes: the default context's table gives `prefix` and `old_prefixes`, and still requires `prefix`.
  - Top-level `old_prefixes` without top-level `prefix` is an error naming `old_prefixes`. No top-level `prefix` and no `default_context` is an error naming `prefix`.
  - The existing duplicate rule applies to the prefixes each context ends up with: the default context's from the top level, every other context's from its table.
- `old_prefixes` keeps restarting numbering under a new prefix working: old IDs still resolve, as `tests/test_old_prefixes.py` checks.
- In `docs/plan/config.md`, rewrite the Contexts bullet about restarting numbering for top-level `prefix` and `old_prefixes`, and delete the stale sentence saying old-prefix lookup and numbering are not implemented.
- Out of scope: ignoring `[contexts]`, `random_ids` and per-context `review` (`TASK-10185`), `chitty init` (`TASK-10184`).

## Acceptance Criteria

- [x] New property test `tests/test_config.py::TestRepoConfig::test_top_level_prefix_resolution`, beside `test_context_prefixes_are_valid_and_unique` (Hypothesis, through `load_repo_config`): generate configs that vary top-level `prefix` and `old_prefixes` (present or not, valid or not), whether `default_context` is present and what it names, and `[contexts.*]` tables with or without `prefix` and `old_prefixes`. Each config either loads, with the default context's prefix and old prefixes as the rules above give, or fails exactly as the rules above say. It fails today.
- [x] New test `tests/test_top_level_prefix.py::TestTopLevelPrefixAdd`: in a Git repository on `main` whose `chitty.toml` has `chitty_version` set to `CHITTY_VERSION`, `prefix = "WORK"` and no `default_context` or `[contexts]` tables, `chitty add x -d y` creates `chitty/tasks/WORK-1--x.md`. It fails today.
- [x] Regression tests: `tests/test_old_prefixes.py`, with `setUp` rewritten to write top-level `prefix` and `old_prefixes` and no `[contexts.*]` table, and to assert the config it wrote loads with those prefixes, passes.

## Plan

Add generated loader coverage and CLI regression tests first, confirm they fail, then normalize top-level prefixes into the effective default context before validation. Update the config plan, format, and run the full checks.

## Notes

### 2026-12-02T00:43:20Z plucky-maroon-dormouse

The new property and CLI tests both failed before the implementation: the loader ignored the top-level prefix and required default_context and contexts. They pass with the change.

### 2026-12-02T00:50:56Z brisk-jade-adder

Reviewed: Complete diff and requirements checked; make check passed (1545 tests).
1: pass - generated loader test passes; at merge-base with branch tests, pytest test_top_level_prefix_resolution failed with default_context and contexts required for prefix='A'.
2: pass - CLI test passes; at merge-base pytest TestTopLevelPrefixAdd failed with default_context and contexts required.
3: pass - make check passed tests/test_old_prefixes.py with top-level config and assertions.

## Summary

Added top-level prefix and old_prefixes resolution, preserving legacy contexts and old-ID lookup. Added generated config coverage and CLI regressions; make check passed.

## History

- 2026-11-11T11:35:16Z vivid-yellowhammer → backlog
- 2026-11-11T11:39:08Z vivid-yellowhammer: changed description
- 2026-11-30T21:38:01Z sunny-bronze-yellowhammer: changed description
- 2026-11-30T22:11:04Z sunny-bronze-yellowhammer: changed dependencies
- 2026-12-01T16:40:33Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T22:04:20Z plan-loop: changed owner
- 2026-12-01T22:04:20Z plan-loop to-plan → planning
- 2026-12-01T22:07:08Z plan-loop: changed title, labels, dependencies, description, acceptance criteria
- 2026-12-01T22:07:51Z plan-loop planning → cold-read
- 2026-12-01T22:09:27Z plan-loop: changed dependencies, description, acceptance criteria
- 2026-12-01T22:11:16Z plan-loop: changed title, dependencies, description, acceptance criteria
- 2026-12-01T22:11:16Z plan-loop cold-read → planning
- 2026-12-01T22:11:43Z plan-loop: changed description
- 2026-12-01T22:12:00Z plan-loop planning → cold-read
- 2026-12-01T22:13:11Z plan-loop: changed description, acceptance criteria
- 2026-12-01T22:13:26Z plan-loop cold-read → to-approve
- 2026-12-01T22:26:32Z human: changed owner
- 2026-12-01T22:26:32Z human to-approve → todo
- 2026-12-02T00:35:45Z plucky-maroon-dormouse todo → doing
- 2026-12-02T00:38:00Z plucky-maroon-dormouse: wrote the plan
- 2026-12-02T00:43:20Z plucky-maroon-dormouse: changed notes, summary; ticked acceptance criteria
- 2026-12-02T00:45:24Z plucky-maroon-dormouse doing → review
- 2026-12-02T00:50:56Z brisk-jade-adder: changed notes
- 2026-12-02T00:50:56Z brisk-jade-adder review → done
