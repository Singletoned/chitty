---
title: 'Coverage floor: `make test` fails when coverage falls'
status: todo
labels:
  - epic:TASK-10152
created: 2026-12-12
moved_from: TASK-TW7YST
---

## Description

Decided with the person, 2026-12-12: report test coverage on every `make test`, and never let it go down after a ticket. The rule is: fail when the total percentage is below the newest recorded baseline on `main`. Measured 2026-12-12: coverage adds about 2 s to a 155 s `make test`; two runs matched to the line, so exact comparison is safe.

Change the `test` target in `Makefile`, in one shell chain joined by `&&` (`$tree` must reach the last step): `coverage erase`, then `COVERAGE_ROOT=$(CURDIR) uv run coverage run -m pytest ...` with the current arguments (as `thorough` does), `coverage combine -q`, `coverage json -q -o tmp/coverage.json`, then `uv run python -m chitty_dev.coverage_floor "$tree" tmp/coverage.json`.

New module `src/chitty_dev/coverage_floor.py`:

- A record's key is `<src>-<tests>`: the hashes of the `src` and `tests` subtrees of a tree (`git rev-parse <tree>:src <tree>:tests`). Ticket edits, such as a reviewer's note, so do not change it. Changes to coverage settings or test arguments alone do not change it either; accepted. Records are `chitty/coverage/<key>.json` under `git rev-parse --path-format=absolute --git-common-dir`, holding the `totals` object of `coverage json`.
- `baseline(keys: Iterable[str], records: pathlib.Path) -> tuple[str, float] | None`: the first key, in order, with a record, and its `percent_covered`; else `None`.
- `passes(current: float, base: tuple[str, float] | None) -> bool`: true when `base` is `None` or `current >= base[1]`.
- `main(tree, coverage_json)`: looks for the baseline among the keys of the trees from `git log --first-parent --format=%T main`, or none without a `main` branch. If `passes`, writes the record for `tree`'s key; else exits non-zero, printing both totals unrounded, and writes nothing. Always prints one line: the total to two decimals, and the baseline's total, or "no baseline".

The runner's check after rebasing, before review, records the code that then lands, so later tickets compare with it. With no baseline (before the first record, in the Linux check and in CI) it passes and says so.

Add a short "Coverage floor" section to `scripts/README.md`. Out of scope: `make thorough`, per-file reports, and a committed floor (parallel tickets would conflict).

## Acceptance Criteria

- [ ] `tests/test_coverage_floor.py::test_baseline_properties` (new, Hypothesis): for any list of keys and any subset with records holding any `percent_covered`, `baseline` returns the first listed key with a record and its percentage, or `None`. For any finite totals, `passes` is true exactly when there is no baseline or the current total is at least the baseline's.
- [ ] `tests/test_coverage_floor.py::test_floor` (new), in a temporary Git repository with `src/` and `tests/`, running the module with `sys.executable`: with no `main` branch, a tree at 90.0 passes and prints "no baseline". Commit it as `main`, then a recorded `src/` change at 92.0, then a ticket-file change. A new `src/` tree at 91.995 then exits non-zero, prints `91.995` and `92.0`, and writes no record; at 92.0 it passes.
- [ ] `make test` in this worktree prints the coverage line and writes a record under the Git common dir's `chitty/coverage/`. This checks only the wiring; do not write records into the shared directory to force a failure.

## History

- 2026-12-12T22:54:13Z plan-loop → planning
- 2026-12-12T22:54:25Z plan-loop planning → cold-read
- 2026-12-12T22:54:58Z plan-loop: cold read
- 2026-12-12T22:54:59Z plan-loop cold-read → planning
- 2026-12-12T22:55:19Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:55:20Z plan-loop planning → cold-read
- 2026-12-12T22:55:47Z plan-loop: cold read
- 2026-12-12T22:55:48Z plan-loop cold-read → planning
- 2026-12-12T22:56:07Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:56:10Z plan-loop planning → cold-read
- 2026-12-12T22:56:34Z plan-loop: cold read
- 2026-12-12T22:56:34Z plan-loop cold-read → planning
- 2026-12-12T22:56:42Z plan-loop: changed description
- 2026-12-12T22:56:48Z plan-loop: changed acceptance criteria
- 2026-12-12T22:56:51Z plan-loop planning → cold-read
- 2026-12-12T22:57:14Z plan-loop: cold read
- 2026-12-12T22:57:15Z plan-loop cold-read → planning
- 2026-12-12T22:57:25Z plan-loop: changed description
- 2026-12-12T22:57:27Z plan-loop: changed acceptance criteria
- 2026-12-12T22:57:35Z plan-loop: changed description
- 2026-12-12T22:57:38Z plan-loop planning → cold-read
- 2026-12-12T22:58:23Z plan-loop: cold read
- 2026-12-12T22:58:23Z plan-loop cold-read → planning
- 2026-12-12T22:58:44Z plan-loop: changed description, acceptance criteria
- 2026-12-12T22:58:47Z plan-loop planning → cold-read
- 2026-12-12T22:59:22Z plan-loop: cold read
- 2026-12-12T22:59:23Z plan-loop cold-read → planning
- 2026-12-12T22:59:30Z plan-loop: changed description
- 2026-12-12T22:59:34Z plan-loop planning → cold-read
- 2026-12-12T23:00:03Z plan-loop: cold read
- 2026-12-12T23:00:04Z plan-loop cold-read → planning
- 2026-12-12T23:00:13Z plan-loop: changed description
- 2026-12-12T23:00:14Z plan-loop: changed acceptance criteria
- 2026-12-12T23:00:17Z plan-loop planning → cold-read
- 2026-12-12T23:00:47Z plan-loop: cold read
- 2026-12-12T23:00:48Z plan-loop cold-read → planning
- 2026-12-12T23:01:00Z plan-loop planning → to-approve
- 2026-12-12T23:01:08Z plan-loop: renumbered from TASK-TW7YST
- 2026-12-14T18:24:14Z zesty-ochre-toad: changed owner
- 2026-12-14T20:47:47Z human to-approve → todo
