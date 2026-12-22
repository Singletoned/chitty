---
title: '`chitty init` moves tickets from old folders into `chitty/tasks/`'
status: done
labels:
  - needs-minor
depends_on:
  - REQ-1
created: 2026-12-21
moved_from: TASK-H66BJF
---

## Description

Repositories set up before contexts were removed (`TASK-262`) keep tickets in old folders such as `chitty/human/` and `chitty/backlog/`. `chitty next` and `chitty run` never select them, and Chitty carries code only to read them. On 2026-12-21 at least eight other repositories still had some.

Make `init_repo` in `src/chitty/store.py` move them. The automatic setup upgrade and `chitty run` already call it, so most repositories move without a human step.

It takes the ticket files in every folder on disk directly under `chitty/` except `tasks`, and in that folder's `archive/`:

- Active tickets move to `chitty/tasks/` and archived ones to `chitty/tasks/archive/`. File names and IDs stay the same, so references still resolve.
- Each moved ticket's prefix joins the top-level `old_prefixes`, unless it is the current prefix or already there. Chitty already supports old-prefix tickets, including their branches.
- An open, active ticket from `chitty/human/` with no owner gets `owner: human`, so that `chitty run` does not start it. Open means not `done` or `dropped`.
- Folders left empty are removed.

Rules for safety:

- The changes go in init's existing setup commit, and init lists the changed paths as now.
- If two files would end up at the same path, init refuses and names both.
- If init fails before its commit completes, files, folders and the Git index stay as they were.
- Where Chitty checks for uncommitted setup files (`_dirty_setup_files`), changed or untracked files in the old folders count too, with the same results. So nobody's unfinished edits are committed. Without `autocommit` there is no such check and no commit, as now.

Update `docs/plan/config.md`, `ids.md`, `layout.md` and `docs/reference.md`, which say these tickets stay in their folders.

Out of scope: removing the code that reads other folders (a later ticket), and folders that exist only on a branch.

## Acceptance Criteria

- [x] A Hypothesis property test in `tests/test_init_moves_old_folders.py` runs init on current-format tickets with varied folders, prefixes, statuses, owners, and active or archived places. If two files would share a path, init refuses and changes nothing. Otherwise every ticket is in the matching `chitty/tasks/` folder, none is lost or added, content differs only by the owner rule, `old_prefixes` gains exactly the moved prefixes, and a second init changes nothing.
- [x] `tests/test_init_moves_old_folders.py::test_upgrade_moves_and_commits`: with `autocommit = true`, an older `chitty_version`, `HUMAN-1` (`todo`, no owner), archived `HUMAN-2`, and `TASK-1` depending on `HUMAN-1`, `chitty note TASK-1 x` moves and commits both `HUMAN-` files and leaves a clean working tree. `chitty show HUMAN-1` and `chitty check` succeed, and `chitty next` does not select `HUMAN-1`.
- [x] `tests/test_init_moves_old_folders.py::test_failed_commit_restores_everything`: when the Git commit fails after the moves, files, folders, commits and the index, including an unrelated staged change, are as before.
- [x] `tests/test_init_moves_old_folders.py::test_uncommitted_ticket_is_not_moved`: with `autocommit = true`, an older `chitty_version` and an uncommitted edit in `chitty/human/`, `chitty init` refuses naming the path, `Repo.refresh_setup` (used by `chitty run`) refuses too, and a write to another ticket succeeds with a warning. The edited ticket is neither moved nor committed.

## Plan

Strengthen the failing-commit hook to record that both legacy tickets have moved before it rejects the commit; verify the test fails on the merge base and passes on this branch, then run checks and hand off for review.

## Notes

### 2026-12-21T23:19:21Z vivid-zinc-kestrel

Investigated init transaction, setup dirty checks and path-limited Git commits; implementation and acceptance tests remain outstanding. The approach is recorded in Plan.

### 2026-12-21T23:28:13Z vivid-zinc-kestrel

Decided: represent human ownership using the existing owner:human label, because that is the current ticket format. The property test and dirty-upgrade test failed on the original code; a Unicode old-directory commit test also exposed and verified a Git path-quoting fix.

### 2026-12-21T23:33:03Z vivid-zinc-kestrel

Property-test defect: three files at one destination caused the assertion to require all three names, while init correctly reports the first conflicting pair. The full check run failed on tasks/human/backlog copies of HUMAN-2; changed the assertion to require any two names for one collision.

### 2026-12-21T23:49:53Z honest-zinc-urchin

Review failed (tests): The failed-commit test also passes without the migration, so it does not establish that rollback was exercised after files moved.
1: pass - targeted pytest passes; on the merge base test_moves_property fails because the collision does not raise.
2: pass - targeted pytest passes; on the merge base test_upgrade_moves_and_commits fails because the old files remain.
3: fail - running the new test file on the merge base reports test_failed_commit_restores_everything passed. Make the hook or test verify that both source files have moved to their destinations before rejecting the commit, and verify the test fails without the change.
4: pass - targeted pytest passes; on the merge base test_uncommitted_ticket_is_not_moved fails because init exits 0 rather than refusing.
Additional verification: make check passed; make test passed (2314 tests, 791 subtests). Merge-base command: pytest tests/test_init_moves_old_folders.py -q --tb=short, with the branch test file copied into a detached merge-base worktree.

### 2026-12-22T00:26:40Z plucky-amber-gannet

The strengthened failed-commit test fails on the merge base because the hook sees no moves, and passes on this branch after confirming both source files are absent and both destinations exist.

### 2026-12-22T00:42:41Z plucky-amber-gannet

Full review check failed: test_refuses_on_check[timeout] timed out in setup after one second under concurrent suite load; it passed in the preceding review. See .chitty/check.log. Requested a deterministic test as REQ-1; not rerunning to hide the failure.

### 2026-12-22T13:46:30Z tidy-ochre-adder

The flaky test that failed the review check is fixed on `main` by `TASK-10616` (made from `REQ-1`). The migration code and its tests were already finished: rebase onto `main`, rerun the checks and hand off for review.

### 2026-12-22T14:24:46Z mellow-yellow-puffin

Reviewed: Full diff inspected; make check and make test passed (2364 tests, 791 subtests). Each criterion's test was independently run with the branch test file on detached merge base e048c9670 and failed there.
1: pass - test_moves_property passes on branch; merge-base collision example fails because ChittyError is not raised.
2: pass - test_upgrade_moves_and_commits passes on branch; merge base leaves HUMAN-1 in its old folder.
3: pass - test_failed_commit_restores_everything passes on branch; merge base fails the hook-reached assertion, resolving the earlier review finding.
4: pass - test_uncommitted_ticket_is_not_moved passes on branch; merge-base init exits 0 instead of refusing the edited ticket.

## Summary

Legacy ticket migration, setup safety checks and rollback verification are implemented. Main is already included; make check and make test pass (2346 tests, 791 subtests). The strengthened rollback test was verified to fail on the merge base.

## History

- 2026-12-21T19:41:12Z friendly-violet-yellowhammer → to-plan
- 2026-12-21T19:41:18Z friendly-violet-yellowhammer: renumbered from TASK-H66BJF
- 2026-12-21T20:42:06Z plan-loop to-plan → planning
- 2026-12-21T20:44:22Z plan-loop: changed title, labels, description, acceptance criteria
- 2026-12-21T20:44:26Z plan-loop planning → cold-read
- 2026-12-21T20:45:10Z plan-loop: cold read
- 2026-12-21T20:45:11Z plan-loop cold-read → planning
- 2026-12-21T20:45:29Z plan-loop: changed description, acceptance criteria
- 2026-12-21T20:45:30Z plan-loop planning → cold-read
- 2026-12-21T20:46:10Z plan-loop: cold read
- 2026-12-21T20:46:11Z plan-loop cold-read → planning
- 2026-12-21T20:46:31Z plan-loop: changed description, acceptance criteria
- 2026-12-21T20:46:33Z plan-loop planning → cold-read
- 2026-12-21T20:48:16Z plan-loop: cold read
- 2026-12-21T20:48:17Z plan-loop cold-read → planning
- 2026-12-21T20:48:27Z plan-loop planning → to-approve
- 2026-12-21T21:49:33Z human to-approve → todo
- 2026-12-21T23:13:35Z vivid-zinc-kestrel todo → doing
- 2026-12-21T23:18:48Z vivid-zinc-kestrel: ran work with agent_command
- 2026-12-21T23:19:12Z vivid-zinc-kestrel: wrote the plan
- 2026-12-21T23:19:21Z vivid-zinc-kestrel: changed notes
- 2026-12-21T23:28:13Z vivid-zinc-kestrel: changed notes
- 2026-12-21T23:33:03Z vivid-zinc-kestrel: changed notes
- 2026-12-21T23:39:30Z vivid-zinc-kestrel: changed owner, summary; ticked acceptance criteria
- 2026-12-21T23:39:30Z vivid-zinc-kestrel doing → review
- 2026-12-21T23:45:43Z honest-zinc-urchin: ran review with agent_command
- 2026-12-21T23:49:53Z honest-zinc-urchin: changed acceptance criteria, notes
- 2026-12-21T23:49:53Z honest-zinc-urchin review → doing
- 2026-12-22T00:24:24Z plucky-amber-gannet: ran work with agent_command
- 2026-12-22T00:24:39Z plucky-amber-gannet: wrote the plan
- 2026-12-22T00:26:40Z plucky-amber-gannet: changed notes
- 2026-12-22T00:26:52Z plucky-amber-gannet: changed summary
- 2026-12-22T00:42:41Z plucky-amber-gannet: changed dependencies, notes, summary
- 2026-12-22T00:42:41Z plucky-amber-gannet doing → blocked
- 2026-12-22T13:46:30Z tidy-ochre-adder: changed notes
- 2026-12-22T13:46:30Z tidy-ochre-adder blocked → doing
- 2026-12-22T14:02:12Z vivid-navy-falcon: ran work with agent_command
- 2026-12-22T14:06:17Z vivid-navy-falcon: changed summary; ticked acceptance criteria
- 2026-12-22T14:11:51Z vivid-navy-falcon: changed owner
- 2026-12-22T14:11:51Z vivid-navy-falcon doing → review
- 2026-12-22T14:20:58Z mellow-yellow-puffin: ran review with agent_command
- 2026-12-22T14:24:46Z mellow-yellow-puffin: changed notes
- 2026-12-22T14:24:46Z mellow-yellow-puffin review → done
