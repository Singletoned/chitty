---
title: 'Self-insist: file same-project blockers from a ticket branch'
status: done
labels:
  - epic:worker-tickets
created: 2026-12-21
moved_from: TASK-F5J6SC
---

## Description

A worker or reviewer on a ticket branch who finds a same-project blocker (work the branch's ticket cannot finish without) has no tracked way to file it. `chitty add` refuses on a ticket branch (TASK-10488). Adding the blocker there would leave it on a branch that cannot land until the blocker is done. `chitty suggest` gives no ID that `depends_on` can name. `chitty insist` does: it returns a `REQ-<n>` that `depends_on` accepts and that clears when the imported ticket is done, and requests live in shared state outside Git. But `insist` refuses the current project (`insist` in `src/chitty/inbox.py`). That refusal came in with TASK-10462, before TASK-10488, when `chitty add` worked everywhere and a request to yourself looked like a mistake.

Change: `chitty insist` to the current project, named or given as a path, succeeds when the current branch is a ticket branch (`ids.ticket_branch_id` with the configured prefixes, as `Repo.add` uses). On any other branch or detached HEAD it still refuses, and the error now says to use `chitty add`. The request then behaves like any other: `chitty inbox` lists it in the same project, `chitty inbox --pull` in a plan worktree imports it, and `depends_on: [REQ-<n>]` clears when that ticket is done on `main`.

Also update `src/chitty/roles/work.md`: for a same-project blocker, send it with `chitty insist <project>`, add the `REQ-<n>` to `depends_on`, and set `-s blocked`; keep `chitty suggest` for unrelated work. This replaces "`chitty suggest` a bug (and `-s blocked` if it stops `-s review`)"; keep the guide the same length or shorter. `review.md` is unchanged: reviewers fail the review or return the ticket to `to-plan` rather than blocking it on new work.

Out of scope: follow-ups that depend on the branch's ticket (a separate ticket allows those through `chitty add`); requests to other projects, which keep today's behaviour.

## Acceptance Criteria

- [ ] New test `tests/test_requests.py::test_insist_to_own_project_from_ticket_branch`: in project `app` on branch `task-1`, `chitty insist app <title> -d <description>` prints `REQ-1`, and sending changes no repository; `chitty inbox` in `app` lists the request; `chitty inbox --pull` in an `app` plan worktree imports it as a `to-plan` ticket. A `todo` ticket on `main` with `depends_on: [REQ-1]` is not offered by `chitty next` until the imported ticket is `done` on `main`, and is offered after.
- [ ] New parametrised test `tests/test_requests.py::test_insist_to_own_project_follows_branch`: for each target form (project name, checkout path) and branch state (`task-1`, a branch named from an `old_prefixes` prefix, `main`, `plan/x`, detached HEAD), `chitty insist` to the current project succeeds on the two ticket branches and is refused on the rest, storing no request, with an error naming `chitty add`. Regression tests: the rest of `tests/test_requests.py` passes, with the current-project case in `test_insist_refusals` moved to this test.
- [ ] `src/chitty/roles/work.md` directs same-project blockers to `chitty insist` with the `REQ-<n>` in `depends_on`, keeps unrelated work on `chitty suggest`, and is no longer than before.

## Plan

Use configured context prefixes and the current Git branch to permit self-requests only on ticket branches; test branch and target combinations plus the request lifecycle, and update the worker guide.

## Notes

### 2026-12-21T12:16:41Z honest-zinc-otter

Before the fix, the new branch test failed on task-1: insist refused the current project instead of returning REQ-1.

### 2026-12-21T12:38:50Z zesty-indigo-zander

Reviewed: make check passed; make test passed (2252 tests, 789 subtests).
1: pass - lifecycle test passes in make test; applying test diff at merge base and running pytest tests/test_requests.py::test_insist_to_own_project_from_ticket_branch failed with "cannot send a request to the current project".
2: pass - branch matrix and request regressions pass in make test; pytest tests/test_requests.py::test_insist_to_own_project_follows_branch at merge base failed all 10 cases: ticket branches refused and other branches omitted chitty add.
3: pass - inspected worker guide; wc reports 3904 bytes versus 3906 at merge base, and it describes blockers, dependency, blocked status and unrelated suggestions.

## Summary

Self-requests now work on ticket branches, including old prefixes and checkout paths; other branches direct users to chitty add. Added branch and end-to-end dependency tests and updated the worker guide. make check and make test pass.

## History

- 2026-12-21T11:36:55Z brisk-indigo-wren → planning
- 2026-12-21T11:37:12Z brisk-indigo-wren: changed acceptance criteria
- 2026-12-21T11:37:13Z brisk-indigo-wren planning → cold-read
- 2026-12-21T11:37:42Z brisk-indigo-wren: cold read
- 2026-12-21T11:37:42Z brisk-indigo-wren cold-read → planning
- 2026-12-21T11:37:57Z brisk-indigo-wren: changed description, acceptance criteria
- 2026-12-21T11:37:58Z brisk-indigo-wren: changed acceptance criteria
- 2026-12-21T11:37:59Z brisk-indigo-wren planning → cold-read
- 2026-12-21T11:38:37Z brisk-indigo-wren: cold read
- 2026-12-21T11:38:37Z brisk-indigo-wren cold-read → planning
- 2026-12-21T11:39:26Z brisk-indigo-wren: changed description
- 2026-12-21T11:39:27Z brisk-indigo-wren: changed description
- 2026-12-21T11:39:29Z brisk-indigo-wren: changed acceptance criteria
- 2026-12-21T11:39:35Z brisk-indigo-wren: changed acceptance criteria
- 2026-12-21T11:39:42Z brisk-indigo-wren planning → cold-read
- 2026-12-21T11:40:01Z brisk-indigo-wren: cold read
- 2026-12-21T11:40:01Z brisk-indigo-wren cold-read → planning
- 2026-12-21T11:40:15Z brisk-indigo-wren planning → todo
- 2026-12-21T11:40:17Z brisk-indigo-wren: renumbered from TASK-F5J6SC
- 2026-12-21T12:12:05Z honest-zinc-otter todo → doing
- 2026-12-21T12:15:49Z honest-zinc-otter: ran work with agent_command
- 2026-12-21T12:16:03Z honest-zinc-otter: wrote the plan
- 2026-12-21T12:16:41Z honest-zinc-otter: changed notes
- 2026-12-21T12:24:33Z honest-zinc-otter: changed summary
- 2026-12-21T12:27:27Z honest-zinc-otter: changed owner
- 2026-12-21T12:27:27Z honest-zinc-otter doing → review
- 2026-12-21T12:32:15Z zesty-indigo-zander: ran review with agent_command
- 2026-12-21T12:38:50Z zesty-indigo-zander: changed notes
- 2026-12-21T12:38:50Z zesty-indigo-zander review → done
