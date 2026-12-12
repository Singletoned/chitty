---
title: Search archived tickets with `chitty list`
status: todo
labels:
  - epic:TASK-10260
created: 2026-12-03
moved_from: TASK-RSTMD8
---

## Description

`chitty list --search` and the MCP `list` tool only read active tickets: both call `repo.tasks(context, "active")` (`list_` in `src/chitty/cli.py` and `src/chitty/mcp.py`). So `src/chitty/roles/plan.md` (lines 22–23) tells planners to search archived tickets separately with `rg`. Planners check for earlier work in every ticket, so one search should cover both.

Change: when a search is given (`search is not None`, so `--search ''` counts), `chitty list` and the MCP `list` tool also read archived tickets (`repo.tasks(context, "all")`). Archived tickets keep their own status, and the existing filters in `matches` (`src/chitty/store.py`) apply to them unchanged. Without a search, nothing changes: archives stay out.

`--blockers` keeps reading active tickets only, with or without a search: `blocker_rows` in `src/chitty/store.py` looks up facts for active tickets only and would raise `KeyError` on an archived one.

Also update:

- `src/chitty/roles/plan.md`: drop the `rg` advice; `chitty list --all --search <text>` now covers archived tickets too. This shortens the guide.
- `docs/plan/cli.md`, `## list` section: say a search also reads archived tickets.
- The `--search` and `--all` help text in `src/chitty/cli.py`, and the MCP tool description.

Out of scope: `--queue`, which ignores `--search` today and stays as it is; a flag for listing archives without a search; marking archived rows in plain output (`chitty show` already says `(archived)`).

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/test_list_search_archive.py::test_search_matches_active_and_archived`. Vary: tickets with generated titles and statuses other than `dropped` (which cannot be archived), no body text, some archived with `chitty archive <ID>`; a search text, sometimes `""`; a non-empty set of statuses. Always include at least one active and one archived ticket whose title contains the search text and whose status is in the set. Property: the IDs from `chitty list --search <text> -s <status>... --json` and from the MCP `list(status=[...], search=<text>)` both equal the IDs of tickets, active or archived, whose status is in the set and whose title contains the text ignoring case.
- [ ] Regression test `tests/test_list_search_archive.py::test_all_without_search_omits_archived`: neither `chitty list --all --json` nor the MCP `list(all=True)`, with no search, lists an archived ticket.
- [ ] Regression test `tests/test_list_search_archive.py::test_blockers_search_skips_archived`: with an archived ticket whose title matches, `chitty list --blockers --all --search <text>` exits 0 and does not list it.

## History

- 2026-12-03T20:26:24Z plan-loop → backlog
- 2026-12-03T20:26:45Z plan-loop: renumbered from TASK-RSTMD8
- 2026-12-11T23:37:45Z witty-amber-marten: changed notes
- 2026-12-11T23:37:45Z witty-amber-marten backlog → to-plan
- 2026-12-12T11:18:35Z plan-loop: changed owner
- 2026-12-12T11:18:35Z plan-loop to-plan → planning
- 2026-12-12T11:19:29Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-12T11:19:33Z plan-loop planning → cold-read
- 2026-12-12T11:20:01Z plan-loop: cold read
- 2026-12-12T11:20:01Z plan-loop cold-read → planning
- 2026-12-12T11:20:12Z plan-loop: changed description, acceptance criteria
- 2026-12-12T11:20:13Z plan-loop planning → cold-read
- 2026-12-12T11:20:49Z plan-loop: cold read
- 2026-12-12T11:20:50Z plan-loop cold-read → planning
- 2026-12-12T11:21:07Z plan-loop: changed description, acceptance criteria
- 2026-12-12T11:21:08Z plan-loop planning → cold-read
- 2026-12-12T11:21:27Z plan-loop: cold read
- 2026-12-12T11:21:28Z plan-loop cold-read → planning
- 2026-12-12T11:21:33Z plan-loop: changed acceptance criteria
- 2026-12-12T11:21:33Z plan-loop planning → to-approve
- 2026-12-12T15:01:44Z human to-approve → todo
- 2026-12-12T17:05:54Z lively-bronze-quail: changed owner
