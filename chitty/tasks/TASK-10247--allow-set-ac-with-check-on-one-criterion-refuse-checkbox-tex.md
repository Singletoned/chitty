---
title: Allow `--set-ac` with `--check` on one criterion; refuse checkbox text
status: to-approve
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

Rewording a criterion and ticking it in one edit is a normal step, for example when closing a human ticket. Today `chitty edit HUMAN-6 --set-ac 1 "..." --check 1` fails with "criterion 1 is given to both --set-ac and --check". An agent in another project worked round it with `--set-ac 1 "[x] text"`. Chitty stored `- [ ] [x] text`, a literal checkbox inside the text, and a third edit was needed to fix it.

Change `Task.with_criteria` in `src/chitty/model.py` (the CLI `edit`/`add` and the MCP tools all reach it, so `cli.py` and `mcp.py` need no change):

- Let `--set-ac N` combine with `--check N` or `--uncheck N`. The loop already applies the replacement before the tick, so only the conflict check needs to change. `--set-ac N` with `--rm-ac N`, and `--check N` with `--uncheck N`, stay refused.
- Refuse criterion text from `--set-ac` or `--ac` that, after trimming, starts with `[ ]`, `[x]` or `[X]` (a plain prefix check, so `[x]text` is refused too; it is never meant). Check it in `with_criteria` on the `add` and `set_criteria` paths, not in `_criterion_text`. Raise `TaskError` before anything is written, with a message saying to leave the box out and tick the criterion with `--check`.
- Update the `with_criteria` docstring: say `--set-ac` may combine with `--check` or `--uncheck` (the tick is applied after the replacement) and that box-prefixed text is refused.

Out of scope: `Task.with_criterion_text`, used by `renumbering.py` to rewrite IDs in existing criteria; existing tickets whose stored text already starts with a box must still renumber. Ordering of `--ac` options (TASK-10222).

The property test `tests/test_criteria_line_breaks.py::TestCriteriaLineBreaks::test_replacement_round_trip` draws random replacement text, which could start with a box; add a filter on `value.strip()` to its `criterion_cases` strategy.

## Acceptance Criteria

- [ ] Property test (Hypothesis) `tests/test_model.py::TestCriteriaEdits::test_set_and_tick_same_criterion`: for any parsed ticket with criteria (reuse `criterion_cases`' approach from `tests/test_criteria_line_breaks.py`, built on `tests.ticket_strategies.ticket_texts`), any index N and any single-line text that is nonempty and box-free after trimming, `with_criteria(set_criteria=[(N, text)], check=[N])` gives criterion N the trimmed text, checked; with `uncheck=[N]` it is unchecked; every other criterion keeps its text and checked state. Fails today with `TaskError`.
- [ ] Property test (Hypothesis) `tests/test_model.py::TestCriteriaEdits::test_rejects_text_starting_with_checkbox`: for any text that, after trimming, starts with `[ ]`, `[x]` or `[X]` (vary the box, surrounding whitespace and the rest of the text), both `with_criteria(add=[text], ...)` and `with_criteria(set_criteria=[(1, text)], ...)` raise `TaskError` whose message mentions `--check`.
- [ ] `tests/test_cli.py::TestEdit::test_edit_set_criterion_and_check_together`: `chitty edit 1 --set-ac 2 Reworded --check 2` exits 0 and in `show 1 --json` criterion 2 has `checked` true and `text` `"Reworded"`; `chitty edit 1 --set-ac 2 "[x] Reworded"` exits 1 with the `--check` hint and leaves the file unchanged. Regression tests: `tests/test_cli.py::TestEdit::test_edit_set_criterion_rejects_invalid_and_conflicting_numbers`, `tests/test_criteria_line_breaks.py::TestCriteriaLineBreaks::test_replacement_round_trip`.

## Notes

### 2026-12-02T15:48:33Z kind-ebony-gannet

Suggestion origin: circuitry

## History

- 2026-12-02T15:48:33Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:33Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:55Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:47Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T20:15:32Z plan-loop: changed owner
- 2026-12-02T20:15:32Z plan-loop to-plan → planning
- 2026-12-02T20:16:34Z plan-loop: changed title, description, acceptance criteria
- 2026-12-02T20:16:34Z plan-loop planning → cold-read
- 2026-12-02T20:17:37Z plan-loop: changed description, acceptance criteria
- 2026-12-02T20:17:37Z plan-loop cold-read → planning
- 2026-12-02T20:17:39Z plan-loop planning → to-approve
