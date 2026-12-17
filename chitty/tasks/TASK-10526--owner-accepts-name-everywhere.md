---
title: '`--owner` accepts `@name` everywhere'
status: todo
labels:
  - epic:TASK-10513
priority: medium
depends_on:
  - TASK-10524
created: 2026-12-17
moved_from: TASK-TXTB8J
---

## Description

Labels take `@name` for an owner, but `--owner` does not: `chitty list --owner @human` silently matches nothing, because it compares `@human` with the stored owner `human`. Make every `--owner` option, and every MCP `owner` parameter, accept `@name` as well as `name`.

- One pure function in `src/chitty/model.py` turns an owner as typed into the stored owner: `@name` gives `name`, plain `name` is unchanged. A name after `@` follows the same rule as `parse_label` after `TASK-10524` (not empty, not starting with `+`, `#` or `@`); a refused value raises an error naming it.
- Apply it at each entry point before the value is used: CLI `add`, `edit`, `list`, `next`, `run`; MCP `add`, `edit`, `list`, `next`. `''` on `edit` still unsets the owner. After conversion, each command behaves exactly as if given the plain name, including its existing refusals (such as `run` refusing `human`).
- Update the `--owner` help where it describes the value.

Out of scope: what `--owner human` selects in `list` and `next` (other tickets under `epic:TASK-10513`).

## Acceptance Criteria

- [ ] Hypothesis property test for the new function in `tests/test_owner_label.py`: for any valid name, `"@" + name` and `name` give the same stored owner `name`; `@`, `@@x`, `@#x` and `@+x` raise.
- [ ] Parameterized test in `tests/test_owner_label.py`, one case per entry point (CLI `add`, `edit`, `list`, `next`, `run`; MCP `add`, `edit`, `list`, `next`), with fixtures in which plain `codex` selects or stores something (a ticket owned by `codex` that `list`, `next` and `run` pick; for `run`, a `codex` entry in `agent_commands`): given `@codex` each gives the same exit status and output, or stored owner, as given `codex`. Each case fails on the unfixed code.
- [ ] New test in `tests/test_owner_label.py`: `--owner ''` on CLI `edit`, and `owner=""` on MCP `edit`, still unset the owner; `chitty edit <ID> --owner @` exits non-zero naming `@`.

## History

- 2026-12-17T10:42:03Z golden-white-urchin → planning
- 2026-12-17T10:42:17Z golden-white-urchin planning → cold-read
- 2026-12-17T10:42:47Z golden-white-urchin: cold read
- 2026-12-17T10:42:48Z golden-white-urchin cold-read → planning
- 2026-12-17T10:43:52Z golden-white-urchin: changed dependencies, description, acceptance criteria
- 2026-12-17T10:44:00Z golden-white-urchin planning → cold-read
- 2026-12-17T10:44:22Z golden-white-urchin: cold read
- 2026-12-17T10:44:23Z golden-white-urchin cold-read → planning
- 2026-12-17T10:44:52Z golden-white-urchin: changed acceptance criteria
- 2026-12-17T10:44:54Z golden-white-urchin planning → cold-read
- 2026-12-17T10:45:29Z golden-white-urchin: cold read
- 2026-12-17T10:45:30Z golden-white-urchin cold-read → planning
- 2026-12-17T10:45:38Z golden-white-urchin planning → todo
- 2026-12-17T10:45:44Z golden-white-urchin: renumbered from TASK-TXTB8J
