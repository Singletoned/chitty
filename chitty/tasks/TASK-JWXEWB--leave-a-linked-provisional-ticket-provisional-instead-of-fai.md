---
title: Leave a linked provisional ticket provisional instead of failing bare renumbering
status: cold-read
priority: high
depends_on:
  - TASK-10068
created: 2026-11-27
provisional: true
---

## Description

### Why

Decided (the person, 2026-11-27): a ticket that cannot be renumbered is not an error. Today, when a ticket Chitty will not rewrite links to a provisional ticket, `Repo._plan_provisional_renumbering` (`src/chitty/store.py`) raises `cannot renumber <old>: <id> links to it in <field>` (`_guard_untouched_disk_links`, `_guard_ref_links`), and nothing is renumbered. In the runner's landing (`_renumber_and_fast_forward`, `src/chitty/run.py`) that puts a reviewed ticket in `error`; on 2026-11-26 it put eight there. `TASK-10068` makes this rarer; this ticket makes it harmless.

### Change

With `candidates is None` (bare `chitty renumber` and landing), a selected provisional ticket that any untouched ticket links to (`parent` or `depends_on`, the links the two guards find today) is left out: it keeps its provisional ID, and the rest are renumbered as if it were not selected. Explicit candidates (`chitty renumber PATH`, via `_renumber_candidates((task_id,))`) still raise as today.

- `_plan_provisional_renumbering` returns a third value, `skipped: tuple[str, ...]`, one message per left-out ticket in `TaskId` order: `<old>: <id> links to it in <field>`, using its first link in today's scan order (disk files, then refs). Turn the two guards into helpers that return every blocking link instead of raising on the first; with explicit candidates, raise today's message for the first one.
- `renumber_provisional()` returns a frozen dataclass `ProvisionalRenumbering(changes: tuple[Change, ...], skipped: tuple[str, ...])` in `store.py`. When every candidate is skipped it writes nothing.
- Bare `chitty renumber` (`src/chitty/cli.py`) prints `not renumbered <message>` on stderr for each skipped ticket, before its other output, and exits 0. `--json` stdout is unchanged (the renumbered tickets).
- `_renumber_and_fast_forward` prints the same `not renumbered <message>` lines on stderr, then fast-forwards as usual.
- Update the bare-`renumber` entry in `docs/plan/cli.md`.

Callers that unpack `_plan_provisional_renumbering` or use `renumber_provisional()` as a tuple (tests in `tests/test_provisional_link_guard.py` and `tests/test_renumber_provisional.py`) change to the new shapes. `TASK-WPDMDY` (reviewed, not landed) adds `renumber_all`, which extends its changes with `renumber_provisional()`; whichever lands second adapts it.

Out of scope: rewriting links in tickets read from refs; explicit `chitty renumber PATH`.

No property test: the link placements are a small fixed set (unconfigured disk file, stale disk copy, branch-only ticket, branch adds the link), each already a fixture in `tests/test_provisional_link_guard.py`.

## Acceptance Criteria

- [ ] In `tests/test_provisional_link_guard.py`, `check_refusal` and `check_ref_link` no longer expect a `ChittyError`: `_plan_provisional_renumbering(None)` returns a mapping without the linked ID (in the unconfigured case `TASK-AAAAAA` is still renumbered and `TASK-BAAAAA` is not), `skipped` equals the one message (for example `("TASK-BAAAAA: OTHER-1 links to it in depends_on",)`), and the repository state is unchanged. Fails today: the planner raises.
- [ ] A new test in `tests/test_renumber_provisional.py` builds the unconfigured-context case on `main` (provisional `TASK-AAAAAA` and `TASK-BAAAAA`; `chitty/other/OTHER-1--x.md` with `depends_on: [TASK-BAAAAA]`, all committed) and runs bare `chitty renumber`: it exits 0, stdout has one `renumbered TASK-AAAAAA -> ...` line, stderr contains `not renumbered TASK-BAAAAA: OTHER-1 links to it in depends_on`, and `TASK-BAAAAA` keeps its file and `provisional: true`. Fails today: it exits 1 and renumbers nothing.
- [ ] Regression test: with the same fixture, `_plan_provisional_renumbering((TaskId.parse("TASK-BAAAAA"),))` still raises `cannot renumber TASK-BAAAAA: OTHER-1 links to it in depends_on`. `make check` passes.

## History

- 2026-11-27T08:59:40Z mellow-amber-wren → planning
- 2026-11-27T08:59:51Z mellow-amber-wren: changed acceptance criteria
- 2026-11-27T08:59:54Z mellow-amber-wren planning → cold-read
