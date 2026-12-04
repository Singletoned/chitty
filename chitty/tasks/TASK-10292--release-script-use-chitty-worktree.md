---
title: "Release script: use `chitty worktree`"
status: todo
labels:
  - epic:TASK-10260
depends_on:
  - TASK-10290
created: 2026-12-03
moved_from: TASK-R77BFM
---

## Description

The person decided (2026-12-03) that everything that creates a worktree should use `chitty worktree`. `scripts/release.sh` runs `git worktree add --detach` on `.worktrees/release` at `main`, then `make install`. Use `chitty worktree detached release --at main` (`TASK-10290`) for both. It makes `.worktrees/detached-release` and runs the configured `setup`, here `make install`.

In `scripts/release.sh`:

- Set `worktree` to `$root/.worktrees/detached-release`. Keep the refusal when it exists, before the command runs.
- Replace `git worktree add` and the `make install` line with `chitty worktree detached release --at main`. Run a bare `chitty`: `make release` puts the checkout's `.venv/bin` first on `PATH`. Without a `.venv`, an older global `chitty` refuses `detached` and the release stops, which is loud enough.
- Set the `EXIT` trap after that refusal and before the command, so a failed or interrupted setup is cleaned up as now. The trap must do nothing when the directory does not exist, and must keep the script's exit status when removal succeeds.
- If the command fails, print `$worktree/.chitty/check.log` when it exists, because the trap deletes it and the release log must hold all output. Then print a line starting `release:` (`scripts/report_release_failure.py` sends that line to Sump) and exit 1.
- Keep `unset VIRTUAL_ENV` and the `UV_PROJECT_ENVIRONMENT` export after `cd`: the script's own `uv run` needs them. `setup` needs no special environment, because the `Makefile` sets both for `make install`.
- Update the steps in the comment at the top.

In `tests/test_release_script.py`, the fixture repository has no `chitty.toml` and no `chitty` on `PATH`. Give it both: a committed `chitty.toml` whose `setup` each test can replace, and in the fixture's `bin` a wrapper named `chitty` that calls `chitty.cli:main` (there is no `chitty.__main__`; `PYTHONPATH` already names this checkout's `src`). Make the fake `uv` record `VIRTUAL_ENV` and `UV_PROJECT_ENVIRONMENT`. Change the existing assertions about `.worktrees/release` to the new path, or they pass whatever happens.

`make release` still runs only from the main checkout. Out of scope: `scripts/release_version.py` (`TASK-10318`), `scripts/mutate.py` (`TASK-10293`) and the rest of the release steps.

No property test: the script mainly runs other programs.

## Acceptance Criteria

- [ ] Test `tests/test_release_script.py::test_chitty_sets_up_the_release_worktree`, with the script's environment exporting `VIRTUAL_ENV` and `UV_PROJECT_ENVIRONMENT` paths outside the worktree, the fixture's `Makefile` `install` target failing, and a `setup` that records its directory and `HEAD`. The release succeeds; `setup` ran once, in `.worktrees/detached-release` at `main`'s commit, on no branch; the `uv` that runs `release_version.py` sees `UV_PROJECT_ENVIRONMENT` as that worktree's `.venv` and no `VIRTUAL_ENV`; the worktree is gone afterwards.
- [ ] Test `tests/test_release_script.py::test_failed_setup_is_logged_and_removes_the_worktree`: with a `setup` that prints a line and exits 1, the script exits non-zero; that line is in the release log; the one Sump call has a message starting `make release failed: release:`; `git worktree list` has no release worktree; no tag is made and `origin/main` is unchanged.
- [ ] Test `tests/test_release_script.py::test_existing_release_worktree_is_kept`: with a worktree already at `.worktrees/detached-release` holding an untracked file, the script exits non-zero and names the path on stderr, the file is still there, and `setup` did not run. Regression tests: the rest of that file passes, its `.worktrees/release` assertions changed to the new path.

## History

- 2026-12-03T15:33:08Z plan-loop → to-plan
- 2026-12-03T15:33:23Z plan-loop: renumbered from TASK-R77BFM
- 2026-12-03T23:27:30Z plan-loop: changed owner
- 2026-12-03T23:27:30Z plan-loop to-plan → planning
- 2026-12-03T23:28:49Z plan-loop: changed description, acceptance criteria
- 2026-12-03T23:28:49Z plan-loop planning → cold-read
- 2026-12-03T23:30:08Z plan-loop: changed description
- 2026-12-03T23:30:08Z plan-loop cold-read → planning
- 2026-12-03T23:30:11Z plan-loop planning → to-approve
- 2026-12-04T09:05:05Z human: changed owner
- 2026-12-04T09:05:05Z human to-approve → todo
