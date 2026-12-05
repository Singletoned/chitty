---
title: 'Plan loop resume: recreate a missing worktree'
status: done
labels:
  - epic:TASK-10260
created: 2026-12-04
moved_from: TASK-YCXB4Z
---

## Description

`scripts/plan_loop.py` resumes an agent session with `cwd` set to the plan worktree saved in the record (`var/plan-loop/<ID>.yaml`). `resume()` then fails with `FileNotFoundError` and `resume_answered()` raises `ValueError` ("Missing cwd") when that worktree is gone. `TASK-10306` will make `chitty run` remove landed `plan/` worktrees, so the loop must recreate a missing worktree before resuming.

Add `restore_cwd(data, create)` to `scripts/plan_loop.py`. When `Path(data["cwd"])` is a directory, it does nothing. Otherwise it calls `create(data["id"])`, which returns a `Path`, and raises `ValueError` naming both paths if that path is not `Path(data["cwd"])` or is not a directory afterwards.

`resume()` and `resume_answered()` call it before starting the agent. Their `create` runs `Path(sys.executable).parent / "chitty"` (as `run()` does) with `worktree_arguments(task_id)`, in `main_checkout(env)`, with `check=True`, and returns `Path` of its printed path without the trailing newline. Drop the "Missing cwd" check that `restore_cwd` replaces.

The path is the same as before, so the agent finds its session again. The new worktree is a fresh checkout of `main`: unlanded commits or files from the old one are not recovered.

Out of scope: a worktree that is missing while its branch still exists; `chitty worktree` already refuses that loudly.

## Acceptance Criteria

- [x] `tests/test_plan_loop.py::test_restore_cwd`, a property test with Hypothesis, builds its temporary directory inside the test body (`tempfile`, not the `tmp_path` fixture). It varies the ticket ID (valid IDs such as `TASK-<n>`; the fake `create` does not build paths from it), whether `cwd` exists, and whether the fake `create` makes and returns the saved path, a different path, or the saved path without making it. It shows: an existing `cwd` never calls `create`; a missing one calls it once with the ticket ID; any result other than the saved path, made as a directory, raises `ValueError`.
- [x] The diff shows `resume()` and `resume_answered()` each calling `restore_cwd` before they start the agent, and `rg "Missing cwd" scripts/plan_loop.py` prints nothing.

## Plan

Add and property-test worktree restoration, then invoke it before both resume paths using the existing worktree CLI and main checkout.

## Notes

### 2026-12-04T20:22:12Z zesty-navy-crane

The new property test failed before the fix because restore_cwd did not exist; it passes after implementation.

### 2026-12-04T20:27:19Z golden-khaki-zander

Reviewed: Plan worktrees are restored before resuming.
1: pass - The Hypothesis test covers the requested cases; `.venv/bin/python -m pytest tests/test_plan_loop.py -q` passed 21 tests. Applying the test to the merge base and running `python -m pytest tests/test_plan_loop.py::test_restore_cwd -q` failed with `AttributeError: module 'scripts.plan_loop' has no attribute 'restore_cwd'`.
2: pass - The diff calls `restore_cwd` before both agent subprocesses; `rg 'Missing cwd' scripts/plan_loop.py` found nothing. `make check` passed.

### 2026-12-05T23:19:57Z upbeat-ginger-stoat

2026-12-05 plan-loop trial: at 22:25:23 UTC, `chitty run --loop --mode plan` stopped with exit 1 (Sump event `e34d792fdb5e4efebbd38b89efc4de47`). The terminal traceback showed `restore_cwd` expected `plan-loop-task-10269` from the record but created `plan-loop-task-10315` from the current ticket ID. The follow-up fix `166ca9beb` is on `main` and recreates the saved path; the restarted loop successfully resumed `TASK-10315` at 23:18 UTC. No separate repair ticket needed.

## Summary

Restores a missing plan worktree before either resume path and validates the returned path. Property test covers existing, restored, wrong and missing directories; plan-loop tests and make check pass.

## History

- 2026-12-04T09:22:04Z plan-loop → planning
- 2026-12-04T09:22:33Z plan-loop planning → cold-read
- 2026-12-04T09:23:56Z plan-loop cold-read → planning
- 2026-12-04T09:24:05Z plan-loop: changed description, acceptance criteria
- 2026-12-04T09:24:05Z plan-loop planning → cold-read
- 2026-12-04T09:24:58Z plan-loop cold-read → planning
- 2026-12-04T09:25:02Z plan-loop: changed description, acceptance criteria
- 2026-12-04T09:25:02Z plan-loop planning → to-approve
- 2026-12-04T09:25:23Z plan-loop: renumbered from TASK-YCXB4Z
- 2026-12-04T19:57:33Z human: changed owner
- 2026-12-04T19:57:33Z human to-approve → todo
- 2026-12-04T20:19:21Z zesty-navy-crane todo → doing
- 2026-12-04T20:21:22Z zesty-navy-crane: wrote the plan
- 2026-12-04T20:22:12Z zesty-navy-crane: changed notes, summary
- 2026-12-04T20:23:57Z zesty-navy-crane doing → review
- 2026-12-04T20:27:19Z golden-khaki-zander: changed notes; ticked acceptance criteria
- 2026-12-04T20:27:19Z golden-khaki-zander review → done
- 2026-12-05T23:19:57Z upbeat-ginger-stoat: changed notes
