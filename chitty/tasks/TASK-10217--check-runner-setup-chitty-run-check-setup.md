---
title: "Check runner setup: `chitty run --check-setup`"
status: done
labels:
  - epic:TASK-10260
created: 2026-12-02
---

## Description

Before the first `chitty run`, the setup guide asks an agent to make a throwaway worktree by hand, run `setup` and `check` in it, and remove it. In `tiro` the first attempt failed (`No rule to make target 'install'`) because the new Makefile was not committed. One command should do this step and point out uncommitted files. It starts no agent and changes no ticket.

Add `chitty run --check-setup`. It may be combined only with `--agent NAME`; any other option or forwarded argument is a usage error. It works from any checkout and uses the main checkout's config.

Add `check_setup(repo: Repo, agent: str | None) -> None` to `src/chitty/run.py`, with no changes to `run()`. In order, it:

1. opens `Repo.open(git.main_checkout(repo.root))`, as `create_worktree` does, and calls `_preflight` and `_agent_setting` (which refuses an unknown `--agent`). It does not call `refresh_setup`, which writes and commits;
2. if `git.uncommitted_paths` of the main checkout is not empty, prints a warning to stderr that lists the paths and says the worktree will not contain them, then carries on. It warns rather than refuses because Chitty cannot know which files the commands need (`docs/plan/direction.md`, 2026-11-23);
3. prunes stale worktree registrations, then adds a detached worktree at `main_branch`, in a new uniquely named directory under the main checkout's `.worktrees/`;
4. runs `setup`, then `check`, each with `run_logged` and `command_timeout`;
5. removes the worktree with `--force` in a `finally`, so also after failure, timeout or interrupt.

If a command fails, print `.chitty/check.log` from that worktree to stderr before removal. Do not use `_setup`: its errors point at that log, which is then gone, as does `CommandTimedOut`. Catch `FileNotFoundError` and `CommandTimedOut`, check the returned status, and raise a `ChittyError` naming the phase, the command, and the exit status, timeout or missing executable. A `KeyboardInterrupt` becomes `RunInterrupted(<phase>)`. Interrupts exit 130, as `chitty run` does. On success the command prints one line to stdout and exits 0.

Describe the option in `README.md` and `docs/plan/next-action-and-runner.md`.

No property: these are fixed cases around Git and external processes.

Out of scope: validating the agent command beyond `_preflight` and `_agent_setting` (a later ticket); running `landing_check`; inspecting Pi's extension directory; the setup guide; a public detached kind of `chitty worktree` (`TASK-10290`); MCP.

## Acceptance Criteria

- [ ] New test `tests/test_check_setup.py::test_check_setup_passes`, run from the main checkout and from a linked worktree: `setup` and `check` each record their working directory in a file outside the repository. The command exits 0, both directories are the same one under the main checkout's `.worktrees/`, `fake-agent` was never invoked, and branches, `git worktree list`, `HEAD` of `main` and the main checkout's `git status` are the same as before.
- [ ] New test `tests/test_check_setup.py::test_check_setup_fails`, with cases: `setup` exits 3 after printing a marker, `check` exits 3 after printing a marker, `check` times out (`command_timeout = 1`), and `setup` names a missing executable. Each exits non-zero, names the cause, starts no agent, and leaves `git worktree list` unchanged; the two marker cases print the marker on stderr.
- [ ] New test `tests/test_check_setup.py::test_check_setup_warns_about_uncommitted_files`: with `setup` running a script that exists only as an untracked file, the command names that file in a warning on stderr and exits non-zero; with an unrelated untracked file and working commands, it warns and exits 0.
- [ ] New test `tests/test_check_setup.py::test_check_setup_options`: combining `--check-setup` with each of `--ticket 1`, `--owner x`, `--errors`, `--loop`, `--mode work` and `-- --model x` is a usage error and runs neither command. With no default `agent_command`, `--agent NAME` for a configured name (a `fake-agent` command with placeholders) succeeds and no `--agent` or an unknown name fails, naming the problem. Regression tests: `tests/test_worktree_command.py` pass.

## Plan

Add an isolated detached-worktree setup checker using existing runner and Git helpers, wire strict CLI option validation, and cover success, failures, warnings and options with real Git integration tests. Document the command and run formatting and checks.

## Notes

### 2026-12-03T23:59:52Z zesty-dusky-zander

Reviewed: implementation and complete diff checked; make check and 36 focused tests pass.
1: pass - test_check_setup_passes passes for both checkouts; on merge-base with branch tests and PYTHONPATH=src, both fail with no next ticket.
2: pass - test_check_setup_fails passes all four cases; on merge-base all four fail with no next ticket rather than expected exit 1.
3: pass - test_check_setup_warns_about_uncommitted_files passes; on merge-base it fails with no next ticket rather than expected exit 1.
4: pass - test_check_setup_options, test_check_setup_named_agent and test_worktree_command.py pass; on merge-base five non-loop option cases and named-agent test fail; the loop case hung until timeout because the old runner enters its loop. Command: pytest -q tests/test_check_setup.py with branch tests and merge-base src on PYTHONPATH.

## Summary

Added disposable detached-worktree runner setup validation, strict option handling, failure logs and cleanup, integration tests, and documentation. Verified make check and 36 focused tests including worktree regressions.

## History

- 2026-12-02T15:48:18Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:18Z kind-ebony-gannet: changed notes
- 2026-12-02T17:14:25Z kind-ebony-gannet: changed labels
- 2026-12-03T19:43:55Z kind-ebony-gannet backlog → to-plan
- 2026-12-03T20:09:00Z plan-loop: changed owner
- 2026-12-03T20:09:00Z plan-loop to-plan → planning
- 2026-12-03T20:10:23Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-03T20:10:26Z plan-loop planning → cold-read
- 2026-12-03T20:10:45Z plan-loop cold-read → planning
- 2026-12-03T20:10:47Z plan-loop: changed description, acceptance criteria
- 2026-12-03T20:11:00Z plan-loop planning → cold-read
- 2026-12-03T20:12:15Z plan-loop cold-read → planning
- 2026-12-03T20:12:18Z plan-loop: changed description, acceptance criteria
- 2026-12-03T20:12:22Z plan-loop planning → to-approve
- 2026-12-03T20:12:46Z plan-loop to-approve → planning
- 2026-12-03T20:12:49Z plan-loop planning → cold-read
- 2026-12-03T20:14:23Z plan-loop cold-read → planning
- 2026-12-03T20:14:26Z plan-loop: changed description
- 2026-12-03T20:14:30Z plan-loop: changed acceptance criteria
- 2026-12-03T20:14:34Z plan-loop planning → to-approve
- 2026-12-03T22:55:54Z human: changed owner
- 2026-12-03T22:55:54Z human to-approve → todo
- 2026-12-03T23:48:12Z brisk-quartz-falcon todo → doing
- 2026-12-03T23:49:54Z brisk-quartz-falcon: wrote the plan
- 2026-12-03T23:52:29Z brisk-quartz-falcon: changed summary
- 2026-12-03T23:53:55Z brisk-quartz-falcon doing → review
- 2026-12-03T23:59:52Z zesty-dusky-zander: changed notes
- 2026-12-03T23:59:52Z zesty-dusky-zander review → done
