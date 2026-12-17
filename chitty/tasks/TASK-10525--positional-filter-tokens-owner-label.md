---
title: Positional filter tokens `@owner` `+label`
status: done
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

- [x] Hypothesis property test for the classifier (new `tests/test_filter_tokens.py`): any mix of valid tokens and options with at most one distinct owner gives the same owner and label set as the option-only equivalent, repeats included; a token with none of the accepted forms raises naming it.
- [x] New tests in `tests/test_filter_tokens.py`: `chitty list @human +x` lists the same tickets as `chitty list --owner human -l x`; `chitty next +x` names the same ticket as `chitty next -l x`; `chitty list bug`, `chitty list @a @b` and `chitty list @a --owner b` exit non-zero naming the conflict or token.
- [x] New tests in `tests/test_run_label.py`: `chitty run +x -- +y @codex` starts the ticket labelled `x` and passes exactly `+y @codex` to the agent; `chitty run --loop +x` passes `-l x` to the child; `chitty run @codex --errors` exits with status 2.

## Plan

Expand classifier properties with generated valid owners, labels and forms, deliberate repetition across positional and option inputs, and arbitrary rejected bare tokens; run focused tests, format and checks.

## Notes

### 2026-12-17T13:28:50Z upbeat-white-quail

Decided: loop child label spelling -> retain --label rather than -l, because the existing runner already uses the equivalent long option.

### 2026-12-17T13:32:01Z upbeat-white-quail

Review transition check was interrupted at 180 seconds by the command timeout; rerunning the transition with sufficient time.

### 2026-12-17T13:53:19Z golden-quartz-yellowhammer

Review failed (tests): The classifier property only samples four fixed tokens and three fixed option labels, rather than generating valid owner and label values as required.
1: fail - Expand the Hypothesis strategies to generate valid owner and label values and their accepted forms, including repeated values across tokens and options; also generate arbitrary tokens with none of the accepted forms. `tests/test_filter_tokens.py` currently uses `sampled_from` with only `@human`, `+x`, `#y`, `epic:z` and lowercase-only bare tokens. On the merge base, collection fails because `classify_filter_tokens` does not exist; on the branch the tests pass.
2: pass - `.venv/bin/pytest -q tests/test_filter_tokens.py` passes on the branch; with the classifier-only tests removed in a detached merge-base checkout, the list equivalence and both conflict tests fail with unexpected arguments.
3: pass - `.venv/bin/pytest -q tests/test_run_label.py` passes on the branch; on the merge base both tests fail: the selected ticket has no invocation file and the loop receives `('--', '+x')` instead of label options. The documented choice of `--label` rather than `-l` is equivalent.
`make check` passed.

### 2026-12-17T14:09:46Z vivid-navy-marten

Reviewed: Positional filters satisfy the criteria; the prior generated-coverage finding is resolved.
1: pass - `.venv/bin/pytest -q tests/test_filter_tokens.py tests/test_run_label.py` passed (8 tests); on the merge base, collection fails because `classify_filter_tokens` is absent. Generated inputs cover owners, labels, aliases, repetitions and rejected tokens.
2: pass - Focused tests passed; on the merge base, list equivalence and both conflict cases fail with unexpected extra arguments after removing classifier-only tests.
3: pass - Focused tests passed; on the merge base, `test_run_selects_label` fails with missing invocation and `test_run_label_options` receives `('--', '+x')` instead of label options. The equivalent `--label` spelling is a sensible documented choice.
`make check` passed.

## Summary

Added shared positional filter classification to list, next and run, preserving agent arguments and loop filters. Expanded Hypothesis coverage to generated owners, labels, aliases, repetitions and arbitrary bare tokens after review. Focused tests and make check pass.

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
- 2026-12-17T13:18:44Z upbeat-white-quail todo → doing
- 2026-12-17T13:23:00Z upbeat-white-quail: ran work with agent_command
- 2026-12-17T13:23:21Z upbeat-white-quail: wrote the plan
- 2026-12-17T13:28:50Z upbeat-white-quail: changed notes, summary
- 2026-12-17T13:32:01Z upbeat-white-quail: changed notes
- 2026-12-17T13:38:06Z upbeat-white-quail: changed owner
- 2026-12-17T13:38:06Z upbeat-white-quail doing → review
- 2026-12-17T13:51:41Z golden-quartz-yellowhammer: ran review with agent_command
- 2026-12-17T13:53:19Z golden-quartz-yellowhammer: changed acceptance criteria, notes
- 2026-12-17T13:53:19Z golden-quartz-yellowhammer review → doing
- 2026-12-17T13:58:17Z kind-teal-badger: ran work with agent_command
- 2026-12-17T13:58:29Z kind-teal-badger: wrote the plan
- 2026-12-17T14:03:16Z kind-teal-badger: changed owner, summary
- 2026-12-17T14:03:16Z kind-teal-badger doing → review
- 2026-12-17T14:08:41Z vivid-navy-marten: ran review with agent_command
- 2026-12-17T14:09:46Z vivid-navy-marten: changed notes; ticked acceptance criteria
- 2026-12-17T14:09:46Z vivid-navy-marten review → done
