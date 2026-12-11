---
title: "`depends_on` may name another project's ticket"
status: todo
labels:
  - epic:cross-project
priority: high
depends_on:
  - TASK-10469
created: 2026-12-11
moved_from: TASK-KCBY74
---

## Description

A ticket that needs work from another project should wait for that project's ticket: `depends_on: PLTH-812`. Today every dependency must be a local ticket.

A dependency ID is foreign when its prefix is not a current or old prefix of any of this repository's contexts (`repo.contexts()`). A new store helper resolves a foreign ID from the other project's main branch only (its configured `main_branch`); worktrees, other branches and uncommitted changes are ignored. The prefix must belong to exactly one registered project (`project_prefixes()`, `TASK-10469`), and the result is the ticket's status and whether it is archived there, or an error:

- unknown prefix: `no registered project uses prefix PLTH`
- shared prefix: `prefix PLTH is used by a, b`
- not on that branch: `no task PLTH-812 on plinth's main`

Use the helper wherever a local dependency is looked up:

- `chitty add`/`edit --depends-on` (`Repo.check_dependencies` and `Repo._references`): accept a foreign ID that resolves; refuse one that does not, with the error above.
- `chitty check` dependency loop (`check()` in `src/chitty/check.py`): report the error as `depends_on PLTH-812: <error>`.
- Selection (`_selection_facts` in `src/chitty/store.py`) and an explicitly named ticket (`chitty run APP-1`, the dependency loop near the `cannot run` errors): done when done or archived; otherwise unfinished with its status, so `chitty list` shows `waits on PLTH-812`, or `waits on PLTH-812 (dropped)` as for a local dropped dependency, and the ticket is not run; a resolution error makes it broken, and it is not run.

Foreign IDs are left out of cycle detection and renumbering. The blocked-ticket warning (`every depends_on ticket is done`) never fires for a ticket with a foreign dependency. Local dependencies behave exactly as today. Update `docs/plan/dependencies.md` and `docs/plan/task-file.md`, which say dependencies are local.

## Acceptance Criteria

- [ ] `tests/test_cross_project_dependencies.py::test_waits_until_foreign_ticket_done`: two registered repositories (temporary `XDG_DATA_HOME`, prefixes `APP` and `PLTH`, `PLTH` with `main_branch = "trunk"`). `chitty edit APP-1 --depends-on PLTH-1` succeeds while `PLTH-1` is `todo`; `chitty next` does not select `APP-1`, `chitty run APP-1` refuses it, and `chitty list` shows `waits on PLTH-1`. With `PLTH-1` set `done` only on another `PLTH` branch, nothing changes; once `done` is on `trunk`, `chitty next` selects `APP-1` and the waiting line is gone.
- [ ] `tests/test_cross_project_dependencies.py::test_dropped_foreign_ticket`: with `PLTH-1` dropped on `trunk`, `chitty list` in `APP` shows `waits on PLTH-1 (dropped)`; with it archived as done, there is no waiting line.
- [ ] `tests/test_cross_project_dependencies.py::test_bad_foreign_ids`: for each of the three errors above, `chitty add --depends-on` refuses with it; and for an existing ticket already naming the ID, `chitty check` reports `depends_on <ID>: <error>`, `chitty list` shows it broken, and neither `chitty next` nor `chitty run <ID>` runs it.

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
