---
title: 'Shared state: project records replace reading other checkouts'
status: todo
labels:
  - epic:cross-project
priority: high
created: 2026-12-11
moved_from: TASK-WVEHDG
---

## Description

Projects need data about each other (prefixes now; requests and their tickets' status next) without reading other repositories: agents may soon run in containers that see only their own checkout. Today `project_prefixes()` (`src/chitty/config.py`) loads each registered project's checkout to read its prefix.

All cross-project data goes through one new module, `src/chitty/shared_state.py`, the only code that reads or writes its storage. Callers pass and get plain values, never paths, so storage can become a service later without changing them. For now it is files under `chitty_data_path() / "shared"`, one file per record, written atomically (temporary file, then rename); a write never changes another record.

- `record_project(slug: str, prefix: str) -> None` replaces that project's record. A slug not matching `PROJECT_NAME_RE` (`src/chitty/config.py`) or a prefix not matching `[A-Z]+` raises `ChittyError`.
- `project_prefixes() -> dict[str, list[str]]` moves here: it maps each recorded prefix to the sorted slugs using it, from records only. The check warning (`check.py`, `prefix ... is also used by ...`) uses it unchanged. Delete the old checkout-reading version.

Whole-repository `chitty check` and `chitty init`, in a main checkout with a configured `project`, call `record_project` with its ticket prefix (`config.contexts[config.default_context].prefix`). Linked worktrees, path-limited checks and runs with `CHITTY_READ_ONLY=1` do not record. The warning stays whole-repository only, as today; read-only and worktree whole-repository checks still report it from existing records.

## Acceptance Criteria

- [ ] `tests/test_shared_state.py::test_project_prefixes`: a Hypothesis property: for any sequence of `record_project` calls with slugs matching `PROJECT_NAME_RE` and prefixes matching `[A-Z]+` (temporary `XDG_DATA_HOME`), `project_prefixes()` equals the mapping built from each slug's last call, with sorted slug lists; an invalid slug or prefix raises `ChittyError` and changes no record.
- [ ] `tests/test_check.py::test_check_warns_from_recorded_projects`: repositories `echo-a` and `echo-b` with prefix `ECHO`; after whole-repository `chitty check` in `echo-a`, its checkout is deleted; `chitty check` in `echo-b` still prints `prefix ECHO is also used by echo-a; choose a unique prefix (see chitty init)` as a warning and exits 0.
- [ ] `tests/test_check.py::test_check_records_only_from_main_checkout`: `chitty init` records the project; after its prefix changes, a whole-repository `chitty check` in a linked worktree, `chitty check <ticket path>` in the main checkout and `CHITTY_READ_ONLY=1 chitty check` each leave the old prefix in `project_prefixes()`; a whole-repository `chitty check` in the main checkout then records the new one.

## History

- 2026-12-11T23:50:57Z youthful-russet-wren → planning
- 2026-12-11T23:52:55Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:53:24Z youthful-russet-wren: cold read
- 2026-12-11T23:53:28Z youthful-russet-wren cold-read → planning
- 2026-12-11T23:56:02Z youthful-russet-wren: changed description
- 2026-12-11T23:56:08Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T23:56:12Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T23:57:12Z youthful-russet-wren planning → cold-read
- 2026-12-11T23:57:39Z youthful-russet-wren: cold read
- 2026-12-11T23:57:44Z youthful-russet-wren cold-read → planning
- 2026-12-12T00:02:11Z youthful-russet-wren planning → todo
- 2026-12-12T00:02:21Z youthful-russet-wren: renumbered from TASK-WVEHDG
