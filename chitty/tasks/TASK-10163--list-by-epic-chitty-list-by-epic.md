---
title: 'List by epic: `chitty list --by-epic`'
status: done
labels:
  - epic:TASK-10150
created: 2026-11-30
moved_from: TASK-YAWNKY
---

## Description

Decided by the person, 2026-11-30: a `chitty list --by-epic` option, so a person can see how open tickets are grouped. Today a group shows only one at a time, with `chitty list -l epic:<ID>`.

Rules, settled while planning:

- The usual filters choose the listed tickets as today; `--by-epic` arranges them in groups. Without it nothing changes.
- Heads: every `<value>` in the first `epic:<value>` label of a listed ticket names a group. If `<value>` is the ID of a ticket in `repo.tasks(context, "active")` for the selected contexts, that ticket heads the group, shown even when the filters leave it out (most parents are in `backlog`, which the default list hides). Otherwise the head is the text `epic:<value>`.
- Members: a listed ticket that is not a head is a member of the group its first `epic:` label names, or of a last "no epic" group if it has none. A head's own `epic:` label is ignored, so groups are one level deep and a cycle (A labelled `epic:B`, B labelled `epic:A`) gives two heads with no members.
- Groups come in the order of their first listed ticket (member or head) in the usual list order; members keep that order; "no epic" is last and left out when empty.
- Terminal output: the head as a normal list row with the usual columns, or a bare `epic:<value>` line; then its members as rows indented two spaces. The last group starts with a bare `no epic` line.
- Plain output (`plain_list`, when stdout is not a terminal): one `## <head> (<member count>)` heading per group instead of per status, where `<head>` is `<ID> <title> [<status>]` or `epic:<value>`, then one line per member as today. Heads get no row of their own. The last heading is `## no epic (<count>)`.
- `--by-epic` with `--json` or `--blockers` is a usage error, as `--needs-human` with `--status` is. JSON readers already get `labels`.

Where: put the grouping in a pure function `epic_groups` in `src/chitty/store.py` beside `ordered`, taking the listed tickets (in list order) and a `dict[str, StoredTask]` of the selected contexts' active tickets keyed by ID, and returning groups of (epic value or `None`, head ticket or `None`, members). `list_` in `src/chitty/cli.py` is already long: move the terminal row into a helper rather than copying it. Update the `chitty list` part of `docs/plan/cli.md`.

Out of scope: the MCP list tool and nested epics.

## Acceptance Criteria

- [ ] New property test `tests/test_list_by_epic.py::test_epic_groups_keep_every_ticket_once`, using Hypothesis: for generated listed tickets whose `epic:` labels name listed tickets (cycles included), unlisted active tickets, unknown IDs, or plain names, every listed ticket appears exactly once across the groups, as a member or as a head; members keep their input order; no head is a member; the `None` group, if present, is last and holds exactly the listed tickets that have no `epic:` label and are not heads.
- [ ] New test `tests/test_list_by_epic.py::test_list_by_epic_shows_heads_and_members` with the `cli` fixture (which already makes output a 100-column terminal): a `backlog` parent, two `todo` tickets labelled `epic:<parent ID>`, a `todo` ticket labelled `epic:some-name` and an unlabelled `todo` ticket. `chitty list --by-epic` prints the parent row, its two members indented two spaces, `epic:some-name` and its one member indented, then `no epic` and the unlabelled ticket. With `chitty.cli._terminal_columns` patched to return `None`, it prints `## <parent ID> <parent title> [backlog] (2)`, `## epic:some-name (1)` and `## no epic (1)` headings, each followed by its members.
- [ ] New test `tests/test_list_by_epic.py::test_list_by_epic_refuses_json_and_blockers`: `chitty list --by-epic --json` exits non-zero with a message containing `--by-epic` and `--json`, and `chitty list --by-epic --blockers` with one containing `--by-epic` and `--blockers`. Regression tests: the existing `chitty list` tests in `tests/test_cli.py`, `tests/test_list_plain.py` and `tests/test_list_glyphs.py` pass unchanged.

## Plan

Group ordered filtered tickets using all active tickets in selected contexts, render shared row formats for epic groups, validate incompatible options, and add property and CLI coverage plus documentation.

## Notes

### 2026-12-03T13:59:42Z rosy-amber-raven

Decided: an epic named only by a listed head still gets an empty group -> show it, because every first epic label names a group while heads cannot be members.

### 2026-12-03T14:06:00Z calm-yellow-jay

Reviewed: Grouping and rendering meet the ticket requirements.
1: pass - property test passes; on merge base, pytest collection fails because epic_groups cannot be imported.
2: pass - CLI test passes; on merge base it fails with No such option '--by-epic'.
3: pass - option test and existing list regression tests pass; on merge base the option test fails because the error omits --json. make check passes; focused pytest reports 140 passed.

## Summary

Added epic grouping for terminal and plain list output, including filtered-out active heads, option validation, documentation and property/CLI tests. make check and make test passed; focused list tests also passed after the final grouping and width adjustments.

## History

- 2026-11-30T22:42:41Z sunny-bronze-yellowhammer → backlog
- 2026-11-30T22:42:43Z sunny-bronze-yellowhammer: renumbered from TASK-YAWNKY
- 2026-12-01T16:42:32Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-03T10:53:29Z plan-loop: changed owner
- 2026-12-03T10:53:29Z plan-loop to-plan → planning
- 2026-12-03T10:54:57Z plan-loop: changed title, description, acceptance criteria
- 2026-12-03T10:54:57Z plan-loop planning → cold-read
- 2026-12-03T10:55:55Z plan-loop: changed description, acceptance criteria
- 2026-12-03T10:55:55Z plan-loop cold-read → planning
- 2026-12-03T10:56:01Z plan-loop planning → cold-read
- 2026-12-03T10:56:55Z plan-loop: changed description, acceptance criteria
- 2026-12-03T10:56:55Z plan-loop cold-read → planning
- 2026-12-03T10:56:58Z plan-loop planning → to-approve
- 2026-12-03T11:38:10Z human: changed owner
- 2026-12-03T11:38:10Z human to-approve → todo
- 2026-12-03T13:52:08Z rosy-amber-raven todo → doing
- 2026-12-03T13:54:27Z rosy-amber-raven: wrote the plan
- 2026-12-03T13:59:42Z rosy-amber-raven: changed notes, summary
- 2026-12-03T14:01:41Z rosy-amber-raven doing → review
- 2026-12-03T14:06:00Z calm-yellow-jay: changed notes
- 2026-12-03T14:06:00Z calm-yellow-jay review → done
