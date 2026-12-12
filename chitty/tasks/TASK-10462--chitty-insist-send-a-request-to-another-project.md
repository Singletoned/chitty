---
title: '`chitty insist`: send a request to another project'
status: todo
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
