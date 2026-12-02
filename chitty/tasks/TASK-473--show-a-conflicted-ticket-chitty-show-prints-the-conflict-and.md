---
title: "Show a conflicted ticket: `chitty show` prints the conflict and each side's change"
status: done
labels:
  - epic:TASK-376
depends_on:
  - TASK-10186
created: 2026-11-20
---

## Description

`chitty show <id>` exits 1 when `Repo._choose_source` raises `SourceConflict` (`src/chitty/ticket_source.py`): `ticket <id> has diverged refs: ...` or `ticket <id> changed on both <ref> and <main>`. `chitty list` instead shows such a ticket from `main`'s copy with a 🔀 mark. Make `show` (`src/chitty/cli.py`, `src/chitty/mcp.py`, both via `Repo.find_for_show`) show the ticket and each side's change, so the conflict can be resolved without Git. Logic lives in `store.py`.

Design (planner's choice, 2026-12-01):

- `SourceConflict` gains attributes `hint` and `refs: tuple[str, ...]`: the short names in conflict, the diverged candidates sorted by name, or `(<chosen ref>, <main>)` for changed on both.
- After its own-branch working-tree check, `find_for_show` catches `SourceConflict` from `find`, gets the copy from `_conflict_fallback` (`TASK-10186`), parses it with `_parse_source_copy`, and returns `_stored_task` of it with `conflict` set to the summary.
- Add `Repo.source_conflict(task_id) -> tuple[SourceConflict, list[tuple[str, str]]] | None`: `None` without a conflict; else the error and, per ref in `refs` order, the ref and `git diff --no-color --no-ext-diff <base> <ref>` limited to that ticket's files (`chitty/<context>/<ID>--*.md` and `chitty/<context>/archive/<ID>--*.md`). `<base>` is `git merge-base --octopus` of all the refs. With no common base (a diverged set that includes an unrelated ref), raise `ChittyError` with the conflict message and `no common history`, so `show` fails loudly.
- Text `show` exits 0 and adds `conflict: <summary>; <hint>`, then per ref `changes on <ref>:` and its diff.
- `show --json` and MCP `show` keep `conflict` (the summary, from `StoredTask.as_dict`, as `list`) and add `conflict_hint` and `conflict_changes` (a list of `{"ref": ..., "diff": ...}`), only when `conflict` is present.

Out of scope: writes (`edit`, `note`, `archive` and the runner still refuse through `find`) and errors other than `SourceConflict`.

Migration: in `tests/test_show_authoritative_children.py` `ShowAuthoritativeChildren.test_changed_on_both_candidate`, only the conflict case changes: `show TASK-1` (text and `--json`) exits 0 and contains the `changed on both` summary.

## Acceptance Criteria

- [x] New test `tests/test_show_conflict.py` `ShowConflict.test_diverged_text` (fixtures from `SourceCopyErrorChecks` in `tests/test_source_copy_errors.py`) fails before the change: after `setup_diverged`, `show TASK-1` exits 0 and prints `title: original`, the `conflict:` line with summary and hint, `changes on origin/task-1:` with a diff holding `+title: branch`, then `changes on task-1:` with `+title: local`. Regression test: `ShowConflict.test_writes_still_refused` (`edit TASK-1 --note x` after `setup_diverged` exits 1 with `has diverged refs`)
- [x] New test `ShowConflict.test_changed_both_json_and_mcp` fails before the change: with the remote-only changed-on-both fixture of `TestSourceCopyErrors.test_changed_both`, CLI `show TASK-1 --json` and MCP `show` give equal `conflict`, `conflict_hint` and `conflict_changes`, with refs `origin/task-1` then `main` and diffs holding `+title: branch` and `+title: main`
- [x] A Hypothesis property test `ShowConflict.test_show_matches_list` (examples scaled with `tests.examples`, as in `tests/test_property_listing_conflicts.py`): for 1 to 4 tickets, each drawn as plain, changed on both with only a local branch (expected: no conflict), changed on both with only a remote branch, or diverged (all refs share history), `show <id> --json` exits 0 for every ticket; it has `conflict` exactly when `list --json` does, with the same text; and its `conflict_changes` refs are exactly the refs named in that text
- [x] `make check` passes, with only the conflict case of `ShowAuthoritativeChildren.test_changed_on_both_candidate` migrated as the Description says. Regression tests: `tests/test_source_copy_errors.py`, `tests/test_property_listing_conflicts.py`, `tests/test_show_branch_changes.py`, `tests/test_reference_isolation.py`

## Plan

Expose structured source-conflict refs and hints, use the existing list fallback for show, and compute per-ref ticket diffs from the shared merge base. Surface the same details through CLI and MCP; add failing-first examples and a list/show property regression, then run formatting and checks.

## Notes

### 2026-12-02T14:23:13Z honest-zinc-stoat

Failing-first: test_diverged_text and test_changed_both_json_and_mcp both failed before the fix because show exited 1; the write refusal regression passed.

### 2026-12-02T14:37:05Z daring-ebony-urchin

Reviewed: conflict display and write isolation verified.
1: pass - `make check` passes; `test_diverged_text` on merge-base with the new test fails with exit 1 and diverged refs, while the write refusal regression passes.
2: pass - `make check` passes; `test_changed_both_json_and_mcp` on merge-base with the new test fails with exit 1 and changed on both.
3: pass - `make check` passes; `test_show_matches_list` on merge-base with the new test fails for `states=['remote']` with exit 1.
4: pass - `make check` reports 1587 passed and 873 subtests passed; the authoritative-children diff changes only the conflict case.

## Summary

Show now displays the list fallback and per-ref ticket diffs for source conflicts in text, JSON and MCP. Writes still refuse conflicts; unrelated histories fail clearly. Added example, property and no-common-history coverage. make check passed.

## History

- 2026-11-20T11:10:14Z lively-bronze-crane → backlog
- 2026-12-01T16:41:09Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T23:48:25Z plan-loop: changed owner
- 2026-12-01T23:48:25Z plan-loop to-plan → planning
- 2026-12-01T23:50:11Z plan-loop: changed title, description, acceptance criteria
- 2026-12-01T23:50:11Z plan-loop planning → cold-read
- 2026-12-01T23:51:59Z plan-loop: changed description, acceptance criteria
- 2026-12-01T23:52:30Z plan-loop: changed dependencies, description, acceptance criteria
- 2026-12-01T23:54:03Z plan-loop: changed description, acceptance criteria
- 2026-12-01T23:54:17Z plan-loop: changed dependencies, description
- 2026-12-01T23:54:24Z plan-loop: changed description
- 2026-12-01T23:54:34Z plan-loop cold-read → to-approve
- 2026-12-02T11:18:54Z human: changed owner
- 2026-12-02T11:18:54Z human to-approve → todo
- 2026-12-02T14:16:42Z honest-zinc-stoat todo → doing
- 2026-12-02T14:20:44Z honest-zinc-stoat: wrote the plan
- 2026-12-02T14:23:13Z honest-zinc-stoat: changed notes
- 2026-12-02T14:25:47Z honest-zinc-stoat: changed summary; ticked acceptance criteria
- 2026-12-02T14:28:31Z honest-zinc-stoat doing → review
- 2026-12-02T14:37:05Z daring-ebony-urchin: changed notes
- 2026-12-02T14:37:05Z daring-ebony-urchin review → done
