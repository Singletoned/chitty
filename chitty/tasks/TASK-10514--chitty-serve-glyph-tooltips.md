---
title: '`chitty serve` glyph tooltips'
status: done
priority: low
created: 2026-12-16
moved_from: TASK-PGT796
---

## Description

Each card on the `chitty serve` planning page shows a row of glyphs after the
title: the status glyph, label glyphs (`LABEL_GLYPHS` and the epic glyph in
`src/chitty/model.py`) and, when other tickets wait on this one, the blocker
glyph with a count. They are plain text in the card heading (`_render_card` in
`src/chitty/page.py`), so the person has to know or look up what each one
means.

Give every glyph in that row a hover tooltip (an HTML `title`) that says what it
means:

- status glyph: the status, such as `Status: doing`;
- a label glyph: its label, such as `Label: bug`;
- the epic glyph: the epic label or labels on the ticket;
- the question glyph: the `question` label, open questions, or both, whichever
  apply;
- the blocker glyph: how many tickets wait on this one.

Labels with no glyph already show as text and need no tooltip. Keep label glyph
selection and order in one pure function used by both `label_summary` (which
`chitty list` uses) and the page, so the two cannot drift apart.

Out of scope: a page legend, `chitty list` output, and the review page (it shows
no glyphs).

## Acceptance Criteria

- [x] A Hypothesis property test in `tests/test_planning.py` renders a card with `render_page` for any status, any mix of glyph labels, epic labels and other labels, open questions on or off, and any waiting count. Working out the expected glyphs itself, it parses the card heading and shows that those glyphs appear in the same order as today, each in its own element whose decoded `title` gives the meaning listed in the description.
- [x] `chitty list` output is unchanged. Regression tests: `tests/test_list_glyphs.py::test_label_summary` and `tests/test_list_glyphs.py::test_glyphs_are_single_wide_characters`.

## Plan

Extract ordered label glyphs with their meanings into a pure model helper; retain the existing text summary and render escaped tooltip spans on planning cards. Add an independent property test of parsed headings and run list regressions and project checks.

## Notes

### 2026-12-18T02:57:01Z rosy-coral-dormouse

Decided: tooltip wording -> Label: name, Open questions, combined with a semicolon when both apply, and Tickets waiting: count; epic labels retain their full names, because these are explicit and readable.

### 2026-12-18T02:58:34Z rosy-coral-dormouse

Decided: property test all statuses -> temporarily extend the page waiting-status filter in the test, because render_page normally excludes non-waiting statuses and the criterion explicitly requires every status.

### 2026-12-18T03:06:41Z rosy-coral-dormouse

The heading property fails against the original model and page: backlog with no labels yields no titled glyph instead of Status: backlog. It passes with the implementation.

### 2026-12-18T03:15:19Z kind-indigo-puffin

Reviewed: tooltips and shared glyph selection are sound.
1: pass - make test passes the heading property; applying its test diff to the merge base and running pytest tests/test_planning.py::test_card_shows_glyphs -q failed with [] instead of [('💤', 'Status: backlog')].
2: pass - make test passes both list glyph regression tests; make check passes.

## Summary

Added escaped tooltips to planning card glyphs and shared ordered label glyph selection with list summaries. Property and list regression tests pass; make check and make test pass.

## History

- 2026-12-16T20:54:37Z golden-white-urchin → backlog
- 2026-12-16T20:54:38Z golden-white-urchin: changed notes
- 2026-12-16T20:59:34Z golden-white-urchin: changed title, priority
- 2026-12-16T20:59:34Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-PGT796
- 2026-12-17T13:02:48Z plan-loop: changed owner
- 2026-12-17T13:02:48Z plan-loop to-plan → planning
- 2026-12-17T13:03:55Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-17T13:04:03Z plan-loop planning → cold-read
- 2026-12-17T13:04:28Z plan-loop: cold read
- 2026-12-17T13:04:31Z plan-loop cold-read → planning
- 2026-12-17T13:04:43Z plan-loop: changed description, acceptance criteria
- 2026-12-17T13:04:47Z plan-loop planning → cold-read
- 2026-12-17T13:05:12Z plan-loop: cold read
- 2026-12-17T13:05:16Z plan-loop cold-read → planning
- 2026-12-17T13:05:21Z plan-loop: changed owner
- 2026-12-17T13:05:21Z plan-loop planning → to-approve
- 2026-12-17T17:35:11Z human to-approve → todo
- 2026-12-18T02:52:13Z rosy-coral-dormouse todo → doing
- 2026-12-18T02:56:34Z rosy-coral-dormouse: ran work with agent_command
- 2026-12-18T02:57:01Z rosy-coral-dormouse: changed notes; wrote the plan
- 2026-12-18T02:58:34Z rosy-coral-dormouse: changed notes
- 2026-12-18T03:06:41Z rosy-coral-dormouse: changed owner, notes, summary
- 2026-12-18T03:06:41Z rosy-coral-dormouse doing → review
- 2026-12-18T03:12:04Z kind-indigo-puffin: ran review with agent_command
- 2026-12-18T03:15:19Z kind-indigo-puffin: changed notes; ticked acceptance criteria
- 2026-12-18T03:15:19Z kind-indigo-puffin review → done
