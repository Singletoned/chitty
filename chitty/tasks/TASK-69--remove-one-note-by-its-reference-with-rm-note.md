---
title: Remove one note by its reference with `--rm-note`
status: done
labels:
  - epic:TASK-10150
created: 2026-11-01
---

## Description

A broken note is permanent: notes are append-only through the CLI, hand-editing task files is forbidden, and `--set-notes` replaces the whole section. In circuitry `CIRCUIT-67` a review note had backticks inside a double-quoted shell argument; the shell pasted 75 lines of `chitty list` output into it, and the note could not be removed.

Since `TASK-73`, `chitty edit`, `chitty note` and `chitty add` start each note entry with a heading `### <timestamp> <actor>` (the reference, for example `2026-11-01T14:32:05Z peach-fox`). Use that reference to remove one entry.

Add `chitty edit <ID> --rm-note <reference>` (repeatable). An entry is its reference heading line plus every line after it up to the next reference heading (a line `_note_reference` in `src/chitty/model.py` accepts) or the end of Notes. Other headings, such as `### Plan` inside a note, belong to the entry. Replacing a note is `--rm-note <reference> --note <text>` in one call: removal happens before the new note is appended.

- Model: add `Task.without_note(reference)` in `src/chitty/model.py`. It removes every entry with that reference (`--set-notes` text can repeat one); an unknown reference raises `TaskError` naming it. If Notes holds nothing but whitespace afterwards, drop the section.
- Store: add `rm_notes: Sequence[str] = ()` to `Edit` in `src/chitty/store.py`; `Edit.apply` removes before appending. `check_edit` refuses `rm_notes` combined with `--set-notes`, and refuses any `rm_notes` while the task is in `review` (as it already refuses `--set-notes` there; `--note` stays allowed). `_history_action` appends `removed note <reference>` to `actions` (not `changes`) for each.
- Front ends: `--rm-note` (`multiple=True`) on `chitty edit` in `src/chitty/cli.py`; `rm_note: list[str] | None` on the MCP edit tool in `src/chitty/mcp.py`.
- Docs: add `--rm-note` beside `--note` in `docs/plan/task-file.md`.

Out of scope: text before the first reference heading (older notes; use `--set-notes`); numbering notes in `chitty show`; warning about pasted command output (the managed guidance now says to pass backticks through a file option, and a line-count heuristic would misfire on real logs).

## Acceptance Criteria

- [ ] A Hypothesis property test `tests/test_property_sections.py::TestSectionProperty::test_without_note` builds a task from any sequence of `with_stamped_note` writes (varying text, including non-reference headings such as `### Plan`, actor and times), then removes any subset of its references in any order. `note_references()` afterwards is the original list minus the removed ones, in order; every line of each kept entry is unchanged; an unknown reference raises `TaskError` and leaves the task unchanged.
- [ ] A CLI test `tests/test_cli.py::TestEdit::test_edit_rm_note_replaces_one_note` adds two notes with different `CHITTY_ACTOR` values (so their references differ even within one second), then, as a third actor, runs `chitty edit <ID> --rm-note <first reference> --note new`: `chitty show` no longer has the first entry, keeps the second, ends with `new` under that third actor's heading, and History has `removed note <first reference>`. The same `--rm-note` is refused while the task is in `review`.

## Plan

Implement reference-based note removal in the model, validate and record it in store edits, expose it through CLI and MCP, and document it. Add property and CLI coverage plus focused validation tests; run formatting and checks before review.

## Notes

### 2026-12-01T23:15:59Z witty-fawn-jay

The new property and CLI tests fail on the original code: Task.without_note is absent and --rm-note is not recognized.

### 2026-12-01T23:30:26Z jolly-russet-newt

Reviewed: implementation and complete diff reviewed; make check passed (1536 tests).
1: pass - test_without_note passes in make check; applying the test to the merge base and running pytest produced AttributeError: Task has no attribute without_note.
2: pass - test_edit_rm_note_replaces_one_note passes in make check; applying the test to the merge base and running pytest failed with No such option: --rm-note.

## Summary

Implemented repeatable note removal by reference in the model, store, CLI and MCP, with review restrictions and history. Property and CLI tests failed before implementation and pass now; make check passes.

## History

- 2026-11-01 → backlog
- 2026-11-30T20:30:21Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T20:35:46Z sunny-bronze-yellowhammer: changed notes
- 2026-11-30T20:41:02Z sunny-bronze-yellowhammer: changed labels
- 2026-11-30T21:38:17Z sunny-bronze-yellowhammer: replaced notes
- 2026-12-01T16:40:14Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-01T20:06:01Z plan-loop: changed owner
- 2026-12-01T20:06:01Z plan-loop to-plan → planning
- 2026-12-01T20:06:59Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-01T20:06:59Z plan-loop planning → cold-read
- 2026-12-01T20:07:55Z plan-loop: changed description, acceptance criteria
- 2026-12-01T20:07:55Z plan-loop cold-read → planning
- 2026-12-01T20:08:13Z plan-loop planning → cold-read
- 2026-12-01T20:09:17Z plan-loop: changed description
- 2026-12-01T20:09:17Z plan-loop cold-read → planning
- 2026-12-01T20:09:19Z plan-loop planning → to-approve
- 2026-12-01T21:52:40Z human: changed owner
- 2026-12-01T21:52:40Z human to-approve → todo
- 2026-12-01T23:13:03Z witty-fawn-jay todo → doing
- 2026-12-01T23:15:21Z witty-fawn-jay: wrote the plan
- 2026-12-01T23:15:59Z witty-fawn-jay: changed notes
- 2026-12-01T23:20:54Z witty-fawn-jay: changed summary
- 2026-12-01T23:23:38Z witty-fawn-jay doing → review
- 2026-12-01T23:30:26Z jolly-russet-newt: changed notes
- 2026-12-01T23:30:26Z jolly-russet-newt review → done
