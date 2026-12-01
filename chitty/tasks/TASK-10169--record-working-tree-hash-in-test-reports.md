---
title: Record working-tree hash in test reports
status: done
labels:
  - epic:TASK-10152
priority: first
created: 2026-12-01
moved_from: TASK-GZP2JD
---

## Description

Decided with the person, 2026-12-01, very high priority: each JUnit report that `make check` and `make test` save must say exactly which code it tested. Today they are named `<UTC time>-<tier>-<commit>.xml` (`Makefile` lines 26 and 29, `TASK-591`), where `<commit>` is `HEAD` even with uncommitted changes. So a test that fails then passes at one commit cannot be told apart as flaky (same code) or useful (it caught a change that was then fixed). `TASK-10167` needs this.

Add `scripts/tree_hash.sh` (POSIX `sh`, `set -eu`). It prints the hash of the working tree as tested: tracked files as they are on disk, plus untracked files Git does not ignore. Copy the index (`git rev-parse --git-path index`) to a temporary file, run `git add -A` and `git write-tree` with `GIT_INDEX_FILE` set to that copy, and print the hash. Remove the copy with `trap 'rm -f "$copy"' EXIT` so it goes even when `git add` fails. It must not change the real index or the working tree. A clean tree prints the same hash as `git rev-parse 'HEAD^{tree}'`.

In `Makefile`, `check` and `test` run the script first and stop if it fails, then name the report `<UTC time>-<tier>-<commit>-<tree>.xml`, with `<tree>` the full hash. Run it in the same shell line before `pytest`, for example `tree=$$(sh scripts/tree_hash.sh) && TEST_TIER=check uv run pytest ... -$$tree.xml"`, so a failure cannot leave an empty `<tree>`.

Old reports have no `<tree>`; readers treat them as unknown, not clean. In `scripts/README.md` add a short "Test reports" section giving the name pattern and that rule. `AGENTS.md` needs no change.

Out of scope: reading or summarising reports (`TASK-592`), renaming old reports.

## Acceptance Criteria

- [x] `tests/test_tree_hash.py::TestTreeHash::test_matches_staging_everything` (Hypothesis property, `max_examples=examples(25)`, `deadline=None`; the `scenario()` strategy in `tests/test_git_saved_work.py` already makes tracked changes, untracked and ignored files): in a temporary Git repository with one commit and a `.gitignore`, apply a generated mix of edits. In this order: save `git status --porcelain`, run `scripts/tree_hash.sh` by absolute path there, check `git status --porcelain` is unchanged, then run `git add -A && git write-tree` and check it prints the same hash as the script
- [x] `tests/test_tree_hash.py::TestTreeHash::test_clean_tree_is_head_tree`: with no changes, the script prints `git rev-parse 'HEAD^{tree}'`
- [x] `make -n check` and `make -n test` each show `scripts/tree_hash.sh` before `pytest` and a `--junitxml=` name ending `-$tree.xml`; after `make check` in a worktree with an uncommitted change, the newest report in `$(git rev-parse --path-format=absolute --git-common-dir)/chitty/test-runs/` ends in `-<hash>.xml`, where `<hash>` is what the script prints

## Plan

Use a temporary copy of the Git index to hash the on-disk tree, test it against staging generated changes and a clean commit, then include the hash in both report names and document legacy reports. Verify the report name with an uncommitted change and run the project checks.

## Notes

### 2026-12-01T20:03:30Z witty-jade-wren

Before implementation, both tree hash tests failed because the script did not exist (pytest exit 1).

### 2026-12-01T20:16:05Z daring-dusky-falcon

Reviewed: implementation and complete diff checked.
1: pass - make check passes the property test; on the merge base, python -m pytest -q tests/test_tree_hash.py failed this test with exit 127 because the script was absent.
2: pass - make check passes the clean-tree test; the same merge-base pytest command failed it with exit 127 because the script was absent.
3: pass - make -n check and make -n test show the hash before pytest and in the report name; make check with an untracked marker passed (1511 tests) and its newest report ended in the script hash 1bd7c846c2455e2e1b29be6394d6168dc05bc587.xml.

## Summary

Added temporary-index tree hashing and included the full hash in check and test JUnit report names; documented older reports. Property and clean-tree tests pass; make check passed with an uncommitted tree and its report hash matched the script. Both new tests failed before the script existed.

## History

- 2026-12-01T15:16:48Z plan-loop → to-plan
- 2026-12-01T15:16:53Z plan-loop: renumbered from TASK-GZP2JD
- 2026-12-01T16:40:06Z plan-loop: changed owner
- 2026-12-01T16:40:06Z plan-loop to-plan → planning
- 2026-12-01T16:43:55Z plan-loop: changed description, acceptance criteria
- 2026-12-01T16:43:55Z plan-loop planning → cold-read
- 2026-12-01T16:45:27Z plan-loop: changed description, acceptance criteria
- 2026-12-01T16:45:27Z plan-loop cold-read → planning
- 2026-12-01T16:45:29Z plan-loop planning → to-approve
- 2026-12-01T20:00:34Z human: changed owner
- 2026-12-01T20:00:34Z human to-approve → todo
- 2026-12-01T20:00:42Z witty-jade-wren todo → doing
- 2026-12-01T20:03:01Z witty-jade-wren: wrote the plan
- 2026-12-01T20:03:30Z witty-jade-wren: changed notes
- 2026-12-01T20:06:07Z witty-jade-wren: changed summary
- 2026-12-01T20:08:16Z witty-jade-wren doing → review
- 2026-12-01T20:16:05Z daring-dusky-falcon: changed notes; ticked acceptance criteria
- 2026-12-01T20:16:05Z daring-dusky-falcon review → done
