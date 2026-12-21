---
title: '`chitty mr`: push the target and open or update its merge request'
status: done
labels:
  - epic:mr-workflow
depends_on:
  - TASK-10563
created: 2026-12-19
moved_from: TASK-NJSM3H
---

## Description

Design: `docs/plan/merge-requests.md`. Tickets landed on the target branch (`chitty target`) must reach upstream as a merge request (MR) into `main_branch`; today that is manual.

Add `chitty mr` for GitHub remotes:

- Tickets: compare the local branch tips; take those `done` on the target and not `done` (or absent) on `main_branch`. A pure function picks them.
- Fails, pushing nothing, when no target is recorded (naming `chitty target BRANCH`) or no ticket qualifies.
- Remote: `branch.<target>.remote` if set, else `origin`.
- Host from that remote's URL (HTTPS or SSH), via a pure function: `github.com` uses `gh`; other hosts fail, naming the host, before pushing. Every `gh` call names that remote's repository (`--repo`), never guessing from `origin`.
- Pushes the target to the same-named remote branch, without force.
- Draft (pure function): title is the ticket's title when there is one ticket, else the target branch name. Description has one entry per ticket in ID order: ID and title, then its `## Summary` if any.
- One open pull request from the target into `main_branch`: replace its title and description. None: open one. Several: fail. Prints the URL. Host-side edits are lost on the next run.
- Its `--help` says to run it only when the person or a ticket says to (help text, so the guides do not grow).
- Document it in `docs/plan/cli.md`; record these decisions in `docs/plan/merge-requests.md`.

Out of scope: GitLab (`TASK-10569`), editing the draft before use (`TASK-10565`), pushing without chitty's files (`TASK-10564`), an MCP tool, option flags.

## Acceptance Criteria

- [x] Tests in `tests/test_mr.py`, with a local bare repository as remote and a stub `gh` on `PATH` logging its arguments, show: with `main` and target `feature/x` diverged, `chitty mr` makes the remote `feature/x` equal the local tip and opens a pull request from `feature/x` into `main` for the remote's repository, with entries for a ticket only on `feature/x` and one `todo` on `main` but `done` on `feature/x`, not for one `done` on both; it prints the URL. With one open pull request listed by the stub, a rerun updates it and opens none.
- [x] A test in `tests/test_mr.py` shows that `branch.feature/x.remote` set to another remote makes `chitty mr` push there and name its repository in the `gh` calls.
- [x] Tests in `tests/test_mr.py` show `chitty mr` exits non-zero and leaves the remote unchanged when no target is recorded, when no ticket qualifies, and when the host is not `github.com` (the stub does not run); and exits non-zero without opening or updating when the stub lists two open pull requests.
- [x] Hypothesis property tests in `tests/test_mr.py` call the pure functions: for any target and main ticket sets with varied statuses, selection is exactly the IDs `done` on the target and not `done` on main; for any selected tickets (Markdown-like titles and optional summaries) the description has one entry per ticket in ID order containing its title and summary, and the title follows the one-versus-many rule; for generated HTTPS and SSH URLs, host detection picks `gh` with the right repository for `github.com` and fails for other hosts.

## Plan

Strengthen integration assertions for scoped create and exact rerun calls, and verify refusal cases leave remote refs unchanged with an advanced target and a local rewrite for the unsupported host. Run focused tests, formatting and checks, then hand off for review.

## Notes

### 2026-12-20T23:51:49Z honest-indigo-badger

Decided: identify the host from the configured remote URL rather than the rewritten transport URL, because Git URL rewrites may route a GitHub remote through a local test or mirror.

### 2026-12-21T00:08:41Z calm-indigo-crane

Review failed (tests): The integration tests do not establish several explicitly required outcomes.
1: fail - `test_publish_and_update` checks the repository only on the list call, not on create, and checks only the last call on rerun, so an additional create before edit would go unnoticed. Assert the create call's `--repo` and the exact calls on rerun. The test passes normally; a dry-run push fault makes it fail with missing remote ref.
2: pass - `test_alternate_remote_and_refusals` passes; forcing origin instead of the configured remote fails with missing alternate remote ref.
3: fail - The missing-target and no-qualifying-ticket cases never inspect the remote. The unsupported-host case compares the remote with the already-pushed local tip, so an extra push of that tip is invisible. In a detached HEAD worktree, inserting a push immediately before host validation still yielded `pytest -q tests/test_mr.py::test_alternate_remote_and_refusals`: 1 passed. The attempted push failed before host validation, and its error contained the expected host; the test did not distinguish that error. Assert remote state for each refusal, advance the local target before the unsupported-host case, and verify the actual rejection reason or otherwise detect any push attempt.
4: pass - `pytest -q tests/test_mr.py` passes; detached fault injections changing selection, reversing draft ordering, and reversing host acceptance each made the respective property test fail. `make check` passes.

### 2026-12-21T00:27:38Z brisk-ochre-toad

Review follow-up: strengthened exact gh call and remote-ref assertions. A fault injecting a push before host validation made test_alternate_remote_and_refusals fail on the changed remote ref; restored the implementation afterward.

### 2026-12-21T00:35:49Z witty-teal-yellowhammer

Reviewed: Integration and property coverage meets the criteria; earlier review findings are resolved. `make check` and `pytest -q tests/test_mr.py` pass (7 tests).
1: pass - `test_publish_and_update` verifies push, scoped create and exact rerun calls; a detached dry-run-push fault makes it fail with a missing remote ref.
2: pass - `test_alternate_remote_and_refusals` verifies the selected remote and repository; a detached dry-run-push fault makes it fail with a missing alternate ref.
3: pass - refusal tests verify remote refs and gh calls; a detached fault pushing before host validation makes `test_alternate_remote_and_refusals` fail on changed refs. Multiple PRs produce only a list call.
4: pass - selection, draft and repository Hypothesis tests pass; detached faults reversing selection, ordering and host acceptance respectively make all three tests fail.

## Summary

Implemented GitHub merge request publishing and strengthened integration coverage for repository scoping, exact update calls and refusal cases. make check and make test pass (2238 tests, 789 subtests). Premature-push fault injection fails the refusal test as intended.

## History

- 2026-12-19T20:52:48Z witty-umber-adder → to-plan
- 2026-12-19T20:55:09Z witty-umber-adder: renumbered from TASK-NJSM3H
- 2026-12-20T09:38:53Z plan-loop to-plan → planning
- 2026-12-20T09:40:08Z plan-loop: changed description, acceptance criteria
- 2026-12-20T09:40:20Z plan-loop: changed description, acceptance criteria
- 2026-12-20T09:40:25Z plan-loop planning → cold-read
- 2026-12-20T09:40:59Z plan-loop: cold read
- 2026-12-20T09:41:00Z plan-loop cold-read → planning
- 2026-12-20T09:41:24Z plan-loop: changed description, acceptance criteria
- 2026-12-20T09:41:25Z plan-loop planning → cold-read
- 2026-12-20T09:41:46Z plan-loop: cold read
- 2026-12-20T09:41:47Z plan-loop cold-read → planning
- 2026-12-20T09:42:03Z plan-loop: changed description, acceptance criteria
- 2026-12-20T09:42:04Z plan-loop planning → cold-read
- 2026-12-20T09:42:26Z plan-loop: cold read
- 2026-12-20T09:42:27Z plan-loop cold-read → planning
- 2026-12-20T09:42:44Z plan-loop: changed description, acceptance criteria
- 2026-12-20T09:43:19Z plan-loop: changed description, acceptance criteria
- 2026-12-20T09:43:24Z plan-loop: changed description, acceptance criteria
- 2026-12-20T09:43:25Z plan-loop planning → cold-read
- 2026-12-20T09:43:51Z plan-loop: cold read
- 2026-12-20T09:43:51Z plan-loop cold-read → planning
- 2026-12-20T09:43:57Z plan-loop: changed description, acceptance criteria
- 2026-12-20T09:43:57Z plan-loop planning → to-approve
- 2026-12-20T23:44:11Z human to-approve → todo
- 2026-12-20T23:44:44Z honest-indigo-badger todo → doing
- 2026-12-20T23:48:52Z honest-indigo-badger: ran work with agent_command
- 2026-12-20T23:49:09Z honest-indigo-badger: wrote the plan
- 2026-12-20T23:51:49Z honest-indigo-badger: changed notes
- 2026-12-20T23:57:56Z honest-indigo-badger: changed summary
- 2026-12-21T00:00:59Z honest-indigo-badger: changed owner
- 2026-12-21T00:00:59Z honest-indigo-badger doing → review
- 2026-12-21T00:06:51Z calm-indigo-crane: ran review with agent_command
- 2026-12-21T00:08:41Z calm-indigo-crane: changed acceptance criteria, notes
- 2026-12-21T00:08:41Z calm-indigo-crane review → doing
- 2026-12-21T00:23:40Z brisk-ochre-toad: ran work with agent_command
- 2026-12-21T00:23:55Z brisk-ochre-toad: wrote the plan
- 2026-12-21T00:27:38Z brisk-ochre-toad: changed notes, summary
- 2026-12-21T00:30:24Z brisk-ochre-toad: changed owner
- 2026-12-21T00:30:24Z brisk-ochre-toad doing → review
- 2026-12-21T00:34:05Z witty-teal-yellowhammer: ran review with agent_command
- 2026-12-21T00:35:49Z witty-teal-yellowhammer: changed notes; ticked acceptance criteria
- 2026-12-21T00:35:49Z witty-teal-yellowhammer review → done
