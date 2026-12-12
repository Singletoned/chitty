---
title: Search archived tickets with `chitty list`
status: done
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

- [x] New Hypothesis property test `tests/test_list_search_archive.py::test_search_matches_active_and_archived`. Vary: tickets with generated titles and statuses other than `dropped` (which cannot be archived), no body text, some archived with `chitty archive <ID>`; a search text, sometimes `""`; a non-empty set of statuses. Always include at least one active and one archived ticket whose title contains the search text and whose status is in the set. Property: the IDs from `chitty list --search <text> -s <status>... --json` and from the MCP `list(status=[...], search=<text>)` both equal the IDs of tickets, active or archived, whose status is in the set and whose title contains the text ignoring case.
- [x] Regression test `tests/test_list_search_archive.py::test_all_without_search_omits_archived`: neither `chitty list --all --json` nor the MCP `list(all=True)`, with no search, lists an archived ticket.
- [x] Regression test `tests/test_list_search_archive.py::test_blockers_search_skips_archived`: with an archived ticket whose title matches, `chitty list --blockers --all --search <text>` exits 0 and does not list it.

## Plan

Add property and regression tests for CLI and MCP archive searches, confirm the property fails on current code, then select all tickets only for searches outside blockers and queue. Update help and planning documentation, run formatting and checks, and commit.

## Notes

### 2026-12-12T19:32:31Z mellow-dusky-yellowhammer

Test fixture surprise: an empty Description section is invalid on archive; omit the section entirely to represent no body text.

### 2026-12-12T19:33:02Z mellow-dusky-yellowhammer

Decided: no-body fixtures -> remove Description after archiving, because archive validates that Description exists and is nonempty.

### 2026-12-12T19:33:33Z mellow-dusky-yellowhammer

Correction: list also requires Description, so no-body fixtures are impossible. Decided: use a constant nonmatching symbol as body, preserving title-only search expectations.

### 2026-12-12T19:33:57Z mellow-dusky-yellowhammer

Before fix: property failed for empty search and backlog status: CLI returned TASK-1 but omitted archived TASK-2.

### 2026-12-12T19:48:15Z vivid-silver-lapwing

Reviewed: make check and make test passed (1993 tests). The constant nonmatching body is a sensible substitute for invalid empty descriptions.
1: pass - property passed on the branch; in a detached merge-base worktree, pytest of test_search_matches_active_and_archived failed for search='', status=backlog: CLI omitted TASK-2. With branch CLI alone applied, the same test failed at the MCP assertion, also omitting TASK-2.
2: pass - test_all_without_search_omits_archived passed for CLI and MCP.
3: pass - test_blockers_search_skips_archived passed.

## Summary

CLI and MCP searches include archived tickets; blockers and unsearched lists remain active-only. Added property and regression tests and updated help and guides. make check and make test pass.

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
- 2026-12-12T19:29:03Z mellow-dusky-yellowhammer todo → doing
- 2026-12-12T19:31:21Z mellow-dusky-yellowhammer: ran work with agent_command
- 2026-12-12T19:31:35Z mellow-dusky-yellowhammer: wrote the plan
- 2026-12-12T19:32:31Z mellow-dusky-yellowhammer: changed notes
- 2026-12-12T19:33:02Z mellow-dusky-yellowhammer: changed notes
- 2026-12-12T19:33:33Z mellow-dusky-yellowhammer: changed notes
- 2026-12-12T19:33:57Z mellow-dusky-yellowhammer: changed notes
- 2026-12-12T19:40:32Z mellow-dusky-yellowhammer: changed owner, summary
- 2026-12-12T19:40:32Z mellow-dusky-yellowhammer doing → review
- 2026-12-12T19:43:47Z vivid-silver-lapwing: ran review with agent_command
- 2026-12-12T19:48:15Z vivid-silver-lapwing: changed notes; ticked acceptance criteria
- 2026-12-12T19:48:15Z vivid-silver-lapwing review → done
