---
title: 'Suggest: unpaired title backticks, ask for a description'
status: done
priority: low
created: 2026-12-21
moved_from: TASK-CGPN2R
---

## Description

`chitty suggest` without a description uses the title as the description. If that title has a backtick problem, the error blames a field the sender never gave:

```
$ chitty suggest demo 'an odd ` here'
Error: Description has broken backticks: unpaired backtick on line 1; check the pairs
```

The same title is accepted when a description is given with `-d`. For other titles that cannot be a description, such as `# x`, the error already says so and asks for one: `title cannot be stored as a description; provide a description`.

When no description is given (or it is blank) and the title has a backtick problem, make the error say that, with the problem included so the sender can fix a typo instead:

```
Error: title cannot be stored as a description: unpaired backtick on line 1; provide a description
```

This covers both problems `code_span_problems` finds: an unpaired backtick, and a code span that starts inside a word. How to show several problems in one title is left to the worker. It applies to suggestions and observations, from the CLI and MCP, which share `suggest` in `src/chitty/inbox.py`.

Out of scope: which titles are accepted, the error for a description the sender did give, and the existing message for titles such as `# x`.

## Acceptance Criteria

- [x] `tests/test_inbox.py::test_suggest_title_only_markdown_errors` shows that the titles ``an odd ` here`` and ``see foo`bar` here``, each sent with no description and with a blank one, as a suggestion and as an observation, are refused with the full message `title cannot be stored as a description: <problem>; provide a description`, and leave no file in the inbox. Fixed examples suit this: there are only two kinds of problem.
- [x] Regression tests: `tests/test_inbox.py::test_suggest_keeps_other_refusal_messages` (new) checks the full current messages for the title `# x` with no description, and for the description ``an odd ` here`` with a valid title.

## Plan

Add fixed-example inbox tests for title-only markdown failures and existing refusal messages; verify the new cases fail, then report title-derived code span problems separately while preserving supplied-description errors. Run formatting, checks and tests.

## Notes

### 2026-12-22T20:02:48Z intrepid-white-newt

Decided: multiple title problems -> join all problem messages with semicolons, because each diagnosis helps the sender fix the title.

### 2026-12-22T20:03:33Z intrepid-white-newt

Before the fix, the eight title-only cases failed with Description has broken backticks instead of the requested title message; the existing-message regression passed.

### 2026-12-22T20:17:44Z brisk-teal-vole

Reviewed:
1: pass - `pytest tests/test_inbox.py::test_suggest_title_only_markdown_errors` passes all eight cases; on the merge base with the test applied, all eight fail with the old Description error instead of the requested title error.
2: pass - `pytest tests/test_inbox.py::test_suggest_keeps_other_refusal_messages` passes. `make check` also passes.

## Summary

Title-only suggestions and observations now identify backtick problems in the title and ask for a description; supplied-description and other title errors remain unchanged. Inbox tests and make check pass.

## History

- 2026-12-21T20:41:52Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:52Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:56Z quick-zinc-ibis: changed title, priority
- 2026-12-21T20:47:56Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-CGPN2R
- 2026-12-21T23:13:17Z plan-loop to-plan → planning
- 2026-12-21T23:14:35Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-21T23:14:44Z plan-loop planning → cold-read
- 2026-12-21T23:15:13Z plan-loop: cold read
- 2026-12-21T23:15:20Z plan-loop cold-read → planning
- 2026-12-21T23:15:35Z plan-loop: changed description, acceptance criteria
- 2026-12-21T23:15:45Z plan-loop planning → cold-read
- 2026-12-21T23:16:11Z plan-loop: cold read
- 2026-12-21T23:16:17Z plan-loop cold-read → planning
- 2026-12-21T23:16:33Z plan-loop: changed description, acceptance criteria
- 2026-12-21T23:16:41Z plan-loop planning → cold-read
- 2026-12-21T23:17:03Z plan-loop: cold read
- 2026-12-21T23:17:11Z plan-loop cold-read → planning
- 2026-12-21T23:17:27Z plan-loop planning → to-approve
- 2026-12-21T23:28:43Z human to-approve → todo
- 2026-12-22T19:57:22Z intrepid-white-newt todo → doing
- 2026-12-22T20:02:33Z intrepid-white-newt: ran work with agent_command
- 2026-12-22T20:02:48Z intrepid-white-newt: changed notes; wrote the plan
- 2026-12-22T20:03:33Z intrepid-white-newt: changed notes
- 2026-12-22T20:04:04Z intrepid-white-newt: changed summary
- 2026-12-22T20:10:42Z intrepid-white-newt: changed owner
- 2026-12-22T20:10:42Z intrepid-white-newt doing → review
- 2026-12-22T20:16:56Z brisk-teal-vole: ran review with agent_command
- 2026-12-22T20:17:44Z brisk-teal-vole: changed notes; ticked acceptance criteria
- 2026-12-22T20:17:44Z brisk-teal-vole review → done
