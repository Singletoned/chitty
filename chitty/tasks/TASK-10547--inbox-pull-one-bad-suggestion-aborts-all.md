---
title: 'Inbox pull: one bad suggestion aborts all'
status: done
labels:
  - bug
  - needs-minor
created: 2026-12-17
moved_from: TASK-RK9H8C
---

## Description

One suggestion with broken Markdown stops `chitty inbox --pull` importing any of them. On 2026-12-16 a pull of 23 suggestions imported none because one quoted an error message containing backticks ("Description has broken backticks: code span starts inside a word"). The planner had to pull the other 22 by `--id`, then add the bad one by hand and dismiss it.

"Description Markdown errors" below means the error-level Markdown problems `chitty check` reports for a ticket's Description (today, the broken-backtick checks in `src/chitty/check.py`). Other checks `chitty add` runs (dependencies, priorities, Git state) do not apply.

Two changes, in `src/chitty/inbox.py` so the CLI and MCP share them:

1. `chitty suggest` (suggestions and observations) refuses a description with Description Markdown errors, using the same message, and writes no file. The sender can fix the text while they still have it.
2. `pull` checks each claimed suggestion for Description Markdown errors before importing, even when `autocommit` is off. It imports the ones that pass, as today, and leaves each one that fails in the inbox, unclaimed, for the planner to dismiss.

Reporting: `chitty inbox --pull` prints `pulled <ticket ID>` lines as today, then one line per skipped suggestion on stderr giving its inbox ID (as `chitty inbox` lists it) and the check message, and exits non-zero, since the pull did not finish. When every suggestion is skipped it does not say "no suggestions waiting". The MCP `inbox` tool with `pull=true` returns the skipped inbox IDs and messages as well as the ticket IDs; the result shape is the worker's choice.

Out of scope: requests from `chitty insist`; suggestion files with unreadable frontmatter (they still stop the pull); fixing bad text automatically.

Regression tests: `tests/test_inbox.py::test_pull_releases_invalid_suggestion_and_restores_config`, `tests/test_property_inbox.py::test_pull_selected_ids_imports_only_those`, `tests/test_property_inbox.py::test_accepted_suggestion_pulls_with_the_same_title_and_description`.

## Acceptance Criteria

- [x] #1 New test `tests/test_inbox.py::test_suggest_refuses_description_markdown_errors`: `suggest` with the description ``see foo`bar` here``, and with ``an odd ` here``, each as a suggestion and as an observation, raises an error naming the matching problem ("code span starts inside a word" or "unpaired backtick") and leaves the inbox unchanged.
- [x] #2 New Hypothesis property test `tests/test_property_inbox.py::test_pull_skips_suggestion_with_markdown_errors`: with varying numbers of valid suggestions and of suggestion files written directly whose description has either an unpaired backtick or a code span starting inside a word (the fixture has `autocommit` off), `pull` creates exactly one ticket per valid suggestion, reports every bad inbox ID with its check message, and leaves every bad file in the inbox unclaimed.
- [x] #3 New test `tests/test_inbox.py::test_cli_pull_reports_skipped_suggestion`: with one valid and one bad suggestion, `chitty inbox --pull` prints `pulled <ticket ID>` for the created ticket, puts the bad inbox ID and its check message on stderr, and exits non-zero; with only the bad one, it does not print "no suggestions waiting" and exits non-zero.
- [x] #4 New test `tests/test_mcp.py::test_mcp_pull_reports_skipped_suggestion`: the MCP `inbox` tool with `pull=true` returns the created ticket ID and the skipped inbox ID with its check message.

## Plan

Reuse Description backtick validation for suggestions and claimed imports; return imported IDs and skipped errors to CLI and MCP, release invalid claims, and cover all surfaces with regression and property tests.

## Notes

### 2026-12-18T00:19:17Z upbeat-ochre-adder

Before the fix all four new test cases failed: suggestion validation (four variants), CLI partial pull, property pull, and MCP partial pull. Decided: pull results use task_ids and skipped fields, because both front ends need explicit partial-success details.

### 2026-12-18T00:22:52Z upbeat-ochre-adder

Full suite exposed an outdated stdin property assumption: test_suggest_bare_stdin expected invalid Markdown input `a` with an opening backtick to succeed. Updated it to compare both input modes on rejection as well as success.

### 2026-12-18T00:25:41Z upbeat-ochre-adder

Decided: MCP inbox pull returns an object with task_ids and skipped even on complete success, because a consistent result shape makes partial failures explicit; this changes the previous list result.

### 2026-12-18T00:34:44Z plucky-pearl-raven

Reviewed: make check passed; focused tests and the three specified regression tests passed (10 cases).
1: pass - test_suggest_refuses_description_markdown_errors passed; on the merge base all four variants failed with DID NOT RAISE ChittyError.
2: pass - test_pull_skips_suggestion_with_markdown_errors passed; on the merge base it failed because the pull result was a list without task_ids.
3: pass - test_cli_pull_reports_skipped_suggestion passed; on the merge base it failed because the partial pull exited 0.
4: pass - test_mcp_pull_reports_skipped_suggestion passed; on the merge base it failed because the pull result was a list rather than the reporting object.

## Summary

Reject invalid suggestion Markdown at submission; pull valid suggestions while releasing and reporting invalid ones via CLI and MCP. MCP pull now returns task_ids and skipped. Verified make check, make test (2103 passed), and focused tests.

## History

- 2026-12-17T20:20:56Z able-zinc-jay → backlog
- 2026-12-17T20:20:56Z able-zinc-jay: changed notes
- 2026-12-17T20:22:23Z able-zinc-jay: changed labels
- 2026-12-17T20:22:29Z able-zinc-jay: changed title
- 2026-12-17T20:23:11Z able-zinc-jay: renumbered from TASK-RK9H8C
- 2026-12-17T20:30:02Z able-zinc-jay backlog → to-plan
- 2026-12-17T21:38:59Z plan-loop: changed owner
- 2026-12-17T21:38:59Z plan-loop to-plan → planning
- 2026-12-17T21:40:15Z plan-loop planning → cold-read
- 2026-12-17T21:40:44Z plan-loop: cold read
- 2026-12-17T21:40:45Z plan-loop cold-read → planning
- 2026-12-17T21:40:53Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-17T21:40:57Z plan-loop planning → cold-read
- 2026-12-17T21:41:20Z plan-loop: cold read
- 2026-12-17T21:41:21Z plan-loop cold-read → planning
- 2026-12-17T21:41:36Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:41:40Z plan-loop planning → cold-read
- 2026-12-17T21:42:03Z plan-loop: cold read
- 2026-12-17T21:42:11Z plan-loop cold-read → planning
- 2026-12-17T21:42:33Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:42:43Z plan-loop planning → cold-read
- 2026-12-17T21:43:24Z plan-loop: cold read
- 2026-12-17T21:43:33Z plan-loop cold-read → planning
- 2026-12-17T21:43:48Z plan-loop: changed description, acceptance criteria
- 2026-12-17T21:43:48Z plan-loop planning → to-approve
- 2026-12-17T21:44:34Z plan-loop: changed owner
- 2026-12-17T23:15:40Z human to-approve → todo
- 2026-12-18T00:13:50Z upbeat-ochre-adder todo → doing
- 2026-12-18T00:18:21Z upbeat-ochre-adder: ran work with agent_command
- 2026-12-18T00:18:36Z upbeat-ochre-adder: wrote the plan
- 2026-12-18T00:19:17Z upbeat-ochre-adder: changed notes
- 2026-12-18T00:22:52Z upbeat-ochre-adder: changed notes
- 2026-12-18T00:25:41Z upbeat-ochre-adder: changed labels, notes
- 2026-12-18T00:26:05Z upbeat-ochre-adder: changed summary
- 2026-12-18T00:28:45Z upbeat-ochre-adder: changed owner
- 2026-12-18T00:28:45Z upbeat-ochre-adder doing → review
- 2026-12-18T00:33:37Z plucky-pearl-raven: ran review with agent_command
- 2026-12-18T00:34:44Z plucky-pearl-raven: changed notes; ticked acceptance criteria
- 2026-12-18T00:34:44Z plucky-pearl-raven review → done
