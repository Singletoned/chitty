---
title: '`--sections-file` criteria replace the list on `edit`'
status: done
labels:
  - needs-minor
created: 2026-12-07
moved_from: TASK-Y7ZVN2
---

## Description

`chitty edit <ID> --sections-file FILE` with an `## Acceptance Criteria` section appends the file's items to the existing criteria. `## Description` and `## Plan` replace their section, so people expect the criteria to be replaced too. Six reports in two days (2026-12-06 and 2026-12-07) doubled a ticket's criteria and needed `--rm-ac` repairs. Appending was chosen in `TASK-10362`; this ticket changes that decision.

New behaviour, `edit` only (`add` has no criteria to replace):

- An `## Acceptance Criteria` section replaces the whole list with the file's items, all unticked, in file order. The parser already refuses an empty section, so a file cannot clear the list.
- Add `replace_criteria: Sequence[str] | None = None` to `Edit` in `src/chitty/store.py`; `edit` in `src/chitty/cli.py` passes the section's items there instead of into `add_criteria`. In `Edit.apply`, make one `Task.with_criteria` call with `remove` set to every existing index and `add` set to the new texts (through `escape_literal_asterisks`, as `add_criteria` is). Include the texts in the checkbox warnings in `_edit_stored`, and count them as an `acceptance criteria` change where `add_criteria` is.
- In `check_edit`, refuse `replace_criteria` combined with `rm_criteria`, `set_criteria`, `check` or `uncheck` with `## Acceptance Criteria in --sections-file cannot be combined with <option>` (`--rm-ac`, `--set-ac`, `--check`, `--uncheck`; `--set-ac-file` arrives as `set_criteria`, so it is named `--set-ac`). In `review`, refuse it with `## Acceptance Criteria in --sections-file is not allowed while a task is in review`, beside the `--ac` refusal. The existing refusal with `--ac`/`--ac-file` in `cli.py` stays.
- The `--sections-file` help on `edit` says Acceptance Criteria replaces the list, and Notes and Questions append.

Out of scope: a leading `[ ]` on a criterion line (`TASK-10439`); MCP, which has no sections file.

## Acceptance Criteria

- [ ] Replace `tests/test_sections_file.py::test_sections_criteria_append_after_existing_edits` with a Hypothesis property test `test_sections_criteria_replace_list`: for a generated existing list of criteria, some ticked, and a generated non-empty new list, `chitty edit 1 --sections-file -` with that `## Acceptance Criteria` leaves exactly the new list, all unticked, and the description unchanged. Fails today because the old items stay.
- [ ] New parametrized test `tests/test_sections_file.py::test_sections_criteria_refusals`: on `edit`, `## Acceptance Criteria` with each of `--rm-ac 1`, `--set-ac 1 x`, `--set-ac-file 1 <file>`, `--check 1` and `--uncheck 1` fails with `cannot be combined with` and the option's name (`--set-ac` for the file form); with the ticket in `review`, `## Acceptance Criteria` alone fails with `not allowed while a task is in review`. The ticket file is unchanged each time.

## Plan

Replace section-file criteria through a dedicated Edit field, validate incompatible edits and review status, and cover replacement and refusals with CLI tests.

## Notes

### 2026-12-08T03:09:38Z open-teal-urchin

Before the fix, the replacement property failed because old criteria remained, and all five incompatible-option cases succeeded instead of refusing.

### 2026-12-08T03:23:47Z eager-quartz-dormouse

Reviewed: replacement and refusal behaviour verified; make check and make test pass (1811 tests).
1: pass - property passes on branch; on merge base it fails with duplicate old criterion remaining.
2: pass - all six parametrized cases pass on branch; on merge base the five incompatible edits succeed and the review error names --ac instead.
Base verification: applied the test diff in a detached merge-base worktree and ran pytest tests/test_sections_file.py -k 'test_sections_criteria_replace_list or test_sections_criteria_refusals' -q; all seven cases failed as expected.

## Summary

Section-file criteria now replace the existing list; incompatible options and edits during review are refused. Added property and refusal tests. make check and make test pass.

## History

- 2026-12-07T21:40:27Z kind-ochre-toad → backlog
- 2026-12-07T21:40:27Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-Y7ZVN2
- 2026-12-07T22:20:22Z kind-ochre-toad: changed notes
- 2026-12-07T22:22:35Z kind-ochre-toad backlog → planning
- 2026-12-07T22:23:32Z kind-ochre-toad: replaced notes; changed title, description, acceptance criteria
- 2026-12-07T22:23:46Z kind-ochre-toad: changed description
- 2026-12-07T22:24:02Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:25:25Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:25:29Z kind-ochre-toad: changed description
- 2026-12-07T22:25:32Z kind-ochre-toad: changed acceptance criteria
- 2026-12-07T22:25:36Z kind-ochre-toad planning → cold-read
- 2026-12-07T22:26:30Z kind-ochre-toad cold-read → planning
- 2026-12-07T22:26:32Z kind-ochre-toad: changed acceptance criteria
- 2026-12-07T22:26:35Z kind-ochre-toad planning → todo
- 2026-12-08T02:46:41Z open-teal-urchin todo → doing
- 2026-12-08T03:04:25Z open-teal-urchin: wrote the plan
- 2026-12-08T03:09:38Z open-teal-urchin: changed labels, notes, summary
- 2026-12-08T03:12:54Z open-teal-urchin: changed owner
- 2026-12-08T03:12:54Z open-teal-urchin doing → review
- 2026-12-08T03:23:47Z eager-quartz-dormouse: changed notes
- 2026-12-08T03:23:47Z eager-quartz-dormouse review → done
