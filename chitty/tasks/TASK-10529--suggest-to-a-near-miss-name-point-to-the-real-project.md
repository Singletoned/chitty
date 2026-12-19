---
title: 'Suggest to a near-miss name: point to the real project'
status: done
labels:
  - epic:cross-project
priority: medium
created: 2026-12-17
moved_from: TASK-S7TVS8
---

## Description

Agents guess project names. `chitty suggest mate ... --create` made an inbox `mate` with no owner checkout, although the Chitty project is `make-mate`; later sends to `mate` landed there silently (see `TASK-10518`). The unknown-project error lists every registered inbox (over 140 on the person's machine), so the right name is hard to spot.

Near-miss rule, as a pure function: split names into parts at `-` and `_`, ignoring case. A registered project is a near miss for NAME when its inbox `repo` file names an existing directory, its name is not exactly NAME, and NAME's parts appear as a consecutive run of its parts. So `mate` and `MATE` match `make-mate` and `mate_cli`; `MATE` matches a registered `mate`; `make-mate` matches `my-make-mate`; `mate` does not match `material` or `ma-te`. Results are sorted.

When `chitty suggest` gets a NAME with near misses:

- NAME unknown, without `--create` (observations too): the error names them first (`did you mean make-mate?`), then the existing list.
- NAME's inbox has no existing owner checkout (empty `repo`, or a path that is gone), or `--create` makes one: write the suggestion, then warn on stderr naming them and the withdraw command (`chitty suggest NAME --withdraw ID`). MCP `suggest` appends the warning to its result.

Observations never warn (they cannot be withdrawn). Sends by path register an owner, so they never warn. Otherwise output is unchanged.

Out of scope: refusing the send; merging inboxes (`TASK-10518`); `chitty insist`.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_property_inbox.py::test_near_miss_projects`: for generated registered names of mixed-case parts joined by `-` or `_`, each with an existing, missing, or empty owner, and a generated NAME of one or more parts, the function returns, sorted, exactly the names with an existing owner, not exactly NAME, whose parts contain NAME's parts as a consecutive run ignoring case.
- [x] New test `tests/test_inbox.py::test_suggest_warns_about_near_miss_name`: with `make-mate` registered to a checkout, `chitty suggest mate T` and `chitty suggest mate T --observation` fail naming `make-mate` first; `chitty suggest mate T --create` writes the suggestion and warns naming `make-mate` and a withdraw command that, when run, removes it; a later send to `mate`, and one after its `repo` file names a missing path, warn again; MCP `suggest` to `mate` returns the warning; `--observation` to the ownerless `mate` does not warn. Then, with `mate` registered to a second checkout, a send to `mate` does not warn.
- [x] Regression tests: `tests/test_inbox.py::test_unknown_project_lists_known_names_and_create` and `tests/test_property_inbox.py::test_resolve_and_list_project_names` pass.

## Plan

Add a pure near-miss matcher and use registered owner paths to build diagnostics for suggestion sends; preserve the existing path return API and share warning formatting between CLI and MCP. Add property and end-to-end regression tests, verify the new tests fail before the fix, then run formatting and checks.

## Notes

### 2026-12-19T21:52:50Z friendly-teal-stoat

Before the fix, the new CLI test failed because the unknown-project error lacked the near-miss hint, and the property test failed because the matcher did not exist.

### 2026-12-19T22:11:24Z zesty-ochre-kestrel

Reviewed: Checks and full suite pass.
1: pass - test_near_miss_projects passes; applying the test to the merge base and running with PYTHONPATH=base/src fails with AttributeError: near_miss_projects missing.
2: pass - test_suggest_warns_about_near_miss_name passes; on the merge base it fails because the unknown-project error lacks the hint.
3: pass - both named regression tests pass. make check and make test pass (2191 tests, 769 subtests).

## Summary

Added sorted near-miss hints for unknown suggestion targets and withdrawable warnings for suggestions sent to ownerless inboxes, shared by CLI and MCP. Added property and end-to-end tests; make check and make test pass.

## History

- 2026-12-17T12:49:57Z plan-loop → planning
- 2026-12-17T12:50:11Z plan-loop planning → cold-read
- 2026-12-17T12:50:46Z plan-loop: cold read
- 2026-12-17T12:50:51Z plan-loop cold-read → planning
- 2026-12-17T12:51:22Z plan-loop planning → cold-read
- 2026-12-17T12:51:59Z plan-loop: cold read
- 2026-12-17T12:52:06Z plan-loop cold-read → planning
- 2026-12-17T12:52:38Z plan-loop: changed description, acceptance criteria
- 2026-12-17T12:52:42Z plan-loop planning → cold-read
- 2026-12-17T12:53:24Z plan-loop: cold read
- 2026-12-17T12:53:25Z plan-loop cold-read → planning
- 2026-12-17T12:54:03Z plan-loop: changed description, acceptance criteria
- 2026-12-17T12:54:05Z plan-loop planning → cold-read
- 2026-12-17T12:54:34Z plan-loop: cold read
- 2026-12-17T12:54:35Z plan-loop cold-read → planning
- 2026-12-17T12:54:58Z plan-loop: changed description, acceptance criteria
- 2026-12-17T12:55:00Z plan-loop planning → cold-read
- 2026-12-17T12:55:27Z plan-loop: cold read
- 2026-12-17T12:55:28Z plan-loop cold-read → planning
- 2026-12-17T12:56:16Z plan-loop planning → to-approve
- 2026-12-17T12:56:24Z plan-loop: renumbered from TASK-S7TVS8
- 2026-12-17T23:09:40Z human to-approve → todo
- 2026-12-19T19:06:37Z tidy-yellow-vole: changed owner
- 2026-12-19T21:46:41Z friendly-teal-stoat todo → doing
- 2026-12-19T21:51:39Z friendly-teal-stoat: ran work with agent_command
- 2026-12-19T21:51:51Z friendly-teal-stoat: wrote the plan
- 2026-12-19T21:52:50Z friendly-teal-stoat: changed notes
- 2026-12-19T21:57:33Z friendly-teal-stoat: changed summary
- 2026-12-19T22:00:19Z friendly-teal-stoat: changed owner
- 2026-12-19T22:00:19Z friendly-teal-stoat doing → review
- 2026-12-19T22:05:08Z zesty-ochre-kestrel: ran review with agent_command
- 2026-12-19T22:11:24Z zesty-ochre-kestrel: changed notes; ticked acceptance criteria
- 2026-12-19T22:11:24Z zesty-ochre-kestrel review → done
