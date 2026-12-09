---
title: 'Setup warnings: name the versions and the stale files'
status: done
created: 2026-12-07
moved_from: TASK-PEQWG8
---

## Description

When the installed Chitty is newer than the `chitty_version` recorded in the repository config, every command prints "warning: re-run `chitty init` to refresh repository setup". It does not say what is stale, so users think the `init` they just ran failed. In a linked worktree nobody there can act on it: `chitty init` refuses to run in one (`init_repo` in `src/chitty/store.py`); setup is upgraded on the main checkout, and a ticket branch picks it up when rebased onto `main`. `chitty check` adds "the Chitty guide block does not match workflow = ..." even when `workflow` has not changed and only the block text changed between versions.

Change:

1. Move the message choice out of `_warn_setup_version` in `src/chitty/cli.py` into a pure function `setup_version_warning(recorded: str | None, current: str) -> str | None` in `src/chitty/config.py`. Compare with the existing `version_key` (tuple comparison, so `1.0` and `1.0.0` differ, as today). It returns `None` when the keys are equal. Otherwise the message names both versions and the fix. Say "repository setup", not `chitty.toml`, because config can live in `pyproject.toml`:
   - older or missing: "repository setup is from chitty <recorded, or 'an unknown version'>; this is <current>. Run `chitty init` on the main checkout to update the config and the AGENTS.md guide block."
   - newer: setup is from <recorded>; upgrade chitty from <current>. Must not mention `chitty init`.
   - unreadable: name the bad value and `chitty init`, as now.
   `cli.py` prints it with a `warning: ` prefix.
2. In a linked worktree (`git.is_linked_worktree`), `_repo` skips only the older-or-missing warning. Newer and unreadable versions still warn, because a newer setup can make writes fail.
3. In `_guide_warnings` in `src/chitty/check.py`, say the block differs from what this Chitty version writes, for example "the Chitty guide block differs from what chitty <version> writes for workflow = "<workflow>"; re-run chitty init".

Out of scope: printing once per process (each command is its own process, so it would not cut the repeats); the newer-version error raised on writes by `check_setup_version`; trailing comments written into `chitty.toml`.

Regression tests: `tests/test_cli.py::test_warns_for_missing_older_and_newer_setup_versions`, with its expected strings updated to the new wording.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_cli.py::test_setup_version_warning_names_both_versions`: for any two versions built from non-empty tuples of non-negative integers, `setup_version_warning` returns `None` exactly when the tuples are equal; otherwise the message contains both versions, and names `chitty init` when recorded is lower or upgrading chitty (without `chitty init`) when recorded is higher. For `recorded=None` it names `chitty init` and the current version.
- [x] New test `tests/test_autocommit.py::test_linked_worktree_warns_only_for_newer_or_unreadable_setup`: in `stale_linked_worktree()`, `chitty list` stderr has no `chitty init` warning when the worktree records `0.0.0` or no `chitty_version`, but still warns for a newer version and for `1.0rc1`; and with `0.0.0` written into the main checkout's `chitty.toml`, `chitty list` there still warns.
- [x] `tests/test_guide_workflow_block.py::test_check_warns_until_reinitialised` expects the new wording, including `differs from what chitty` and the workflow name.

## Plan

Add version-aware warning selection in config, suppress only stale warnings in linked worktrees, and clarify guide mismatch diagnostics. Add property and integration coverage, verify failures before fixing, then format and run checks.

## Notes

### 2026-12-09T10:16:01Z daring-amber-quail

Before the fix, the targeted warning and guide tests failed on the old messages, linked-worktree warning, and missing pure function. After the fix all targeted tests pass; make check and make test pass.

### 2026-12-09T10:24:43Z calm-coral-heron

Reviewed: make check and make test pass (1840 tests). Targeted tests pass on the branch; applied test diff to a detached merge-base worktree and ran PYTHONPATH=src pytest for the three criteria, confirming all fail before the change.
1: pass - property test passes; merge-base fails importing setup_version_warning.
2: pass - linked worktree test passes; merge-base emits the stale setup warning.
3: pass - guide workflow test passes; merge-base emits the old wording.

## Summary

Setup warnings now name versions and fixes, suppress stale warnings in linked worktrees, and explain guide-block differences. Verified with make check and make test (1840 passed).

## History

- 2026-12-07T21:40:13Z kind-ochre-toad → backlog
- 2026-12-07T21:40:14Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-PEQWG8
- 2026-12-07T22:21:09Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:30:58Z plan-loop: changed owner
- 2026-12-07T23:30:58Z plan-loop to-plan → planning
- 2026-12-07T23:32:26Z plan-loop: changed title, description, acceptance criteria
- 2026-12-07T23:32:34Z plan-loop: changed description, acceptance criteria
- 2026-12-07T23:32:42Z plan-loop: replaced notes; changed acceptance criteria
- 2026-12-07T23:32:54Z plan-loop planning → cold-read
- 2026-12-07T23:33:22Z plan-loop: cold read
- 2026-12-07T23:33:25Z plan-loop cold-read → planning
- 2026-12-07T23:33:42Z plan-loop: changed description, acceptance criteria
- 2026-12-07T23:33:49Z plan-loop planning → cold-read
- 2026-12-07T23:34:13Z plan-loop: cold read
- 2026-12-07T23:34:18Z plan-loop cold-read → planning
- 2026-12-07T23:34:26Z plan-loop: changed acceptance criteria
- 2026-12-07T23:34:26Z plan-loop planning → to-approve
- 2026-12-09T08:29:06Z human: changed owner
- 2026-12-09T08:29:06Z human to-approve → todo
- 2026-12-09T10:09:45Z daring-amber-quail todo → doing
- 2026-12-09T10:11:59Z daring-amber-quail: ran work with agent_command
- 2026-12-09T10:12:13Z daring-amber-quail: wrote the plan
- 2026-12-09T10:16:01Z daring-amber-quail: changed notes, summary; ticked acceptance criteria
- 2026-12-09T10:18:13Z daring-amber-quail: changed owner
- 2026-12-09T10:18:13Z daring-amber-quail doing → review
- 2026-12-09T10:21:31Z calm-coral-heron: ran review with agent_command
- 2026-12-09T10:24:43Z calm-coral-heron: changed notes
- 2026-12-09T10:24:43Z calm-coral-heron review → done
