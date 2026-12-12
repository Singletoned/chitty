---
title: 'Request pulls are claimed: one ticket per request'
status: done
labels:
  - epic:cross-project
priority: high
depends_on:
  - TASK-10462
created: 2026-12-11
moved_from: TASK-CQYXPS
---

## Description

`chitty inbox --pull` turns waiting requests into tickets (`TASK-10462`). Two pulls at once must not turn one request into two tickets, and a pull that fails must not lose the request.

Pulling claims each request first (`claim_requests(project, ids)` in `src/chitty/shared_state.py`, an atomic rename as `claim` does for suggestions in `src/chitty/inbox.py`), so a concurrent pull skips it. If creating the ticket raises, the claim is released and the request waits again. If marking it pulled fails after the ticket exists, the claim is kept (so no duplicate can be made) and the error names both the ticket and the request; it then shows as claimed, below. A process killed mid-pull can leave a claim behind: `chitty inbox` lists such requests as `claimed REQ-41 ...` so a person can see them; recovering them automatically is out of scope.

## Acceptance Criteria

- [x] `tests/test_requests.py::test_claim_is_exclusive`: two processes released together by a `multiprocessing.Barrier` each call `claim_requests` for the same waiting request; exactly one gets it.
- [x] `tests/test_requests.py::test_failed_pull_releases_claim`: a pull whose ticket creation fails (an invalid title stored directly in shared state) exits non-zero and leaves the request waiting.
- [x] `tests/test_requests.py::test_claimed_request_is_skipped_and_listed`: after the test claims a request with `claim_requests` and never releases it, `chitty inbox --pull` in a `plinth` plan worktree creates no ticket for it, and `chitty inbox` lists it as `claimed REQ-1 ...`.

## Plan

Strengthen the rollback test to observe request state at ticket creation, verify it fails on the merge base, then run checks and hand off.

## Notes

### 2026-12-12T09:56:45Z eager-navy-crane

Baseline: the exclusivity and claimed-list tests fail because claim_requests does not exist; the failed-creation test already passes because the existing pull rolls back waiting requests. Decided: use a .claim suffix beside each JSON record and retain the existing request lock, because this preserves atomic renames and request IDs.

### 2026-12-12T10:39:13Z upbeat-ebony-crane

Review failed (tests): The rollback test passes on the unchanged implementation, so it does not establish that a request was claimed before being released. Assert that a claim was actually made during the failed pull, and verify the test fails on the base.
1: pass - make test passed; on the merge base with branch tests and PYTHONPATH=src:., test_claim_is_exclusive failed with missing claim_requests.
2: fail - test_failed_pull_releases_claim passed on the merge base (pytest reported 2 failed, 1 passed for the three criteria); it must fail without the claim change. Removing release_requests from the changed inbox.py did make it fail with [] != [REQ-1], but does not establish that the test distinguishes the original unclaimed pull.
3: pass - make test passed; on the merge base with branch tests and PYTHONPATH=src:., test_claimed_request_is_skipped_and_listed failed with missing claim_requests.
make check and make test passed (1970 tests, 759 subtests).

### 2026-12-12T10:46:36Z intrepid-ochre-wren

The strengthened rollback test fails on the merge base: it observes waiting rather than claimed at ticket creation. It passes on this branch; make check and make test pass (1970 tests, 759 subtests).

### 2026-12-12T10:54:34Z golden-hazel-marten

Reviewed: make check and make test passed (1970 tests, 759 subtests). Verified the three branch tests against the merge base with the test patch applied.
1: pass - test_claim_is_exclusive passes on branch; on base pytest failed with missing claim_requests in both processes.
2: pass - test_failed_pull_releases_claim passes on branch; on base pytest failed with ['waiting'] != ['claimed'], resolving the earlier review finding.
3: pass - test_claimed_request_is_skipped_and_listed passes on branch; on base pytest failed with missing claim_requests.

## Summary

Request pulls claim records atomically, release claims on creation failure, and retain failed finalization claims with ticket and request IDs in the error. Claimed requests remain visible. Concurrency, rollback, listing and finalization tests pass; the rollback test fails on the merge base. make check and make test pass.

## History

- 2026-12-11T23:59:47Z youthful-russet-wren → planning
- 2026-12-11T23:59:54Z youthful-russet-wren planning → cold-read
- 2026-12-12T00:00:15Z youthful-russet-wren: cold read
- 2026-12-12T00:00:16Z youthful-russet-wren cold-read → planning
- 2026-12-12T00:00:26Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-12T00:00:28Z youthful-russet-wren planning → cold-read
- 2026-12-12T00:01:00Z youthful-russet-wren: cold read
- 2026-12-12T00:01:05Z youthful-russet-wren cold-read → planning
- 2026-12-12T00:01:17Z youthful-russet-wren: changed acceptance criteria
- 2026-12-12T00:01:24Z youthful-russet-wren planning → cold-read
- 2026-12-12T00:01:59Z youthful-russet-wren: cold read
- 2026-12-12T00:02:01Z youthful-russet-wren cold-read → planning
- 2026-12-12T00:02:09Z youthful-russet-wren: changed description
- 2026-12-12T00:02:15Z youthful-russet-wren planning → todo
- 2026-12-12T00:02:21Z youthful-russet-wren: renumbered from TASK-CQYXPS
- 2026-12-12T09:53:37Z eager-navy-crane todo → doing
- 2026-12-12T09:55:50Z eager-navy-crane: ran work with agent_command
- 2026-12-12T09:56:12Z eager-navy-crane: wrote the plan
- 2026-12-12T09:56:45Z eager-navy-crane: changed notes
- 2026-12-12T10:03:34Z eager-navy-crane: changed summary
- 2026-12-12T10:05:49Z eager-navy-crane: changed owner
- 2026-12-12T10:05:49Z eager-navy-crane doing → review
- 2026-12-12T10:25:47Z upbeat-ebony-crane: ran review with agent_command
- 2026-12-12T10:39:13Z upbeat-ebony-crane: changed acceptance criteria, notes
- 2026-12-12T10:39:13Z upbeat-ebony-crane review → doing
- 2026-12-12T10:43:42Z intrepid-ochre-wren: ran work with agent_command
- 2026-12-12T10:44:01Z intrepid-ochre-wren: wrote the plan
- 2026-12-12T10:46:36Z intrepid-ochre-wren: changed notes, summary
- 2026-12-12T10:48:38Z intrepid-ochre-wren: changed owner
- 2026-12-12T10:48:38Z intrepid-ochre-wren doing → review
- 2026-12-12T10:51:43Z golden-hazel-marten: ran review with agent_command
- 2026-12-12T10:54:34Z golden-hazel-marten: changed notes; ticked acceptance criteria
- 2026-12-12T10:54:34Z golden-hazel-marten review → done
