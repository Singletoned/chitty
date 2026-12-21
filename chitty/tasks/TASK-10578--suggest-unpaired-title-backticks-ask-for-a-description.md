---
title: 'Suggest: unpaired title backticks, ask for a description'
status: todo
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

- [ ] `tests/test_inbox.py::test_suggest_title_only_markdown_errors` shows that the titles ``an odd ` here`` and ``see foo`bar` here``, each sent with no description and with a blank one, as a suggestion and as an observation, are refused with the full message `title cannot be stored as a description: <problem>; provide a description`, and leave no file in the inbox. Fixed examples suit this: there are only two kinds of problem.
- [ ] Regression tests: `tests/test_inbox.py::test_suggest_keeps_other_refusal_messages` (new) checks the full current messages for the title `# x` with no description, and for the description ``an odd ` here`` with a valid title.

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
