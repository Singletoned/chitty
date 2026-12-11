---
title: 'Bulk `chitty edit`: several IDs'
status: done
priority: high
difficulty: low
created: 2026-12-11
moved_from: TASK-P2C96A
---

## Description

Triaging a 24-item inbox on 2026-12-09 took 18 `chitty edit <ID> -s dropped --summary ...` calls and 5 `-s to-plan` calls, 12 of them with the same summary, one tool call each. Triage and backlog clean-ups often repeat one change across many tickets; one command should do it.

Change: `chitty edit` takes one or more IDs. With several, it behaves like running the single-ID command for each ID in order (same output, warnings and commits, as configured), stopping at the first error: earlier edits stay, later tickets are untouched, and the exit code is non-zero. One ID keeps today's code path unchanged. Command-level warnings (such as the setup-version warning from `_repo()`) print once per command. In `edit` in `src/chitty/cli.py`, prepare the `Edit` once (reading stdin and files once), then apply it per ID with a helper holding the per-ID part; no new store code.

With several IDs only these options are allowed: `-s`/`--status`, `-p`/`--priority`, `--add-label`, `--rm-label`, `--owner`, `--due`, `--difficulty`, `--summary`, `--summary-file`, `--note`, `--note-file`. Any other option is refused before any edit, naming it. Stdin and file input (`--note -`, `--note-file`, `--summary-file`) is read once and used for every ticket.

Out of scope: a single combined commit; rollback; the MCP `edit` tool; selecting tickets by filter. Speed is `TASK-10463`.

## Acceptance Criteria

- [x] New Hypothesis property test `tests/test_cli.py::test_edit_several_ids_matches_single_edits`: for generated tickets, ID orders (repeats allowed) and allowed edits (including `--note -`, `--note-file -` and `--summary-file -` on stdin, given fresh to each single-ID run), with autocommit on, and for sequences that succeed and sequences where a ticket after at least one success and before the last refuses the edit: `chitty edit <IDs> <options>` gives the same ticket files (apart from timestamps), commit count, exit status, and per-ticket stdout and stderr lines as running `chitty edit <ID> <options>` for each ID in turn, stopping at the first failure.
- [x] New parametrized test `tests/test_cli.py::test_edit_several_ids_refuses_options`: every declared `chitty edit` option outside the allowed list (taken from the command's own parameters, so a new option is covered; `--help` excepted) is refused with two IDs, naming the option, and neither ticket changes.

## Plan

Validate multi-ID options before reading input, build one Edit, then apply it sequentially with per-ticket reporting. Add generated equivalence and option-refusal tests, document and run checks.

## Notes

### 2026-12-11T11:19:51Z friendly-indigo-marten

Both new acceptance tests failed against the original CLI: the property found unchanged files, and the option test reported an unexpected extra argument instead of naming the option. Both pass with the implementation. Fixed-time test runs avoid note grouping differences at second boundaries.

### 2026-12-11T11:28:27Z brisk-yellow-zander

Reviewed: Bulk edits and their complete diff meet the criteria; `make check` passed and `make test` passed (1924 tests).
1: pass - `pytest tests/test_cli.py::test_edit_several_ids_matches_single_edits -q` passed; applying the test diff to merge base `14899b8aecfdf15f8061fa5cbd62ddec9e99fef1` and running it with `PYTHONPATH="$PWD/src:$PWD"` failed on the ticket-file comparison.
2: pass - `pytest tests/test_cli.py::test_edit_several_ids_refuses_options -q` passed; the same test on the merge base failed for all 26 options, reporting `Got unexpected extra argument (2)` rather than naming each option.

## Summary

Bulk edits apply allowed options sequentially with one input read and stop on the first error. Verified make check, make test (1924 passed), and the focused acceptance tests; both acceptance tests were also run against the original CLI and failed as expected.

## History

- 2026-12-11T09:39:31Z youthful-russet-wren → backlog
- 2026-12-11T09:39:31Z youthful-russet-wren: changed notes
- 2026-12-11T09:40:10Z youthful-russet-wren: changed priority
- 2026-12-11T09:40:14Z youthful-russet-wren: changed priority
- 2026-12-11T09:49:36Z youthful-russet-wren: renumbered from TASK-P2C96A
- 2026-12-11T10:00:15Z youthful-russet-wren: changed priority
- 2026-12-11T10:00:19Z youthful-russet-wren: changed priority
- 2026-12-11T10:03:18Z youthful-russet-wren: replaced notes; changed title, priority, difficulty, description, acceptance criteria
- 2026-12-11T10:03:18Z youthful-russet-wren backlog → planning
- 2026-12-11T10:03:21Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:04:02Z youthful-russet-wren: cold read
- 2026-12-11T10:04:04Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:04:23Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T10:04:26Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:05:01Z youthful-russet-wren: cold read
- 2026-12-11T10:05:04Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:05:17Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T10:05:20Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:05:49Z youthful-russet-wren: cold read
- 2026-12-11T10:05:52Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:06:08Z youthful-russet-wren: changed title, description, acceptance criteria
- 2026-12-11T10:06:10Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:06:31Z youthful-russet-wren: cold read
- 2026-12-11T10:06:34Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:06:49Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T10:06:52Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:07:27Z youthful-russet-wren: cold read
- 2026-12-11T10:07:30Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:07:41Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T10:07:44Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:08:41Z youthful-russet-wren: cold read
- 2026-12-11T10:08:43Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:08:53Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T10:08:55Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T10:08:59Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:09:38Z youthful-russet-wren: cold read
- 2026-12-11T10:09:41Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:09:49Z youthful-russet-wren: changed description
- 2026-12-11T10:09:53Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T10:09:56Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:10:29Z youthful-russet-wren: cold read
- 2026-12-11T10:10:32Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:10:49Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T10:10:52Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:11:24Z youthful-russet-wren: cold read
- 2026-12-11T10:11:27Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:11:41Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T10:11:44Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:12:20Z youthful-russet-wren: cold read
- 2026-12-11T10:12:22Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:12:33Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T10:12:36Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T10:12:38Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:13:17Z youthful-russet-wren: cold read
- 2026-12-11T10:13:20Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:13:39Z youthful-russet-wren: changed title, difficulty, description, acceptance criteria
- 2026-12-11T10:13:43Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:14:21Z youthful-russet-wren: cold read
- 2026-12-11T10:14:24Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:14:37Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T10:14:39Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:15:02Z youthful-russet-wren: cold read
- 2026-12-11T10:15:05Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:15:15Z youthful-russet-wren: changed description
- 2026-12-11T10:15:18Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T10:15:22Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:15:59Z youthful-russet-wren: cold read
- 2026-12-11T10:16:02Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:16:11Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T10:16:14Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:16:40Z youthful-russet-wren: cold read
- 2026-12-11T10:16:42Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:16:53Z youthful-russet-wren: changed description
- 2026-12-11T10:17:34Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T10:18:06Z youthful-russet-wren planning → todo
- 2026-12-11T11:05:59Z friendly-indigo-marten todo → doing
- 2026-12-11T11:08:07Z friendly-indigo-marten: ran work with agent_command
- 2026-12-11T11:08:32Z friendly-indigo-marten: wrote the plan
- 2026-12-11T11:19:51Z friendly-indigo-marten: changed notes, summary; ticked acceptance criteria
- 2026-12-11T11:21:58Z friendly-indigo-marten: changed owner
- 2026-12-11T11:21:58Z friendly-indigo-marten doing → review
- 2026-12-11T11:25:05Z brisk-yellow-zander: ran review with agent_command
- 2026-12-11T11:28:27Z brisk-yellow-zander: changed notes
- 2026-12-11T11:28:27Z brisk-yellow-zander review → done
