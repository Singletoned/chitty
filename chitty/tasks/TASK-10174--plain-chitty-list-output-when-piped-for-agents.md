---
title: Plain `chitty list` output when piped, for agents
status: done
labels:
  - cli
  - epic:TASK-10150
  - needs-minor
priority: medium
created: 2026-11-13
moved_from: TASK-Y9C6E6
---

## Description

`chitty list` prints a table built for a person at a terminal: status emoji with five-letter codes, priority and marker glyphs, padding to align columns, and titles cut with `…` to fit `list_width` (default 100 columns). Agents read it through a pipe on almost every step. Emoji and padding waste tokens, and a cut title sends the agent to `chitty show`.

When stdout is not a terminal, print a plain format written for an LLM reader. Keep the decorated table when stdout is a terminal; `--json` is unchanged. Not a flag, which every agent must remember, nor session variables, which make test output depend on who runs the tests. Use the plain format when `_terminal_columns()` in `src/chitty/cli.py` returns `None`; it already makes this check.

Plain format:

    ## todo (2)
    TASK-359 Resolve ticket-file conflicts mechanically | priority: high | labels: bug
    TASK-603 Show other branches' changes to a ticket | waits on TASK-3 | labels: epic:TASK-376
    ## review (1)
    TASK-12 Add the thing

- One `## <status> (<count>)` heading per status that has tickets, in the existing order; full status names (`to-plan`, not `plan`).
- One line per ticket: ID, a space, the full title (never cut), then only the fields that are set, each after ` | `: `priority: <name>`, the marker in words, `labels: <a>, <b>` (sorted).
- Every marker is the text `list_marker` in `src/chitty/store.py` returns after its glyph (for example `waits on TASK-3`, `running`, `human`), or `blocking` for the bare blocker glyph.
- Fields are not escaped: a title containing ` | ` is printed as it is. The reader is an LLM, and `--json` is the format for parsing.
- No emoji and no padding. Ticket order, filters and the stderr lines (`no tasks:`, `suggestions waiting:`, `warning:`) stay as they are.

Put the formatting in a pure function in `src/chitty/cli.py`, for example `plain_list(tickets, markers)` returning the text.

Existing decorated-table tests run through `CliRunner`, which is not a terminal (about 45 `list` calls in `tests/test_cli.py`, `tests/test_list_blockers.py` and `tests/test_statuses_planning.py`). Make those tests run as a terminal by patching `chitty.cli._terminal_columns`, as `tests/test_list_terminal_width.py` does, rather than rewriting their expected output. Patching `sys.stdout.isatty` does not work: `CliRunner` replaces `sys.stdout` during `invoke`.

Update the `chitty list` entry in `docs/plan/cli.md` and the `list_width` comment in `docs/plan/config.md`.

Out of scope: `chitty show` (TASK-10176) and `chitty inbox`.

## Acceptance Criteria

- [x] Property test `tests/test_list_plain.py::TestPlainList::test_plain_list_keeps_every_ticket_and_field` (Hypothesis): for generated tickets (statuses, priorities set or unset, labels, titles of any length including non-ASCII and ` | `), piped `chitty list --all` lists every ID once, in the same order as `chitty list --all --json`, under its status heading, on a line starting `<ID> <full title>`; the rest of each line holds its priority and every label, and the headings and the rest of each line contain no glyph from `STATUS_GLYPHS`, `RepoConfig.priority_glyphs` or `src/chitty/selection.py`.
- [x] `tests/test_list_plain.py::TestPlainList::test_plain_list_shows_markers_as_words`: piped `chitty list` prints `waits on TASK-1` on a ticket that depends on unfinished, unowned TASK-1, and `blocking` on TASK-1.
- [x] Regression tests: the decorated-table tests in `tests/test_cli.py`, `tests/test_list_blockers.py` and `tests/test_statuses_planning.py` pass, with their expected output unchanged, when `chitty.cli._terminal_columns` is patched to report a terminal.

## Plan

Select plain output when stdout is not a terminal, using a pure formatter and preserving warning behavior; retain terminal and JSON output. Add property and marker coverage, run existing decorated tests under a terminal patch, update the design notes, and verify the full suite.

## Notes

### 2026-12-01T22:22:32Z witty-fawn-dormouse

Before the fix, both plain-list tests failed against decorated output; the generated done and dropped fixtures needed direct status setup because the CLI restricts creating those statuses. The full suite also identified two additional decorated-output assumptions, now updated.

### 2026-12-01T22:30:41Z mellow-khaki-jay

Reviewed: Plain piped lists, terminal output and documentation meet the ticket.
1: pass - make check passes; applying tests/test_list_plain.py to the merge base and running PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_list_plain.py fails on decorated output (TASK-1 glyph row instead of full plain prefix).
2: pass - make check passes; the same merge-base run fails because the blocker and dependent use glyphs rather than words.
3: pass - make check passes all decorated-table regression tests with terminal columns patched; expected output is unchanged.

## Summary

Piped lists now group full titles and plain fields by status; terminal and JSON formats remain unchanged. Added property and marker coverage, updated existing terminal and subprocess tests, and updated the CLI and config design notes. make check passed (1527 tests).

## History

- 2026-11-13T19:52:04Z zesty-umber-puffin → backlog
- 2026-11-24T22:40:09Z zesty-coral-newt: changed notes
- 2026-11-30T20:30:26Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:40:58Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T22:11:26Z sunny-bronze-yellowhammer: changed title
- 2026-11-30T22:11:28Z sunny-bronze-yellowhammer: changed description
- 2026-12-01T16:40:06Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T16:42:46Z sunny-bronze-yellowhammer: renumbered from TASK-Y9C6E6
- 2026-12-01T16:53:05Z plan-loop: changed owner
- 2026-12-01T16:53:05Z plan-loop to-plan → planning
- 2026-12-01T18:21:42Z plan-loop: replaced notes; changed title, labels, description, acceptance criteria
- 2026-12-01T18:21:49Z plan-loop planning → cold-read
- 2026-12-01T18:23:03Z plan-loop: changed description, acceptance criteria
- 2026-12-01T18:23:13Z plan-loop cold-read → to-approve
- 2026-12-01T18:23:21Z plan-loop: changed description
- 2026-12-01T18:23:31Z plan-loop: changed description
- 2026-12-01T20:02:54Z human: changed owner
- 2026-12-01T20:02:54Z human to-approve → todo
- 2026-12-01T22:13:27Z witty-fawn-dormouse todo → doing
- 2026-12-01T22:15:55Z witty-fawn-dormouse: wrote the plan
- 2026-12-01T22:22:32Z witty-fawn-dormouse: changed notes, summary
- 2026-12-01T22:24:41Z witty-fawn-dormouse doing → review
- 2026-12-01T22:30:41Z mellow-khaki-jay: changed notes; ticked acceptance criteria
- 2026-12-01T22:30:41Z mellow-khaki-jay review → done
