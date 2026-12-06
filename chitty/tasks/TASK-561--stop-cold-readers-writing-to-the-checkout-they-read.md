---
title: Stop cold readers writing to the checkout they read
status: done
labels:
  - epic:TASK-284
depends_on:
  - TASK-558
created: 2026-11-22
---

## Description

On 2026-11-21 a cold reader probing `chitty archive` with no ID ran it in the main checkout and moved 112 done tickets into `chitty/tasks/archive/` before it was killed. The cold-read guide says to make no Chitty writes, but nothing enforces it. `TASK-558` adds `CHITTY_READ_ONLY=1`, which makes every Chitty write refuse. This ticket makes cold readers run with it.

Changes:

- `cold_read` in `src/chitty/run.py` (behind `chitty cold-read`) sets `CHITTY_READ_ONLY=1` in the environment it passes to the reader process.
- `src/chitty/roles/cold-read.md`: replace the bullet "Run no Chitty writes (`add`, `edit`, `note`, `fix`, etc.)." with one saying to put `CHITTY_READ_ONLY=1` before every `chitty` command, so a slip is refused. This covers readers started by hand (the `.claude/agents/cold-reader.md` agent, or a Pi prompt), which `chitty cold-read` does not start. Same length, so the guide does not grow. Do not add a test for this wording.

Out of scope: the read-only mode itself (`TASK-558`); non-Chitty writes such as `git` commands; a `chitty archive` killed mid-run leaving files moved and uncommitted (only a kill can do that, and `git status` shows it).

No property test: the reader is an external process and the change is one fixed variable; `TASK-558` owns the property over every write command.

## Acceptance Criteria

- [x] Add a module-level pytest function `tests/test_cold_read_command.py::test_reader_runs_read_only` beside the existing class, using the `cli` fixture from `tests/conftest.py`: add `TASK-1` in `cold-read`, then configure `cold_read_command` as a Python reader script that runs `chitty note TASK-1 probe`, records its exit status and output to a file, and exits 0. After `chitty cold-read TASK-1`, the recorded status is non-zero, the recorded output names `CHITTY_READ_ONLY`, and every file under `chitty/` is byte-for-byte unchanged. It fails without the change, because the note succeeds.

## Plan

Add an end-to-end reader subprocess test and verify it fails before the fix; set the read-only environment for cold readers, update the manual-reader guide, then run formatting and checks.

## Notes

### 2026-12-06T02:51:11Z plucky-dusky-falcon

Before the fix, test_reader_runs_read_only failed as expected: the probe note exited 0.

### 2026-12-06T03:06:31Z brisk-hazel-vole

Reviewed:
1: pass - `.venv/bin/pytest -q tests/test_cold_read_command.py::test_reader_runs_read_only` passes; on the merge base with the test applied, `PYTHONPATH="$dir/src:$dir" .venv/bin/python -m pytest -q tests/test_cold_read_command.py::test_reader_runs_read_only` failed with `assert 0 != 0` as the note succeeded. `make check` passes. The reader environment and manual guide set read-only as specified.

## Summary

Cold readers now inherit CHITTY_READ_ONLY=1; the manual guide instructs the same. The subprocess test confirms a note is refused and ticket files remain unchanged. The test failed before the fix and passes after it; make check passes.

## History

- 2026-11-22T09:47:34Z friendly-jade-stoat → backlog
- 2026-11-22T09:47:34Z friendly-jade-stoat: changed notes
- 2026-11-22T09:51:03Z friendly-jade-stoat: changed dependencies, notes
- 2026-11-30T20:31:06Z sunny-bronze-yellowhammer: changed labels
- 2026-12-01T16:41:29Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T14:13:08Z plan-loop: changed owner
- 2026-12-02T14:13:08Z plan-loop to-plan → planning
- 2026-12-02T14:14:06Z plan-loop: replaced notes; changed description
- 2026-12-02T14:14:18Z plan-loop: changed acceptance criteria
- 2026-12-02T14:14:18Z plan-loop planning → cold-read
- 2026-12-02T14:15:17Z plan-loop: changed acceptance criteria
- 2026-12-02T14:15:17Z plan-loop cold-read → planning
- 2026-12-02T14:15:19Z plan-loop planning → to-approve
- 2026-12-05T23:26:25Z human: changed owner
- 2026-12-05T23:26:25Z human to-approve → todo
- 2026-12-06T02:47:24Z plucky-dusky-falcon todo → doing
- 2026-12-06T02:50:48Z plucky-dusky-falcon: wrote the plan
- 2026-12-06T02:51:11Z plucky-dusky-falcon: changed notes
- 2026-12-06T02:51:38Z plucky-dusky-falcon: changed summary
- 2026-12-06T02:59:57Z plucky-dusky-falcon: changed owner
- 2026-12-06T02:59:57Z plucky-dusky-falcon doing → review
- 2026-12-06T03:06:31Z brisk-hazel-vole: changed notes; ticked acceptance criteria
- 2026-12-06T03:06:31Z brisk-hazel-vole review → done
