---
title: '`depends_on` may name a request (`REQ-<n>`)'
status: done
labels:
  - epic:cross-project
priority: high
depends_on:
  - TASK-10471
created: 2026-12-11
moved_from: TASK-KCBY74
---

## Description

A ticket that needs another project's work waits on the request it sent (`chitty insist`, `TASK-10462`): `depends_on: REQ-41`. Today every dependency must be a local ticket. A request's state comes only from `request_status` in `src/chitty/shared_state.py` (`TASK-10471`), never from another repository. Only the `REQ` prefix is special: every other ID, including tickets in unconfigured directories, resolves exactly as today (an earlier attempt broke those).

`REQ` is reserved: configuration validation (`src/chitty/config.py`) refuses `REQ` as a `prefix` or in `old_prefixes`, naming the reason.

A `REQ-<n>` dependency resolves as:

- unknown request: error `no request REQ-41`;
- `waiting` or `pulled`: unfinished, shown `waits on REQ-41`;
- ticket status `done`: done;
- ticket status `dropped`: unfinished with status `dropped`, shown `waits on REQ-41 (dropped)` as for a local dropped dependency;
- any other ticket status: unfinished, shown `waits on REQ-41`.

Use this wherever a local dependency is looked up:

- `chitty add`/`edit --depends-on` (`Repo.check_dependencies` and `Repo._references` in `src/chitty/store.py`): accept a known request; refuse an unknown one with the error above.
- `chitty check` dependency loop (`check()` in `src/chitty/check.py`): report `depends_on REQ-41: no request REQ-41`.
- Selection (`_selection_facts`) and an explicitly named ticket (`chitty run APP-1`, the dependency loop near the `cannot run` errors in `store.py`): the ticket is not run until done; an unknown request makes it broken.

Requests are left out of cycle detection and renumbering. The blocked-ticket warning (`every depends_on ticket is done`) never fires for a ticket with a request dependency.

Now that waiting works, `chitty insist` also prints `add it with: chitty edit <your ticket> --depends-on REQ-<n>`, and the guide (`src/chitty/guide.md`) gets one line next to `chitty suggest`: use `chitty insist` when a ticket needs another project's work, then add the printed ID to `depends_on`. Update `docs/plan/dependencies.md` and `docs/plan/task-file.md`, which say dependencies are local.

## Acceptance Criteria

- [ ] `tests/test_cross_project_dependencies.py::test_waits_until_request_done`: projects `app` and `plinth` (temporary `XDG_DATA_HOME`); `chitty insist` from `app` prints `REQ-1` and the `add it with` line, and `chitty edit APP-1 --depends-on REQ-1` succeeds. While the request is waiting, and after `plinth` pulls and lands it as `to-plan`, `chitty next` in `app` does not select `APP-1`, `chitty run APP-1` refuses it, and `chitty list` shows `waits on REQ-1`. Once `plinth` lands the ticket as `done`, `chitty next` selects `APP-1` and the waiting line is gone.
- [ ] `tests/test_cross_project_dependencies.py::test_unknown_request`: `chitty add --depends-on REQ-9` refuses with `no request REQ-9`; for a ticket file already naming `REQ-9`, `chitty check` reports `depends_on REQ-9: no request REQ-9`, `chitty list` shows it broken, and neither `chitty next` nor `chitty run` runs it.
- [ ] `tests/test_config.py::test_req_prefix_reserved`: a configuration with `prefix = "REQ"`, and one with `"REQ"` in `old_prefixes`, is refused naming the reservation.
- [ ] `tests/test_cross_project_dependencies.py::test_request_status_mapping`: parametrized over every ticket status and the `waiting` and `pulled` states: only `done` releases the dependent ticket, `dropped` shows `(dropped)`, every other leaves it waiting; `chitty check` reports no dependency error for any known request.
- [ ] `tests/test_cross_project_dependencies.py::test_blocked_warning_ignores_requests`: a `blocked` ticket whose only dependency is a request whose ticket is `done` gets no `every depends_on ticket is done` warning.

## Plan

Address review by combining the real pull and landing workflow with all waiting-stage assertions in the named acceptance test, and parametrize request-only states alongside ticket statuses.

## Notes

### 2026-12-12T09:11:25Z youthful-hazel-wren

Before the fix, test_unknown_request fails: add reports no context with prefix REQ instead of no request REQ-9.

### 2026-12-12T09:13:51Z youthful-hazel-wren

Decided: explicit runner invocation uses --ticket TASK-1, because run accepts no positional ticket argument; the ticket examples omit the required option.

### 2026-12-12T09:24:24Z mellow-ochre-ibis

Review failed (tests): The specified tests do not exercise the complete required workflows.
1: fail - test_waits_until_request_done directly calls mark_request_pulled and record_request_ticket instead of pulling and landing in plinth. The separate test_request_landing_releases_dependent lands real changes but does not check next and explicit run at both required waiting and to-plan stages. Exercise all assertions through real pull and land in the named test. Focused tests pass; on the base, the named test fails at the missing insist output.
2: pass - test_unknown_request passes; on the base it fails with no context has prefix REQ rather than no request REQ-9.
3: pass - test_req_prefix_reserved passes both cases; on the base both fail with DID NOT RAISE ChittyError.
4: fail - test_request_status_mapping parametrizes ticket statuses only, not waiting and pulled as required. Add both request states to that parametrized test and check their waiting behavior and check output. On the base all existing parameters fail at add with no context has prefix REQ.
5: pass - test_blocked_warning_ignores_requests passes; on the base it fails at add with no context has prefix REQ.
Verification: make check passed; .venv/bin/pytest -q tests/test_cross_project_dependencies.py tests/test_config.py::test_req_prefix_reserved passed (18 tests). The five specified tests were applied to a detached merge-base worktree and run with pytest; all 17 cases failed before the implementation. Detached worktree removed.

### 2026-12-12T09:51:42Z calm-navy-crane

Reviewed: The earlier test coverage findings are resolved. make check and make test passed (1966 tests, 759 subtests). The five specified tests were applied to a detached merge-base worktree and run with PYTHONPATH=src:.; all 19 cases failed before the implementation. Detached worktree removed.
1: pass - test_waits_until_request_done exercises insist, edit, real pull and both landings, and waiting and selection at each stage; passes on branch and fails on base at missing insist output.
2: pass - test_unknown_request checks add, check, list, next and explicit run; passes on branch and fails on base with no context has prefix REQ.
3: pass - test_req_prefix_reserved covers both settings; passes on branch and fails on base with DID NOT RAISE.
4: pass - test_request_status_mapping covers waiting, pulled and all ticket statuses; passes on branch and fails on base when adding the request dependency.
5: pass - test_blocked_warning_ignores_requests passes on branch and fails on base when adding the request dependency.

## Summary

Addressed review: the named end-to-end test now pulls and lands the request and checks selection, explicit runs and waiting output at each stage; status mapping includes waiting and pulled. Focused tests: 19 passed. make check passed.

## History

- 2026-12-11T23:13:02Z youthful-russet-wren → planning
- 2026-12-11T23:13:15Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T23:14:47Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:15:14Z youthful-russet-wren: cold read
- 2026-12-11T23:15:14Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:16:48Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T23:17:46Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:18:13Z youthful-russet-wren: cold read
- 2026-12-11T23:18:14Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:19:52Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T23:21:05Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:21:28Z youthful-russet-wren: cold read
- 2026-12-11T23:21:29Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:22:56Z youthful-russet-wren planning → todo
- 2026-12-11T23:23:02Z youthful-russet-wren: renumbered from TASK-KCBY74
- 2026-12-11T23:37:18Z sunny-ochre-zander todo → doing
- 2026-12-11T23:40:55Z sunny-ochre-zander: ran work with agent_command
- 2026-12-11T23:41:09Z sunny-ochre-zander: wrote the plan
- 2026-12-11T23:48:49Z sunny-ochre-zander: changed owner, notes
- 2026-12-11T23:48:49Z sunny-ochre-zander doing → to-plan
- 2026-12-11T23:48:57Z sunny-ochre-zander: changed notes
- 2026-12-11T23:52:35Z youthful-russet-wren: replaced notes; changed title, dependencies, description, acceptance criteria
- 2026-12-11T23:52:35Z youthful-russet-wren to-plan → planning
- 2026-12-11T23:55:04Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:55:35Z youthful-russet-wren: cold read
- 2026-12-11T23:55:36Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:56:56Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T23:58:58Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:59:18Z youthful-russet-wren: cold read
- 2026-12-11T23:59:19Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:59:38Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-12T00:02:19Z youthful-russet-wren planning → todo
- 2026-12-12T09:08:09Z youthful-hazel-wren todo → doing
- 2026-12-12T09:10:44Z youthful-hazel-wren: ran work with agent_command
- 2026-12-12T09:11:03Z youthful-hazel-wren: wrote the plan
- 2026-12-12T09:11:25Z youthful-hazel-wren: changed notes
- 2026-12-12T09:13:51Z youthful-hazel-wren: changed notes
- 2026-12-12T09:18:04Z youthful-hazel-wren: changed summary
- 2026-12-12T09:20:01Z youthful-hazel-wren: changed owner
- 2026-12-12T09:20:01Z youthful-hazel-wren doing → review
- 2026-12-12T09:23:08Z mellow-ochre-ibis: ran review with agent_command
- 2026-12-12T09:24:24Z mellow-ochre-ibis: changed acceptance criteria, notes
- 2026-12-12T09:24:24Z mellow-ochre-ibis review → doing
- 2026-12-12T09:39:39Z nimble-dusky-ibis: ran work with agent_command
- 2026-12-12T09:39:54Z nimble-dusky-ibis: wrote the plan
- 2026-12-12T09:40:37Z nimble-dusky-ibis: changed summary
- 2026-12-12T09:45:01Z nimble-dusky-ibis: changed owner
- 2026-12-12T09:45:01Z nimble-dusky-ibis doing → review
- 2026-12-12T09:48:09Z calm-navy-crane: ran review with agent_command
- 2026-12-12T09:51:42Z calm-navy-crane: changed notes
- 2026-12-12T09:51:42Z calm-navy-crane review → done
