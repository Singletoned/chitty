---
title: '`chitty insist` refuses registered Chitty projects'
status: todo
labels:
  - bug
  - epic:cross-project
priority: high
created: 2026-12-16
moved_from: TASK-QS96RR
---

## Description

`chitty insist <project>` only accepts projects that have a shared project record
(`shared_state.project_prefixes()`), written only when `chitty init` or
`chitty check` runs in a main checkout, so most Chitty projects have none. In
echonomicon, `chitty insist plinth` failed with `unknown project 'plinth'`,
although plinth is a Chitty project with a registered inbox owned by its
checkout and `chitty suggest plinth` worked. A path argument fails the same way.

Make `insist` accept a target when any of these is true:

- it has a shared project record (as today, whatever its inbox looks like);
- it is a registered inbox whose owner checkout (the `repo` file in the inbox)
  exists and has a Chitty configuration naming that project;
- it is a path to a Chitty checkout, resolved as `resolve_project` in
  `src/chitty/inbox.py` resolves paths; the request goes to that project name.

Refuse a name with no shared record whose registered inbox has no Chitty
checkout (made with `chitty suggest --create`): nothing would pull the request.
Say the project cannot receive requests and point to `chitty suggest`. The
unknown-project error's list of known projects also includes projects with a
registered Chitty checkout. Refuse the current project after resolving a path,
so the sender's own checkout path is refused too.

Out of scope: writing shared records at other times, the MCP server (it has no
`insist`), and `chitty suggest`.

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/test_requests.py::test_insist_targets`: for generated projects each in one state (shared record only; shared record with an ownerless inbox; inbox owned by a Chitty checkout naming that project; inbox owned by a checkout naming another project; inbox with no owner and no record; unknown), targeted by name and, for owned checkouts, by the owner's path, `insist` creates a waiting request for the checkout's or record's project name exactly when the target has a record or a Chitty checkout naming it, and every refusal exits non-zero and leaves no waiting request.
- [ ] New test `tests/test_requests.py::test_insist_refuses_inbox_without_checkout`: `insist` to a registered inbox with no Chitty checkout and no record fails saying the project cannot receive requests and naming `chitty suggest`; an unknown name fails with a list that includes a registered Chitty checkout's project; `insist` given the sender's own checkout path fails with the current-project error and leaves no waiting request.
- [ ] Regression tests: `tests/test_requests.py::test_insist_refusals` and `tests/test_requests.py::test_insist_and_pull` pass.

## History

- 2026-12-16T20:54:47Z golden-white-urchin → backlog
- 2026-12-16T20:54:49Z golden-white-urchin: changed notes
- 2026-12-16T20:58:48Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:58:48Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-QS96RR
- 2026-12-17T11:05:26Z plan-loop: changed owner
- 2026-12-17T11:05:26Z plan-loop to-plan → planning
- 2026-12-17T11:06:30Z plan-loop: changed title, description, acceptance criteria
- 2026-12-17T11:06:32Z plan-loop planning → cold-read
- 2026-12-17T11:07:05Z plan-loop: cold read
- 2026-12-17T11:07:06Z plan-loop cold-read → planning
- 2026-12-17T11:07:17Z plan-loop: changed description, acceptance criteria
- 2026-12-17T11:07:19Z plan-loop planning → cold-read
- 2026-12-17T11:07:50Z plan-loop: cold read
- 2026-12-17T11:07:51Z plan-loop cold-read → planning
- 2026-12-17T11:08:00Z plan-loop: changed description
- 2026-12-17T11:08:01Z plan-loop planning → cold-read
- 2026-12-17T11:08:25Z plan-loop: cold read
- 2026-12-17T11:08:25Z plan-loop cold-read → planning
- 2026-12-17T11:08:34Z plan-loop: changed acceptance criteria
- 2026-12-17T11:08:35Z plan-loop planning → cold-read
- 2026-12-17T11:09:11Z plan-loop: cold read
- 2026-12-17T11:09:12Z plan-loop cold-read → planning
- 2026-12-17T11:09:15Z plan-loop: replaced notes
- 2026-12-17T11:09:15Z plan-loop planning → to-approve
- 2026-12-17T11:09:36Z plan-loop: changed owner
- 2026-12-17T14:54:42Z human to-approve → todo
