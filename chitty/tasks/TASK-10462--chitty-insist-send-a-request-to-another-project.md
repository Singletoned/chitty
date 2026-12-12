---
title: '`chitty insist`: send a request to another project'
status: done
labels:
  - epic:cross-project
priority: high
depends_on:
  - TASK-10473
created: 2026-12-11
moved_from: TASK-ZWNK6R
---

## Description

`chitty suggest` is fire-and-forget: the receiver may ignore it, and nothing can wait on it. When a ticket needs another project's work, the requester sends a request instead: the receiver must turn it into a ticket, and later tickets in `epic:cross-project` let the requester track it and wait on it. Requests go only through `src/chitty/shared_state.py` (`TASK-10473`), never into another repository, so this works from a container.

**Sending.** New command `chitty insist PROJECT TITLE` with `-d/--description` or `--description-file` (one is required). It calls `send_request(to, sender, title, description) -> str`, which stores the request in its own queue, separate from suggestions, and returns `REQ-<n>`, `n` being one more than the highest request number ever issued across all projects. Allocation holds an exclusive `flock` on a lock file in the shared directory (as `src/chitty/locks.py` does), so concurrent senders get distinct IDs. It prints the ID and changes no repository. It refuses before storing anything:

- a title or description `chitty add` would refuse, with that error;
- a current repository with no configured `project`;
- `PROJECT` equal to the current project;
- `PROJECT` with no project record: `unknown project 'x'; known projects: a, b`.

**Receiving.** `chitty inbox` lists the current project's waiting requests before its suggestions: text lines `request REQ-41 from echonomicon  <title>`; in `--json`, objects `{"kind": "request", "id", "from", "title", "description"}` before the suggestion objects (unchanged). `chitty inbox --pull` (plan worktree) imports waiting requests first, each as a `to-plan` ticket with its title and description, label `request:REQ-41`, and note `Requested by echonomicon as REQ-41.`, then marks the request pulled with the ticket's ID. `--id` (repeatable) selects requests and suggestions alike. `--dismiss` with any request ID is refused before anything is dismissed: `requests cannot be dismissed; pull it and drop the ticket with a summary`. `chitty inbox PROJECT` lists that project's requests too; `--observations` lists no requests.



Keep `cli.py` thin.

## Acceptance Criteria

- [ ] `tests/test_requests.py::test_insist_and_pull`: a Hypothesis property over titles and multi-line descriptions valid for `chitty add` (including punctuation and backticks), with projects `app` and `plinth` recorded (temporary `XDG_DATA_HOME`): `chitty insist plinth <title> --description-file -` in `app` prints `REQ-1` and changes neither repository; `chitty inbox` in `plinth` lists it in text and JSON; `chitty inbox --pull` in a `plinth` plan worktree creates one `to-plan` ticket with that title, description, label and note; afterwards the request is no longer listed. A second `chitty insist` from `plinth` to `app` prints `REQ-2`.
- [ ] `tests/test_requests.py::test_inbox_lists_requests_first`: with one request and one suggestion waiting for `plinth`, text and `--json` list the request first; `chitty inbox --pull --id REQ-1` imports only the request and leaves the suggestion waiting.
- [ ] `tests/test_requests.py::test_concurrent_sends_get_distinct_ids`: 20 `send_request` calls from separate processes at once return 20 distinct IDs.
- [ ] `tests/test_requests.py::test_insist_refusals`: each refusal above prints its error and stores no request.
- [ ] `tests/test_requests.py::test_requests_cannot_be_dismissed`: `chitty inbox --id REQ-1 --dismiss "no"` is refused with the error above and the request stays waiting.

## Plan

Strengthen the property test to verify the complete request and exactly one imported ticket with its title; compare invalid description errors with add and verify queues remain empty. Run checks and tests, then return for review.

## Notes

### 2026-12-12T00:44:47Z upbeat-bronze-vole

The first full test run exposed a property-test CLI invocation bug: title -0 was parsed as an option. Put options before the -- delimiter so arbitrary valid titles are passed as positional arguments.

### 2026-12-12T00:50:56Z upbeat-bronze-vole

Decided: retain pulled request records and serialize allocation and pulls with the shared request lock, because retained IDs establish the high-water mark and concurrent pulls must not import the same request twice. Baseline: the new concurrency test failed to collect on the original tree because send_request was absent; the integration tests failed to collect on the allocation-only commit because waiting_requests was absent. make check and make test pass (1940 tests, 759 subtests).

### 2026-12-12T01:01:33Z able-khaki-badger

Review failed (tests): The required property and refusal tests omit specified assertions.
1: fail - `test_insist_and_pull` never checks the imported ticket's title or that exactly one ticket was created, and checks only the JSON title rather than the specified request object. Assert these properties for every generated example. `make test` passes; on allocation-only commit ea3d1de64 with a waiting_requests stub, this test fails because `insist` does not exist.
2: pass - `make test` passes; on ea3d1de64 with a waiting_requests stub the test fails because `insist` does not exist.
3: pass - `make test` passes; on the merge base `pytest -q tests/test_requests.py` fails to collect because `send_request` does not exist.
4: fail - `test_insist_refusals` checks a missing description but no invalid description that `chitty add` rejects, despite the criterion requiring every refusal above. Add invalid-description cases and compare their errors to `chitty add`, verifying no request is stored. `make test` passes; on ea3d1de64 with a waiting_requests stub the test fails because `insist` does not exist.
5: pass - `make test` passes; on ea3d1de64 with a waiting_requests stub the test fails because `insist` does not exist.

### 2026-12-12T01:17:02Z friendly-teal-lapwing

Reviewed: make check and make test pass (1940 tests, 759 subtests). Rechecked the earlier review findings: the property now checks the full request and imported ticket, and invalid descriptions are compared with add.
1: pass - test_insist_and_pull passes; on ea3d1de64 with a waiting_requests stub, PYTHONPATH=src:. pytest -q tests/test_requests.py fails with No such command 'insist'.
2: pass - test_inbox_lists_requests_first passes; the same baseline command fails with No such command 'insist'.
3: pass - test_concurrent_sends_get_distinct_ids passes; on the merge base, PYTHONPATH=src:. pytest -q tests/test_requests.py::test_concurrent_sends_get_distinct_ids fails to collect: cannot import send_request.
4: pass - test_insist_refusals passes; on ea3d1de64 with a waiting_requests stub, the baseline command fails with No such command 'insist'.
5: pass - test_requests_cannot_be_dismissed passes; on ea3d1de64 with a waiting_requests stub, the baseline command fails with No such command 'insist'.

## Summary

Implemented request sending and selective inbox import. Review follow-up verifies the complete request JSON, exactly one imported ticket and its fields, and invalid description errors against add. make check and make test pass (1940 tests, 759 subtests); earlier baseline failures are recorded in notes.

## History

- 2026-12-11T09:39:34Z youthful-russet-wren → backlog
- 2026-12-11T09:39:35Z youthful-russet-wren: changed notes
- 2026-12-11T09:49:36Z youthful-russet-wren: renumbered from TASK-ZWNK6R
- 2026-12-11T10:17:50Z youthful-russet-wren: replaced notes; changed title, priority, description
- 2026-12-11T10:18:00Z youthful-russet-wren backlog → to-plan
- 2026-12-11T23:13:34Z youthful-russet-wren: changed title, labels, dependencies, description, acceptance criteria
- 2026-12-11T23:13:34Z youthful-russet-wren to-plan → planning
- 2026-12-11T23:15:15Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:15:48Z youthful-russet-wren: cold read
- 2026-12-11T23:15:49Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:16:49Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T23:18:15Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:18:50Z youthful-russet-wren: cold read
- 2026-12-11T23:18:51Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:19:53Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T23:21:30Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:22:01Z youthful-russet-wren: cold read
- 2026-12-11T23:22:02Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:22:09Z youthful-russet-wren: changed description
- 2026-12-11T23:22:13Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:22:47Z youthful-russet-wren: cold read
- 2026-12-11T23:22:48Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:22:54Z youthful-russet-wren: changed description
- 2026-12-11T23:22:57Z youthful-russet-wren planning → todo
- 2026-12-11T23:45:51Z youthful-russet-wren: changed title, dependencies, description, acceptance criteria
- 2026-12-11T23:45:51Z youthful-russet-wren todo → planning
- 2026-12-11T23:48:25Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:49:03Z youthful-russet-wren: cold read
- 2026-12-11T23:49:05Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:51:16Z youthful-russet-wren: changed dependencies, description, acceptance criteria
- 2026-12-11T23:53:31Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:53:56Z youthful-russet-wren: cold read
- 2026-12-11T23:53:58Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:56:19Z youthful-russet-wren: changed description
- 2026-12-11T23:56:25Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T23:57:50Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:58:15Z youthful-russet-wren: cold read
- 2026-12-11T23:58:19Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:59:45Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-12T00:02:13Z youthful-russet-wren planning → todo
- 2026-12-12T00:35:00Z upbeat-bronze-vole todo → doing
- 2026-12-12T00:37:24Z upbeat-bronze-vole: ran work with agent_command
- 2026-12-12T00:37:41Z upbeat-bronze-vole: wrote the plan
- 2026-12-12T00:44:47Z upbeat-bronze-vole: changed notes
- 2026-12-12T00:50:56Z upbeat-bronze-vole: changed notes
- 2026-12-12T00:51:56Z upbeat-bronze-vole: changed summary
- 2026-12-12T00:54:08Z upbeat-bronze-vole: changed owner
- 2026-12-12T00:54:08Z upbeat-bronze-vole doing → review
- 2026-12-12T00:57:35Z able-khaki-badger: ran review with agent_command
- 2026-12-12T01:01:33Z able-khaki-badger: changed acceptance criteria, notes
- 2026-12-12T01:01:33Z able-khaki-badger review → doing
- 2026-12-12T01:04:54Z eager-russet-urchin: ran work with agent_command
- 2026-12-12T01:05:04Z eager-russet-urchin: wrote the plan
- 2026-12-12T01:07:51Z eager-russet-urchin: changed summary
- 2026-12-12T01:10:09Z eager-russet-urchin: changed owner
- 2026-12-12T01:10:09Z eager-russet-urchin doing → review
- 2026-12-12T01:13:22Z friendly-teal-lapwing: ran review with agent_command
- 2026-12-12T01:17:02Z friendly-teal-lapwing: changed notes
- 2026-12-12T01:17:02Z friendly-teal-lapwing review → done
