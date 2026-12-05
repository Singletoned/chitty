---
title: '`--sections-file` on `add` and `edit`'
status: done
depends_on:
  - TASK-10363
created: 2026-12-05
moved_from: TASK-W2EGKX
---

## Description

Add `--sections-file FILE` (`-` for stdin) to `chitty add` and `chitty edit` in `src/chitty/cli.py`, using `parse_sections_file` from `TASK-10363`, so one heredoc can carry a description, criteria and other text at once.

Each section does what its own option does, with the parsed strings fed into the values the command already builds:

- Description: as `--description-file`. Notes: as one `--note-file`.
- Acceptance Criteria: each item as one `--ac-file`. On `edit` it may be combined with `--set-ac`, `--rm-ac`, `--check` and `--uncheck`, whose numbers refer to the criteria before the command; the file's items are appended last. Combined with `--ac` or `--ac-file`, refuse.
- Questions, Plan, Summary: `edit` only, as `--question-file`, `--plan-file`, `--summary-file`. In `add`, refuse them.

Refuse a section that is also given through its own option (for example `## Description` with `-d`), naming both. Every refusal happens before anything is written.

Pass `--sections-file` to `_check_stdin_files` as a named file like the others. Append to that error's existing text (`only one file option can read stdin: ...`): "; put the other texts in files, or use `--sections-file -`".

Out of scope: the guide wording (next ticket); `chitty suggest`, `chitty note` and MCP.

## Acceptance Criteria

- [x] New test `tests/test_sections_file.py::test_sections_file_matches_separate_options`, through the `cli` fixture, property test with Hypothesis (few examples): for generated description, criteria and note texts, the ticket file written by `chitty add T --sections-file -` has the same Description, Acceptance Criteria and Notes as one written by `chitty add T` with `--description-file`, one `--ac-file` per criterion and `--note-file`. Likewise for `chitty edit` with `## Plan` and `## Summary`.
- [x] New test `tests/test_sections_file.py::test_sections_file_option_refusals`, through the `cli` fixture: `add` with `## Plan`, `## Summary` or `## Questions`; `## Description` with `-d`; `## Acceptance Criteria` with `--ac`; and `--sections-file -` with `--note-file -` each fail naming the problem, with no ticket file created (`add`) or the ticket file unchanged (`edit`); the stdin error names `--sections-file` and ends with the new advice.

## Plan

Parse sections before mutations, validate conflicts and add-only restrictions, then feed parsed values into the existing add and edit paths. Add CLI property and refusal tests, run formatting and checks, and commit.

## Notes

### 2026-12-05T12:24:02Z witty-violet-kestrel

The new acceptance tests failed against the original CLI (six failures); the full suite initially exposed timestamp-sensitive test comparisons and the example-count convention, both corrected. make check and make test now pass.

### 2026-12-05T12:31:37Z tidy-hazel-stoat

Reviewed: Implementation and complete diff reviewed; make check and make test pass (1675 tests).
1: pass - test_sections_file_matches_separate_options passes; applying tests to the merge base with PYTHONPATH set to its src fails with No such option --sections-file.
2: pass - test_sections_file_option_refusals passes; on the merge base it fails for the missing option and missing stdin advice (6 failed, 1 passed across both acceptance tests).

## Summary

Added sections-file support to add and edit, with conflict and stdin validation and CLI property/refusal coverage. Verified make check and make test.

## History

- 2026-12-05T09:27:09Z witty-silver-jay → planning
- 2026-12-05T09:27:28Z witty-silver-jay planning → cold-read
- 2026-12-05T09:28:29Z witty-silver-jay: changed description, acceptance criteria
- 2026-12-05T09:28:29Z witty-silver-jay cold-read → planning
- 2026-12-05T09:28:35Z witty-silver-jay planning → todo
- 2026-12-05T09:28:39Z witty-silver-jay: renumbered from TASK-W2EGKX
- 2026-12-05T12:16:26Z witty-violet-kestrel todo → doing
- 2026-12-05T12:18:39Z witty-violet-kestrel: wrote the plan
- 2026-12-05T12:24:02Z witty-violet-kestrel: changed notes, summary
- 2026-12-05T12:25:50Z witty-violet-kestrel: changed owner
- 2026-12-05T12:25:50Z witty-violet-kestrel doing → review
- 2026-12-05T12:31:37Z tidy-hazel-stoat: changed notes; ticked acceptance criteria
- 2026-12-05T12:31:37Z tidy-hazel-stoat review → done
