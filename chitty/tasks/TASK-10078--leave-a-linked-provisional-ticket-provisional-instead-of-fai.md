---
title: Leave a linked provisional ticket provisional instead of failing bare renumbering
status: done
priority: high
depends_on:
  - TASK-10068
created: 2026-11-27
moved_from: TASK-JWXEWB
---

## Description

### Why

Decided (the person, 2026-11-27): a ticket that cannot be renumbered is not an error. Today, when a ticket Chitty will not rewrite links to a provisional ticket, `Repo._plan_provisional_renumbering` (`src/chitty/store.py`) raises `cannot renumber <old>: <id> links to it in <field>` (`_guard_untouched_disk_links`, `_guard_ref_links`), and nothing is renumbered. In the runner's landing (`_renumber_and_fast_forward`, `src/chitty/run.py`) that puts a reviewed ticket in `error`; on 2026-11-26 it put eight there. `TASK-10068` makes this rarer; this ticket makes it harmless.

### Change

With `candidates is None` (bare `chitty renumber` and landing), a selected provisional ticket that any untouched ticket links to (`parent` or `depends_on`, the links the two guards find today) is left out: it keeps its provisional ID, and the rest are renumbered as if it were not selected. Explicit candidates (`chitty renumber PATH`, via `_renumber_candidates((task_id,))`) still raise as today.

- `_plan_provisional_renumbering` returns a third value, `skipped: tuple[str, ...]`, one message per left-out ticket in `TaskId` order: `<old>: <id> links to it in <field>`, using its first link in today's scan order (disk files, then refs). Turn the two guards into helpers that return every blocking link instead of raising on the first. The mapping is planned before the guards run and `blocking_link` checks membership in it, so drop the skipped IDs from the selection and call `plan_renumbering` once more; one re-plan is enough, since removing selections cannot create new blocks; with explicit candidates, raise today's message for the first one.
- `renumber_provisional()` returns a frozen dataclass `ProvisionalRenumbering(changes: tuple[Change, ...], skipped: tuple[str, ...])` in `store.py`. When every candidate is skipped it writes nothing.
- Bare `chitty renumber` (`src/chitty/cli.py`) prints `not renumbered <message>` on stderr for each skipped ticket, before its other output, and exits 0. `--json` stdout is unchanged (the renumbered tickets).
- `_renumber_and_fast_forward` prints the same `not renumbered <message>` lines on stderr, then fast-forwards as usual.
- Update the bare-`renumber` entry in `docs/plan/cli.md`.

Callers that unpack `_plan_provisional_renumbering` or use `renumber_provisional()` as a tuple (tests in `tests/test_provisional_link_guard.py`, `tests/test_provisional_preflight.py` and `tests/test_renumber_provisional.py`) change to the new shapes. `TASK-WPDMDY` (reviewed, not landed) adds `renumber_all`, which extends its changes with `renumber_provisional()`; whichever lands second adapts it.

Out of scope: rewriting links in tickets read from refs; explicit `chitty renumber PATH`.

No property test: the link placements are a small fixed set (unconfigured disk file, stale disk copy, branch-only ticket, branch adds the link), each already a fixture in `tests/test_provisional_link_guard.py`.

## Acceptance Criteria

- [x] In `tests/test_provisional_link_guard.py`, `check_refusal` and `check_ref_link` no longer expect a `ChittyError`: `_plan_provisional_renumbering(None)` returns `skipped` equal to the one message the test expects today without its `cannot renumber ` prefix (for example `("TASK-BAAAAA: OTHER-1 links to it in depends_on",)`), the repository state is unchanged, and the mapping leaves out the linked ID: `{TASK-AAAAAA: TASK-1}` in the unconfigured case, `{}` in the stale case and both ref cases. Fails today: the planner raises.
- [x] A new test in `tests/test_renumber_provisional.py` builds the unconfigured-context case on `main` from hand-written files, as `TestProvisionalPreflight.file` does (`chitty add` cannot make fixed provisional IDs): provisional `TASK-AAAAAA` and `TASK-BAAAAA`, and `chitty/other/OTHER-1--x.md` with `depends_on: [TASK-BAAAAA]`, all committed. Bare `chitty renumber` exits 0, stdout has one `renumbered TASK-AAAAAA -> TASK-1 ...` line, stderr contains `not renumbered TASK-BAAAAA: OTHER-1 links to it in depends_on`, and `TASK-BAAAAA` keeps its file and `provisional: true`. Fails today: it exits 1 and renumbers nothing.
- [x] Regression test: with the same fixture, `_plan_provisional_renumbering((TaskId.parse("TASK-BAAAAA"),))` still raises `cannot renumber TASK-BAAAAA: OTHER-1 links to it in depends_on`. `make check` passes.

## Plan

Collect blocking links in existing scan order, replan bare renumbering without blocked IDs, return changes and skipped messages, and surface warnings in CLI and runner. Update fixtures and documentation, verify tests fail before the fix, then run formatting and checks.

## Notes

Before the fix, pytest tests/test_provisional_link_guard.py fails on test_branch_adds_link because the planner raises ChittyError instead of returning skipped links.

The new CLI fixture also fails against the original store and CLI: renumber exits 1 with cannot renumber instead of skipping the linked ticket.

Reviewed: implementation and complete diff checked; make check passed (1328 tests).
1: pass - test_links, test_stale_link, test_branch_only_link and test_branch_adds_link pass in make check; with branch tests applied at the merge base, pytest reports ChittyError for each linked case.
2: pass - test_unconfigured_link_skips_provisional passes in make check; at the merge base it fails with exit 1 and cannot renumber TASK-BAAAAA.
3: pass - the explicit-candidate regression assertion passes in test_unconfigured_link_skips_provisional; make check passed.

## Summary

Bare renumbering and landing skip provisional IDs linked from untouched tickets, report each blocker, and continue with the remaining IDs; explicit candidates still refuse. Added planner and CLI coverage, including multiple links and an all-skipped no-write case. make check passes.

## History

- 2026-11-27T08:59:40Z mellow-amber-wren → planning
- 2026-11-27T08:59:51Z mellow-amber-wren: changed acceptance criteria
- 2026-11-27T08:59:54Z mellow-amber-wren planning → cold-read
- 2026-11-27T09:01:13Z mellow-amber-wren: replaced notes; changed description, acceptance criteria
- 2026-11-27T09:01:13Z mellow-amber-wren cold-read → planning
- 2026-11-27T09:01:15Z mellow-amber-wren planning → todo
- 2026-11-27T09:01:26Z mellow-amber-wren: renumbered from TASK-JWXEWB
- 2026-11-27T09:25:36Z open-navy-toad todo → doing
- 2026-11-27T09:29:08Z open-navy-toad: wrote the plan
- 2026-11-27T09:29:52Z open-navy-toad: changed notes
- 2026-11-27T09:31:12Z open-navy-toad: changed notes
- 2026-11-27T09:37:24Z open-navy-toad: changed summary
- 2026-11-27T09:39:33Z open-navy-toad doing → review
- 2026-11-27T10:05:42Z sunny-amber-adder: changed notes; ticked acceptance criteria
- 2026-11-27T10:05:42Z sunny-amber-adder review → done
