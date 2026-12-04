---
title: "Review worktree by hand: run the check"
status: todo
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10301
created: 2026-12-03
moved_from: TASK-G89X2S
---

## Description

`chitty run` runs the configured `check` before starting a reviewer. With `TASK-10301`, `chitty worktree task <ID>` prepares a `review` ticket's branch as `chitty run` does, except for the check. Run it there too, so a reviewer by hand does not have to remember it.

In `create_worktree` (`src/chitty/run.py`), for a `review` ticket and after setup succeeds, run `main_repo.config.check` with `run_logged("check", ...)`, the worktree and `command_timeout`, under the same run lock. With no `check` configured, skip it, as setup is skipped when unset.

Then refuse, in the form `TASK-10301` sets (`cannot prepare <ID> for review: ...; worktree: <path>`, exit 1, nothing on stdout, ticket unchanged):

- The check exits non-zero: `check exited with status <N>; output in .chitty/check.log`.
- The check times out or its command is missing: the runner's text for each (`_run_check`).
- The check passes but files are uncommitted (the runner's `_block_dirty_review` after the check): list them, in the same words as `TASK-10301`'s refusal.

Do not call `_run_check`: it edits the ticket.

Ctrl-C raises `RunInterrupted("check")`. Say in the command's help, `docs/plan/cli.md` and `README.md` that a review ticket also runs the check.

No property test: this only runs another program.

Out of scope: `chitty edit -s review` (`TASK-343`) and work-mode tickets.

## Acceptance Criteria

- [ ] Test `tests/test_review_worktree.py::test_runs_check_for_review`: with a `check` that writes a marker outside the repository, `chitty worktree task 1` on a `review` ticket exits 0, prints only the path, and the marker shows the check ran in the worktree after setup.
- [ ] Test `tests/test_review_worktree.py::test_refuses_on_check` (each case rewrites `check` in `chitty.toml` on `main` before branching; the timeout case also sets `command_timeout = 1` and `setup = "true"`), one case each for a check that exits 3, a missing command, a timeout, and a check that leaves an untracked file. Each exits 1 with empty stdout; stderr has `cannot prepare TASK-1 for review`, the worktree path and, in turn, `status 3`, `not found`, `timed out`, the file's name; the ticket is still `review`. With `run_logged` replaced to raise `KeyboardInterrupt` for the check, the command exits 130.
- [ ] Regression tests: a new `tests/test_review_worktree.py::test_no_check` (one case each for a `review` ticket with the `check` line removed from `chitty.toml` and a `todo` ticket with a failing one: both exit 0), the rest of that file and `tests/test_worktree_command.py` pass, and `make check` passes.

## History

- 2026-12-03T23:36:02Z plan-loop → planning
- 2026-12-03T23:36:15Z plan-loop planning → cold-read
- 2026-12-03T23:38:57Z plan-loop: changed description, acceptance criteria
- 2026-12-03T23:38:57Z plan-loop cold-read → planning
- 2026-12-03T23:39:05Z plan-loop planning → to-approve
- 2026-12-03T23:39:12Z plan-loop: renumbered from TASK-G89X2S
- 2026-12-04T09:11:18Z human: changed owner
- 2026-12-04T09:11:18Z human to-approve → todo
