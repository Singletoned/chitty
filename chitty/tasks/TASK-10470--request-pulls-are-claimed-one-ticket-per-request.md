---
title: 'Request pulls are claimed: one ticket per request'
status: todo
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

- [ ] `tests/test_requests.py::test_claim_is_exclusive`: two processes released together by a `multiprocessing.Barrier` each call `claim_requests` for the same waiting request; exactly one gets it.
- [ ] `tests/test_requests.py::test_failed_pull_releases_claim`: a pull whose ticket creation fails (an invalid title stored directly in shared state) exits non-zero and leaves the request waiting.
- [ ] `tests/test_requests.py::test_claimed_request_is_skipped_and_listed`: after the test claims a request with `claim_requests` and never releases it, `chitty inbox --pull` in a `plinth` plan worktree creates no ticket for it, and `chitty inbox` lists it as `claimed REQ-1 ...`.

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
