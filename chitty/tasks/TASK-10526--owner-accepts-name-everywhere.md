---
title: '`--owner` accepts `@name` everywhere'
status: done
labels:
  - epic:TASK-10513
priority: medium
depends_on:
  - TASK-10524
created: 2026-12-17
moved_from: TASK-TXTB8J
---

## Description

Labels take `@name` for an owner, but `--owner` does not: `chitty list --owner @human` silently matches nothing, because it compares `@human` with the stored owner `human`. Make every `--owner` option, and every MCP `owner` parameter, accept `@name` as well as `name`.

- One pure function in `src/chitty/model.py` turns an owner as typed into the stored owner: `@name` gives `name`, plain `name` is unchanged. A name after `@` follows the same rule as `parse_label` after `TASK-10524` (not empty, not starting with `+`, `#` or `@`); a refused value raises an error naming it.
- Apply it at each entry point before the value is used: CLI `add`, `edit`, `list`, `next`, `run`; MCP `add`, `edit`, `list`, `next`. `''` on `edit` still unsets the owner. After conversion, each command behaves exactly as if given the plain name, including its existing refusals (such as `run` refusing `human`).
- Update the `--owner` help where it describes the value.

Out of scope: what `--owner human` selects in `list` and `next` (other tickets under `epic:TASK-10513`).

## Acceptance Criteria

- [x] Hypothesis property test for the new function in `tests/test_owner_label.py`: for any valid name, `"@" + name` and `name` give the same stored owner `name`; `@`, `@@x`, `@#x` and `@+x` raise.
- [x] Parameterized test in `tests/test_owner_label.py`, one case per entry point (CLI `add`, `edit`, `list`, `next`, `run`; MCP `add`, `edit`, `list`, `next`), with fixtures in which plain `codex` selects or stores something (a ticket owned by `codex` that `list`, `next` and `run` pick; for `run`, a `codex` entry in `agent_commands`): given `@codex` each gives the same exit status and output, or stored owner, as given `codex`. Each case fails on the unfixed code.
- [x] New test in `tests/test_owner_label.py`: `--owner ''` on CLI `edit`, and `owner=""` on MCP `edit`, still unset the owner; `chitty edit <ID> --owner @` exits non-zero naming `@`.

## Plan

Extend the edit regression to verify shorthand normalization before unsetting; demonstrate failure on the pre-fix code, then verify and commit.

## Notes

### 2026-12-17T11:21:02Z youthful-ebony-vole

Regression run before fix: all nine entry-point cases failed for @codex; the new function tests failed because it does not exist. The edit unset and invalid-at test passed on existing behaviour.

### 2026-12-17T11:34:07Z intrepid-zinc-falcon

Review failed (tests): The new edit test passes unchanged on the base, so it does not demonstrate the new behaviour as required for non-regression tests.
1: pass - Base with branch tests: pytest -q tests/test_owner_label.py -k 'parse_owner' fails with ImportError; make test passes.
2: pass - Base with branch tests: pytest -q tests/test_owner_label.py -k 'owner_entry_points' fails all nine cases; make test passes.
3: fail - On the base, pytest -q tests/test_owner_label.py -k 'owner_edit_unset_and_invalid' passes (1 passed). Include an assertion exercising the new owner normalization in this test so it fails without the change while retaining the unset and invalid-input checks.

### 2026-12-17T11:43:30Z intrepid-quartz-marten

The edit unset test now also sets @codex and checks the stored owner. Against commit 7a25545af^ it fails with invalid owner; with the fix, make check and make test pass (2053 tests).

### 2026-12-17T12:47:59Z tidy-amber-marten

Reviewed: make check and make test pass (2053 tests).
1: pass - Base with branch tests: pytest -q tests/test_owner_label.py -k parse_owner fails on missing parse_owner; fixed tests pass.
2: pass - Base with branch tests: pytest -q tests/test_owner_label.py -k owner_entry_points fails all nine cases; fixed tests pass.
3: pass - Earlier review finding resolved: base test_owner_edit_unset_and_invalid fails on invalid @codex; fixed test passes and checks both unsets and invalid @.

## Summary

Normalized @name at all CLI and MCP owner entry points; added property and entry-point regressions and verified the edit unset test fails before the fix. make check and make test pass.

## History

- 2026-12-17T10:42:03Z golden-white-urchin → planning
- 2026-12-17T10:42:17Z golden-white-urchin planning → cold-read
- 2026-12-17T10:42:47Z golden-white-urchin: cold read
- 2026-12-17T10:42:48Z golden-white-urchin cold-read → planning
- 2026-12-17T10:43:52Z golden-white-urchin: changed dependencies, description, acceptance criteria
- 2026-12-17T10:44:00Z golden-white-urchin planning → cold-read
- 2026-12-17T10:44:22Z golden-white-urchin: cold read
- 2026-12-17T10:44:23Z golden-white-urchin cold-read → planning
- 2026-12-17T10:44:52Z golden-white-urchin: changed acceptance criteria
- 2026-12-17T10:44:54Z golden-white-urchin planning → cold-read
- 2026-12-17T10:45:29Z golden-white-urchin: cold read
- 2026-12-17T10:45:30Z golden-white-urchin cold-read → planning
- 2026-12-17T10:45:38Z golden-white-urchin planning → todo
- 2026-12-17T10:45:44Z golden-white-urchin: renumbered from TASK-TXTB8J
- 2026-12-17T11:16:56Z youthful-ebony-vole todo → doing
- 2026-12-17T11:19:37Z youthful-ebony-vole: ran work with agent_command
- 2026-12-17T11:19:50Z youthful-ebony-vole: wrote the plan
- 2026-12-17T11:21:02Z youthful-ebony-vole: changed notes
- 2026-12-17T11:24:37Z youthful-ebony-vole: changed summary; ticked acceptance criteria
- 2026-12-17T11:27:06Z youthful-ebony-vole: changed owner
- 2026-12-17T11:27:06Z youthful-ebony-vole doing → review
- 2026-12-17T11:30:36Z intrepid-zinc-falcon: ran review with agent_command
- 2026-12-17T11:34:07Z intrepid-zinc-falcon: changed acceptance criteria, notes
- 2026-12-17T11:34:07Z intrepid-zinc-falcon review → doing
- 2026-12-17T11:37:48Z intrepid-quartz-marten: ran work with agent_command
- 2026-12-17T11:38:09Z intrepid-quartz-marten: wrote the plan
- 2026-12-17T11:43:30Z intrepid-quartz-marten: changed owner, notes, summary; ticked acceptance criteria
- 2026-12-17T11:43:30Z intrepid-quartz-marten doing → review
- 2026-12-17T12:43:04Z tidy-amber-marten: ran review with agent_command
- 2026-12-17T12:47:59Z tidy-amber-marten: changed notes
- 2026-12-17T12:47:59Z tidy-amber-marten review → done
