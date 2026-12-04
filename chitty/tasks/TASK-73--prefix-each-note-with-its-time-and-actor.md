---
title: Prefix each note with its time and actor
status: done
labels:
  - epic:TASK-10150
priority: next
depends_on:
  - TASK-55
created: 2026-11-01
---

## Description

Notes have no date or author, so readers cannot order them or cite one. Chitty should stamp each note itself.

Each `chitty edit`, `chitty note` or `chitty add` call that adds notes (CLI, MCP, runner and inbox all reach `Edit.apply` or `Store.create` in `src/chitty/store.py`) appends one entry to `## Notes`: a line `### <timestamp> <actor>`, a blank line, then the call's notes in order, separated by blank lines. The heading text is the note's reference, for example `2026-11-01T14:32:05Z peach-fox` (UTC to the second, as `Task.with_history` formats it).

Use one time and actor per call: `_edit_stored` computes `when` and the actor before `edit.apply`, passes both to it, and reuses that `when` for the History entry (today `now` is set after `apply`). `Store.create` reuses the time it gives `with_history`.

A note heading is a line `HEADING_RE` (`src/chitty/model.py`) matches as level 3 (0–3 leading spaces) whose text is `<timestamp> <actor>`, the actor being the non-empty rest of the line. One function decides this for both uses below.

Add in `src/chitty/model.py` `Task.note_references()` (heading texts in Notes, in file order) and `Task.with_stamped_note(texts, when, actor)`, with these rules:

- A reference equal to the last reference joins that entry, with no new heading.
- A reference equal to an earlier one is refused with an error naming it.
- Note text containing a note-heading line is refused.

Keep `Task.with_note` unchanged for `src/chitty/import_backlog.py`. Out of scope: imported notes, `--set-notes` (written verbatim), existing notes, and reporting merge duplicates (`TASK-10164`). Update the `--note` line in `docs/plan/task-file.md` and tests asserting exact Notes text, such as `tests/test_cli.py` `test_edit_appends_repeated_notes_in_order` and `tests/test_model.py` `test_append_note`.

## Acceptance Criteria

- [x] A Hypothesis property test in `tests/test_property_sections.py` calls `Task.with_stamped_note` directly over any sequence of writes (varying note text, notes per write, actor, and non-decreasing times including repeats within a second). Each outcome matches the rule: refused if the text has a note-heading line or the reference equals an earlier reference that is not the last; joined if it equals the last; otherwise a new heading. A refusal leaves the task unchanged. Afterwards the task parses back, `note_references()` has no duplicates and is in write order, and each accepted text appears under the heading for its reference.
- [x] A CLI test in `tests/test_cli.py` shows `chitty edit <ID> --note a --note b` writes one `### <timestamp> <actor>` heading followed by `a` and `b`, with the same timestamp and actor as that edit's History line, and that `--set-notes` text is written without a heading.
- [x] A test in `tests/test_model.py` shows note text containing a line `### 2026-11-01T14:32:05Z fake`, or the same line indented by three spaces, is refused with an error and the task is unchanged.

## Plan

Expand the stamped-note property generators to cover varied valid text, actors and embedded references; make stdin/file equivalence independent of timestamps, then format and run checks.

## Notes

### 2026-12-01T14:51:50Z witty-teal-newt

Baseline verification: the new property and model tests fail against the original model because stamped notes do not exist; the CLI test fails because notes have no heading. Decided: rapid test reviews separated by another actor in the same second use a different reviewer, because reusing the earlier reference must be refused.

Review failed (tests): The property test samples only two valid note texts and two actors, rather than exercising arbitrary varying note text and actors as criterion 1 requires. Expand the generators to cover varied valid text and embedded heading lines, while respecting the task's existing section-text constraints. Also fix the demonstrated check failure: `make check` failed in `TestTextFiles.test_arbitrary_stdin_matches_file_twin` because two equivalent `--note` calls crossed a second boundary and their stamped timestamps differed (`14:57:44Z` versus `14:57:45Z`); compare the note bodies or control time.
1: fail - `test_stamped_writes` restricts text to `alpha`, `beta` and two fixed headings, and actors to `alice` and `bob`, so it does not cover the requested varying text and actors. The targeted test passes on this branch; in a temporary merge-base worktree it fails with `AttributeError: Task has no attribute with_stamped_note`.
2: pass - `tests/test_cli.py::TestEdit::test_edit_appends_repeated_notes_in_order` passes and checks the shared History reference and verbatim replacement; on the merge base it fails because the first paragraph is not a heading.
3: pass - `tests/test_model.py::TestSectionEdits::test_stamped_note_rejects_reference_headings` passes for both indentations and checks immutability; on the merge base both cases fail with `AttributeError: Task has no attribute with_stamped_note`.

Check failed before this session: check exited with status 2; output in `.chitty/check.log`

### 2026-12-01T15:07:15Z tidy-violet-otter

Expanded generated note bodies, actors and embedded headings; stdin/file comparison now ignores the generated timestamp. The initial expanded generator exposed invalid setext headings, so it excludes those section-boundary violations.

Reviewed: `make check` passed (1489 tests); the earlier property coverage and timestamp-flakiness findings are resolved.
1: pass - `test_stamped_writes` exercises varied texts, actors and repeated seconds; in a temporary merge-base worktree it fails with `AttributeError: Task has no attribute with_stamped_note`.
2: pass - `test_edit_appends_repeated_notes_in_order` checks the shared History reference and verbatim replacement; on the merge base it fails because `First.` is not a heading.
3: pass - `test_stamped_note_rejects_reference_headings` checks both indentations and immutability; on the merge base both subtests fail with `AttributeError: Task has no attribute with_stamped_note`.

## Summary

Stamped appended notes with a shared UTC timestamp and actor, rejecting embedded references and non-adjacent duplicates. Expanded property coverage and made stdin/file equivalence independent of timestamps. make check passes.

## History

- 2026-11-01 → backlog
- 2026-11-30T20:30:19Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:41:03Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T21:38:31Z sunny-bronze-yellowhammer: changed priority
- 2026-12-01T14:20:04Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T14:28:46Z plan-loop: changed owner
- 2026-12-01T14:28:46Z plan-loop to-plan → planning
- 2026-12-01T14:30:09Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-01T14:30:09Z plan-loop planning → cold-read
- 2026-12-01T14:30:33Z plan-loop: changed description
- 2026-12-01T14:31:41Z plan-loop: changed description, acceptance criteria
- 2026-12-01T14:31:46Z plan-loop: changed acceptance criteria
- 2026-12-01T14:31:53Z plan-loop: changed acceptance criteria
- 2026-12-01T14:31:59Z plan-loop cold-read → planning
- 2026-12-01T14:32:02Z plan-loop planning → cold-read
- 2026-12-01T14:33:05Z plan-loop: changed description, acceptance criteria
- 2026-12-01T14:33:05Z plan-loop cold-read → planning
- 2026-12-01T14:33:08Z plan-loop planning → to-approve
- 2026-12-01T14:33:18Z plan-loop: changed description
- 2026-12-01T14:33:18Z plan-loop to-approve → planning
- 2026-12-01T14:33:19Z plan-loop planning → to-approve
- 2026-12-01T14:43:09Z human: changed owner
- 2026-12-01T14:43:09Z human to-approve → todo
- 2026-12-01T14:43:15Z witty-teal-newt todo → doing
- 2026-12-01T14:45:30Z witty-teal-newt: wrote the plan
- 2026-12-01T14:51:50Z witty-teal-newt: changed notes
- 2026-12-01T14:51:56Z witty-teal-newt: changed summary
- 2026-12-01T14:53:54Z witty-teal-newt doing → review
- 2026-12-01T14:59:31Z brisk-ginger-gannet: changed acceptance criteria, notes
- 2026-12-01T14:59:31Z brisk-ginger-gannet review → doing
- 2026-12-01T15:04:01Z tidy-violet-otter: changed notes
- 2026-12-01T15:04:17Z tidy-violet-otter: wrote the plan
- 2026-12-01T15:07:15Z tidy-violet-otter: changed notes, summary
- 2026-12-01T15:09:17Z tidy-violet-otter doing → review
- 2026-12-01T15:14:56Z jolly-lilac-yellowhammer: changed notes; ticked acceptance criteria
- 2026-12-01T15:14:56Z jolly-lilac-yellowhammer review → done
