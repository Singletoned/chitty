---
title: Positional filter tokens `@owner` `+label`
status: todo
labels:
  - epic:TASK-10513
priority: medium
depends_on:
  - TASK-10524
  - TASK-10526
  - TASK-10527
created: 2026-12-17
moved_from: TASK-KFM77H
---

## Description

The person prefers typing filters as bare words: `chitty list @human +bug`, `chitty next +bug`, `chitty run @codex epic:TASK-7`. Let `list`, `next` and `run` take positional tokens alongside their options.

- Each positional argument is one filter: a token starting with `@` is an owner, parsed by the owner function from `TASK-10526`; a token starting with `+` or `#`, or containing `:`, is a label, parsed by `parse_label`. Any other token is refused with an error naming it and the accepted forms. Malformed prefixed tokens fail with those parsers' errors.
- Tokens combine with options: labels from both must all match; one owner may be given any number of times, but two different owners across tokens and `--owner` is a usage error. Tokens are merged into the options before any other option check, so a positional owner is refused wherever `--owner` is.
- For `run`, only arguments before `--` are filters; arguments after `--` still go to the agent untouched. `run --loop` passes the filters to its children as options.
- The classification is one pure function shared by the three commands.

Out of scope: tokens on `add` and `edit`, the MCP tools (they take structured parameters).

## Acceptance Criteria

- [ ] Hypothesis property test for the classifier (new `tests/test_filter_tokens.py`): any mix of valid tokens and options with at most one distinct owner gives the same owner and label set as the option-only equivalent, repeats included; a token with none of the accepted forms raises naming it.
- [ ] New tests in `tests/test_filter_tokens.py`: `chitty list @human +x` lists the same tickets as `chitty list --owner human -l x`; `chitty next +x` names the same ticket as `chitty next -l x`; `chitty list bug`, `chitty list @a @b` and `chitty list @a --owner b` exit non-zero naming the conflict or token.
- [ ] New tests in `tests/test_run_label.py`: `chitty run +x -- +y @codex` starts the ticket labelled `x` and passes exactly `+y @codex` to the agent; `chitty run --loop +x` passes `-l x` to the child; `chitty run @codex --errors` exits with status 2.

## History

- 2026-12-17T10:42:05Z golden-white-urchin → planning
- 2026-12-17T10:42:11Z golden-white-urchin: changed dependencies
- 2026-12-17T10:42:17Z golden-white-urchin planning → cold-read
- 2026-12-17T10:42:54Z golden-white-urchin: cold read
- 2026-12-17T10:42:55Z golden-white-urchin cold-read → planning
- 2026-12-17T10:43:55Z golden-white-urchin: changed description, acceptance criteria
- 2026-12-17T10:44:00Z golden-white-urchin planning → cold-read
- 2026-12-17T10:44:32Z golden-white-urchin: cold read
- 2026-12-17T10:44:32Z golden-white-urchin cold-read → planning
- 2026-12-17T10:44:53Z golden-white-urchin: changed acceptance criteria
- 2026-12-17T10:44:54Z golden-white-urchin planning → cold-read
- 2026-12-17T10:45:18Z golden-white-urchin: cold read
- 2026-12-17T10:45:19Z golden-white-urchin cold-read → planning
- 2026-12-17T10:45:41Z golden-white-urchin planning → todo
- 2026-12-17T10:45:44Z golden-white-urchin: renumbered from TASK-KFM77H
