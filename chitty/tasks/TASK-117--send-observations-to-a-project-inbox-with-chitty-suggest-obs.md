---
title: Send observations to a project inbox with `chitty suggest --observation`
status: done
priority: high
depends_on:
  - TASK-104
created: 2026-11-03
---

## Description

Agents notice things nobody asks about (a misleading doc, a slow setup, a criterion they had to guess) without knowing what should change. A suggestion becomes a backlog ticket, so that evidence is either lost or turned into work nobody planned. Decided with the person, 2026-11-27: observations go to the project's inbox, beside suggestions, but never become tickets; a retro reads them. The machine-local inbox already works from any repository, worktree or session and writes one file per message, so nothing conflicts.

In `src/chitty/inbox.py` (`cli.py` and `mcp.py` stay thin):

- `suggest` takes a keyword-only `observation: bool`. When true it writes the same file, with the same validation and frontmatter (`origin`, `task`), as `observation-<uuid>.md` instead of `suggestion-<uuid>.md`. `waiting`, `claim`, `pull` and `cleanup_completed` only match `suggestion-*`, so observations are never pulled, removed or counted as waiting.
- New `list_observations(repo: Repo) -> list[dict[str, object]]`: like `list_waiting`, over `observation-*.md`.

CLI and MCP:

- `chitty suggest --observation PROJECT TITLE [-d ...] [--task ID]`; the MCP `suggest` tool gets `observation: bool = False`.
- `chitty inbox --observations [--json]` lists them as `chitty inbox` lists suggestions (`origin  created  title`, or `no observations` on stderr); with `--pull` it is a usage error. The MCP `inbox` tool is unchanged: the retro reads observations with the CLI.

Docs: one line in `docs/plan/cli.md` beside `suggest`, and one row in the loop table in `docs/plan/pipeline-and-feedback.md` (sensor: agent observations in the inbox; changes: what the retro decides).

Tests (inbox tests inherit `RepoTestCase`):

- Property, with Hypothesis, beside `test_accepted_suggestion_pulls_with_the_same_title_and_description` and with its strategies: every accepted `suggest(..., observation=True)` adds exactly one entry to `list_observations` whose title and `task` match and whose description is `_expected_description(description)`; it adds nothing to `waiting`; and after `pull`, which imports nothing, the entry is still listed unchanged. A rejected input leaves both listings unchanged. Include an `@example` that is accepted, so the test cannot pass by rejecting everything.
- CLI, in `tests/test_inbox.py`: after `chitty suggest --observation <project> "Slow setup" -d "x" --task TASK-1`, `chitty inbox --observations --json` lists it, `chitty inbox` prints `no suggestions waiting`, and `chitty inbox --observations --pull` exits with a usage error.

Out of scope: deleting or archiving observations after a retro (decided with the first retro, `TASK-112`); telling agents to use it (`TASK-10083`).

## Acceptance Criteria

- [x] The new property test in `tests/test_property_inbox.py` and the CLI test in `tests/test_inbox.py` pass, and fail before the change (record both runs in a note)
- [x] Regression tests: the existing `tests/test_inbox.py` and `tests/test_property_inbox.py` tests pass; `docs/plan/cli.md` and the loop table in `docs/plan/pipeline-and-feedback.md` mention observations; `make check` passes

## Plan

Add failing property and CLI coverage, implement observation storage and listing through the existing inbox paths, update the two design notes, then run checks and hand off.

## Notes

Before implementation both focused tests failed: the property found list_observations missing and the CLI rejected --observation. Decided: absent observation description -> store the normalized backlog description, because the required property expects it while existing suggestion files remain unchanged.

Clarification: missing observation descriptions use the backlog description when listed; the stored file remains identical to a suggestion.

After implementation: focused inbox and property tests passed (21 passed); make check passed (1353 passed).

Reviewed: Observation storage, CLI, MCP and full diff checked.
1: pass - Focused tests pass in the branch; applying both test changes to the merge-base and running pytest on the two new tests gives 2 failures: missing --observation and missing list_observations, respectively.
2: pass - TEST_TIER=check .venv/bin/python -m pytest -q tests/test_inbox.py tests/test_property_inbox.py: 21 passed; make check: 1355 passed, 724 subtests passed. Both requested design documents mention observations.

## Summary

Observations can be sent by CLI or MCP and listed separately by CLI; pull leaves them untouched. Added property and CLI coverage and updated the design notes.

## History

- 2026-11-03T10:45:23Z lively-panda → backlog
- 2026-11-11T10:17:18Z vivid-yellowhammer: changed parent
- 2026-11-27T10:51:50Z mellow-umber-urchin backlog → planning
- 2026-11-27T10:52:15Z mellow-umber-urchin: replaced notes; changed title, description, acceptance criteria
- 2026-11-27T10:53:23Z mellow-umber-urchin planning → cold-read
- 2026-11-27T10:54:41Z mellow-umber-urchin: changed description
- 2026-11-27T10:54:41Z mellow-umber-urchin cold-read → planning
- 2026-11-27T10:54:48Z mellow-umber-urchin planning → todo
- 2026-11-27T12:09:26Z zesty-teal-dormouse todo → doing
- 2026-11-27T12:13:09Z zesty-teal-dormouse: wrote the plan
- 2026-11-27T12:13:50Z zesty-teal-dormouse: changed notes
- 2026-11-27T12:17:36Z zesty-teal-dormouse: changed notes
- 2026-11-27T12:30:39Z zesty-teal-dormouse: changed notes, summary
- 2026-11-27T12:35:44Z zesty-teal-dormouse doing → review
- 2026-11-27T12:45:46Z friendly-navy-zander: changed notes; ticked acceptance criteria
- 2026-11-27T12:45:46Z friendly-navy-zander review → done
