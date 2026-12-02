---
title: Allow `--set-ac` with `--check` on one criterion; warn on checkbox text
status: to-approve
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

Rewording a criterion and ticking it in one edit is a normal step, for example when closing a human ticket. Today `chitty edit HUMAN-6 --set-ac 1 "..." --check 1` fails with "criterion 1 is given to both --set-ac and --check". An agent in another project worked round it with `--set-ac 1 "[x] text"`. Chitty stored `- [ ] [x] text`, a literal checkbox inside the text, silently, and a third edit was needed to fix it.

Changes:

- In `Task.with_criteria` (`src/chitty/model.py`), let `--set-ac N` combine with `--check N` or `--uncheck N`. The loop already applies the replacement before the tick, so only the pairwise conflict check changes. `--set-ac N` with `--rm-ac N`, and `--check N` with `--uncheck N`, stay refused. Update the docstring to match.
- Warn, but still store the text, when criterion text from `--ac` or `--set-ac` starts, after trimming, with `[ ]`, `[x]` or `[X]` (a plain prefix check). The text is easy to fix with another `--set-ac`, so this is a warning, not a refusal. Add a pure function `criterion_checkbox_warnings(texts: Sequence[str]) -> list[str]` in `model.py`: one warning per such text, starting `warning: ` and saying the box is kept as text and to tick a criterion with `--check`.
- In `src/chitty/store.py`, `Repo._edit_stored` appends warnings for `edit.add_criteria` and the texts in `edit.set_criteria` to the `warnings` tuple it already receives (keep the planning-conflict warnings). `Repo.add` computes them from its `criteria` argument and passes them as `warnings=` to the `Change` it builds. Check the raw text, before `escape_literal_asterisks`.
- `chitty edit` and the MCP `edit` tool already show `Change.warnings`. Make `chitty add` print them unless `--json` is given, as `edit` does, and make the MCP `add` tool return `_change_result(change)`, as `edit` does.

Out of scope: `Task.with_criterion_text`, which `renumbering.py` uses to rewrite IDs in existing criteria; the ordering of `--ac` options (TASK-10222).

## Acceptance Criteria

- [ ] Property test (Hypothesis) `tests/test_model.py::TestCriteriaEdits::test_set_and_tick_same_criterion`: for any parsed ticket with criteria (drawn with `tests.ticket_strategies.ticket_texts`, as `criterion_cases` in `tests/test_criteria_line_breaks.py` does), any index N and any text from `string.printable[:95]` with no `\n` or `\r` that is nonempty after trimming, `with_criteria(set_criteria=[(N, text)], check=[N])` gives criterion N the trimmed text, checked; with `uncheck=[N]` it is unchecked; every other criterion keeps its text and checked state. Fails today with `TaskError`.
- [ ] Property test (Hypothesis) `tests/test_model.py::TestCriterionCheckboxWarnings::test_warns_once_per_boxed_text`: for any list of single-line texts, `criterion_checkbox_warnings` returns exactly one warning, mentioning `--check`, for each text whose trimmed form starts with `[ ]`, `[x]` or `[X]` (including `[x]text` with no space), and none for the rest. Vary the box, the surrounding whitespace and the remaining text, and mix in texts with no box.
- [ ] `tests/test_edit_warnings.py::TestEditWarnings::test_checkbox_criterion_text_warns_on_cli`: `chitty edit 1 --set-ac 2 Reworded --check 2` exits 0, and `show 1 --json` has `acceptance_criteria` item 2 with `checked` true and `text` `"Reworded"`. `chitty edit 1 --set-ac 2 "[x] Reworded"` and `chitty add Other -d x --ac "[x] Done"` each exit 0, store the text unchanged and print a warning mentioning `--check`. Regression test, which only has to keep passing: `tests/test_cli.py::TestEdit::test_edit_set_criterion_rejects_invalid_and_conflicting_numbers`.
- [ ] `tests/test_edit_warnings.py::TestEditWarnings::test_checkbox_criterion_text_warns_on_mcp`: with `call` from `tests/test_mcp.py`, `call("add", ..., ac=["[x] Done"])` and `call("edit", id=..., set_ac=[(1, "[x] Done")])` each return a `warnings` list with an item mentioning `--check`.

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
- 2026-12-02T20:56:13Z plan-loop: changed title, description, acceptance criteria
- 2026-12-02T20:56:13Z plan-loop to-approve → planning
- 2026-12-02T20:56:17Z plan-loop planning → cold-read
- 2026-12-02T20:57:35Z plan-loop: changed description, acceptance criteria
- 2026-12-02T20:57:35Z plan-loop cold-read → planning
- 2026-12-02T20:57:38Z plan-loop planning → to-approve
