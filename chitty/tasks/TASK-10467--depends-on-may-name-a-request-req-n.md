---
title: '`depends_on` may name a request (`REQ-<n>`)'
status: todo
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

Resolve foreign prefixes via the registry and read ticket state from the configured Git main branch; integrate resolution into validation, checking and selection, with isolated cross-project CLI tests and updated dependency docs.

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
