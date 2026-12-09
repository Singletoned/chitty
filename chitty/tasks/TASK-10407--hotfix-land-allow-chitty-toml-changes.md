---
title: 'Hotfix land: allow `chitty.toml` changes'
status: done
created: 2026-12-07
moved_from: TASK-KTP9X7
---

## Description

Today no branch can land a change to the Chitty config (`chitty.toml`, or
`[tool.chitty]` in `pyproject.toml`). `chitty land` on a `hotfix/` branch
refuses with "only `chitty init` on the main checkout may change it", `plan/`
branches land ticket files only, and `chitty init` cannot add keys such as
`[plan_commands]`. Agents then commit on `main` by hand or ask a person,
skipping the landing checks (seen in HUMAN-13, HUMAN-16 and two other
projects on 2026-12-07).

Let `hotfix/` branches change the config. In `src/chitty/run.py`, skip the
two `_changed_config` refusals when `ticket is None` (a hotfix): the one in
`_land_code_locked` and the one after the rebase in `_land_code_attempts`.
`_changed_config` already covers `[tool.chitty]` in `pyproject.toml`, so that
needs no extra work. Ticket branches (`ticket` set) keep both refusals, and
`review_refusal` is unchanged. No new validation: `chitty land` already loads
the branch's config at startup (`Repo.open`), and setup and check still come
from `main`'s config, as today. Update the sentence "`chitty land` lands
`hotfix/` branches ..." in `docs/plan/pipeline-and-feedback.md` to say they
may change the config.

Out of scope: the managed `AGENTS.md` block (still refused on every branch),
`plan/` branches, and a `chitty config set` command. No property test: the
input is one fixed config change.

## Acceptance Criteria

- [x] New test `tests/test_land.py::test_land_hotfix_branch_changes_config`: a `hotfix/` branch adding a valid `[plan_commands]` table to `chitty.toml` lands and `main` has the change; it fails today with "only `chitty init`".
- [x] New test `tests/test_land.py::test_land_hotfix_branch_refuses_invalid_config`: a `hotfix/` branch making `chitty.toml` invalid TOML is refused with the `load_repo_config` error, leaving `main`, the worktree and the branch unchanged.
- [x] Regression tests: `tests/test_land.py::test_land_hotfix_branch_refuses` and the `tests/test_next.py` cases expecting "only `chitty init` on the main checkout may change it" still pass.
- [x] New test `tests/test_land.py::test_land_hotfix_branch_changes_config`: a `hotfix/` branch that commits (in its worktree, `cwd=landing.worktree`) a valid `[plan_commands]` table added to `chitty.toml` lands, and `main` then has the change; it fails today with "only `chitty init`".
- [x] Regression tests: `tests/test_land.py::test_land_hotfix_branch_refuses` and the `tests/test_next.py` cases expecting "only `chitty init` on the main checkout may change it" still pass.

## Plan

Add landing tests for valid and invalid hotfix config changes, verify the valid case fails before the fix, then gate both config refusals on ticket branches and update the design note. Run formatting, checks and targeted regressions.

## Notes

### 2026-12-09T23:35:49Z calm-khaki-stoat

Decided: duplicate acceptance criteria 4 and 5 -> cover them with the same tests as 1 and 3, because they repeat those requirements.

### 2026-12-09T23:38:43Z calm-khaki-stoat

The valid-config landing test failed before the fix with the expected only chitty init refusal; the invalid TOML test passed before the fix.

### 2026-12-09T23:46:15Z daring-ebony-urchin

Reviewed: implementation and complete diff; make check passed.
1: pass - test_land_hotfix_branch_changes_config passes; on merge base it fails with only `chitty init` refusal.
2: pass - test_land_hotfix_branch_refuses_invalid_config passes; fault-injecting the config loader to accept malformed TOML makes it fail with `landed hotfix/example` instead of exit 1.
3: pass - pytest tests/test_land.py::test_land_hotfix_branch_refuses tests/test_next.py passed (with the two new tests: 75 passed, 32 subtests passed).
4: pass - same test and pre-fix failure as criterion 1; commit uses cwd=landing.worktree.
5: pass - same regression run as criterion 3.

## Summary

Hotfix branches can land valid Chitty config changes; ticket branch and managed-block protections remain. Invalid TOML is refused before landing. Verified landing and runner regression tests and make check.

## History

- 2026-12-07T21:40:25Z kind-ochre-toad → backlog
- 2026-12-07T21:40:26Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-KTP9X7
- 2026-12-07T22:20:36Z kind-ochre-toad: changed notes
- 2026-12-07T22:21:04Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:11:22Z plan-loop: changed owner
- 2026-12-07T23:11:22Z plan-loop to-plan → planning
- 2026-12-07T23:12:42Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-07T23:12:56Z plan-loop planning → cold-read
- 2026-12-07T23:14:23Z plan-loop: changed description, acceptance criteria
- 2026-12-07T23:14:23Z plan-loop cold-read → planning
- 2026-12-07T23:14:30Z plan-loop planning → to-approve
- 2026-12-09T22:43:35Z human: changed owner
- 2026-12-09T22:43:35Z human to-approve → todo
- 2026-12-09T23:33:31Z calm-khaki-stoat todo → doing
- 2026-12-09T23:35:33Z calm-khaki-stoat: ran work with agent_command
- 2026-12-09T23:35:49Z calm-khaki-stoat: changed notes; wrote the plan
- 2026-12-09T23:38:43Z calm-khaki-stoat: changed notes, summary
- 2026-12-09T23:40:39Z calm-khaki-stoat: changed owner
- 2026-12-09T23:40:39Z calm-khaki-stoat doing → review
- 2026-12-09T23:43:39Z daring-ebony-urchin: ran review with agent_command
- 2026-12-09T23:46:15Z daring-ebony-urchin: changed notes; ticked acceptance criteria
- 2026-12-09T23:46:15Z daring-ebony-urchin review → done
