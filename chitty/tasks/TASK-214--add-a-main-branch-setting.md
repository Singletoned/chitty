---
title: Add a `main_branch` setting
status: done
priority: medium
created: 2026-11-06
---

## Description

Chitty assumes the integration branch is called `main`. This ticket adds the setting; `TASK-216` uses it in the code, and `TASK-217` in the docs and guides.

Add an optional `main_branch` to `RepoConfig` in `src/chitty/config.py`, for both `chitty.toml` and `[tool.chitty]`, defaulting to `"main"`. Settings are never required (the human's decision, 2026-11-06): a missing key means today's behaviour, so existing configs load unchanged and need no upgrade.

For a new repository, `chitty init` writes `main_branch` only when the current branch is something other than `main`, for example `master`. Get the branch from the existing `git.current_branch`, which returns `None` outside Git or on a detached `HEAD`. Insert the line after formatting `INITIAL_CONFIG`, quoted with `json.dumps`, rather than adding a placeholder that would leave a blank line. A `[tool.chitty]` config that already exists is an upgrade, so it gets no key. On `main`, a detached `HEAD` or outside Git, it writes nothing. Upgrades of existing configs never add it.

No `__version__` bump: no existing repository gains anything by re-running `init`, and `scripts/check_version_bump.py` only requires one when `INITIAL_CONFIG` changes. Don't edit this repository's `chitty.toml` on the branch.

Out of scope: using the setting (`TASK-216`), docs (`TASK-217`), and remotes or `origin/HEAD`.

## Acceptance Criteria

- [x] Tests show a config without `main_branch` loading as `main`, and one with `main_branch = "master"` loading as `master`, from both `chitty.toml` and `[tool.chitty]`.
- [x] Tests show `chitty init` writing `main_branch = "master"` in a new repository on `master`, and writing no `main_branch` on `main`, outside Git, or when upgrading an existing config.

## Plan

1. Inspect config parsing, git.current_branch, init templates, and existing tests.
2. Add optional RepoConfig.main_branch with a main default and add focused config/init tests, first confirming the new regression test fails before the implementation.
3. Run formatting and the full check suite, then verify both acceptance criteria and prepare the ticket for review.

## Notes

Cold read 1 (Sonnet, of the original whole-feature ticket; `make check` OK across about 15 files). Outcomes:

- Too large: fixed, split into this ticket (the setting), `TASK-215` (code) and `TASK-216` (docs and guides).
- A required key broke every existing config before `init` could add it: fixed with the migration rule above. An old config without the key means `main`, which isn't a hidden default because that was the only behaviour.
- Detached `HEAD`, linked worktree and non-Git `init`: decided above.
- Test-config churn: listed.
- The Pi extension doesn't mention `main`, and `chitty list` doesn't use `main_files`: those claims are gone from the split tickets.
- `_main_checkout` duplication: `TASK-215` reuses the existing one.
  The ref `refs/cold-read/TASK-214/1` followed the old design and was deleted.

Split note correction: the code ticket is `TASK-216` and the docs ticket `TASK-217`; `TASK-215` is unrelated.

Rescoped on 2026-11-06. The human said "The easy solution is don't have required settings", so `main_branch` is optional with default `main`. The migration rule and the missing-key error are gone. The second cold read was stopped before it reported.

Cold read 2 (Sonnet, `refs/cold-read/TASK-214/1`; the `master` tests failed before and passed after; `make check` OK). Outcomes:

- The version bump would make every repository warn for no benefit: fixed, no bump.
- How `init` knows the branch: fixed, the ticket points to `git.current_branch`.
- An optional line in `INITIAL_CONFIG`: fixed, insert after formatting.
- An existing `[tool.chitty]` is treated as an upgrade: stated.
- The reader added a non-empty validator: accepted.
- The detached-`HEAD` and outside-Git tests pass both before and after: accepted, because they test that nothing is written.
  The ref includes a version bump, so a worker should drop that hunk.

Regression tests failed before implementation: RepoConfig had no main_branch and init omitted the master setting. After implementation, config loading and init coverage pass for chitty.toml, [tool.chitty], main, detached/outside Git, and existing-config upgrades. chitty fix emitted pre-existing Markdown delimiter warnings for unrelated tickets but made no changes.

1: pass - Config defaults and loads main_branch from both config sources.
2: fail - The test mocks current_branch=None instead of running init outside Git.

Review failed (tests): criterion 2 is not fully demonstrated. Add a real non-Git init case and verify it writes no main_branch, then rerun the checks.

Added a real non-Git chitty init regression test; it runs in a temporary directory with no Git repository and verifies the generated config omits main_branch. The targeted test and full checks pass. chitty fix still reports only pre-existing Markdown delimiter warnings in unrelated tickets.

Reviewed: inspected config parsing, init branch handling, and focused tests; make format && make check passes (359 Python tests and Node tests).
1: pass - Config defaults and loads main_branch from both chitty.toml and [tool.chitty].
2: pass - New init writes master, while main, detached, outside-Git, and existing-config cases omit it.

## Summary

Added and verified a real non-Git init regression test. make format && make check passes: 355 Python tests and Node tests. Implementation and config/init coverage are complete; commit 48b1c81 adds the review-requested test. No follow-ups.

## History

- 2026-11-06T16:24:17Z youthful-toad → backlog
- 2026-11-06T16:48:05Z youthful-toad: changed title, description, acceptance criteria, notes
- 2026-11-06T16:48:37Z youthful-toad: changed description
- 2026-11-06T16:48:42Z youthful-toad: changed notes
- 2026-11-06T16:49:06Z youthful-toad: changed description, acceptance criteria, notes
- 2026-11-06T16:59:24Z youthful-toad: changed description, notes
- 2026-11-06T16:59:24Z youthful-toad backlog → todo
- 2026-11-06T20:42:03Z lively-yellowhammer todo → doing
- 2026-11-06T20:43:21Z vivid-urchin: wrote the plan
- 2026-11-06T20:47:26Z vivid-urchin: changed notes, summary; ticked acceptance criteria
- 2026-11-06T20:47:26Z vivid-urchin doing → review
- 2026-11-06T20:50:47Z lively-zander: changed acceptance criteria, notes
- 2026-11-06T20:50:47Z lively-zander review → doing
- 2026-11-06T21:06:16Z open-stoat: changed notes, summary; ticked acceptance criteria
- 2026-11-06T21:06:16Z open-stoat doing → review
- 2026-11-06T21:13:29Z calm-zander: changed notes; ticked acceptance criteria
- 2026-11-06T21:13:29Z calm-zander review → done
