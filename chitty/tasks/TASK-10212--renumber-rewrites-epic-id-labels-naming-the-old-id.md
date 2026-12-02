---
title: Renumber rewrites `epic:<ID>` labels naming the old ID
status: todo
labels:
  - bug
created: 2026-12-02
---

## Description

When `chitty land`, `chitty run` or `chitty renumber` gives a ticket a new ID, it rewrites mentions of the old ID in other tickets' titles, `depends_on`, sections and criteria (`rewrite_task` in `src/chitty/renumbering.py`, called only from `Repo._prepare_renumbering` in `src/chitty/store.py`). It does not touch labels. So a child labelled `epic:TASK-EDDJVK` keeps that label after its parent becomes `TASK-10148`, and the epic grouping breaks. This happened on 2026-11-30: 52 children kept dangling labels and needed 52 hand edits. The plan guide recommends `epic:<ID>` labels and planning on `plan/` branches, so it will happen again.

Change `rewrite_task` so that a label exactly equal to `"epic:" + str(old)`, for an `old` in the mapping, becomes `"epic:" + str(new)` in the same position. Compare strings case-sensitively, as `replace_ids` does for text: do not parse the label with `TaskId.parse`, which upper-cases. Leave every other label alone, including bare ID labels such as `TASK-1`, labels mentioning an ID in prose, and named epics such as `epic:plan-loop`.

Tests in `tests/test_property_renumbering.py`:
- `property_preserved` keeps checking labels, except those exactly equal to `epic:<mapped old>`; `test_rendered_mutation_fails_preserved_multiline_labels` (bare `TASK-1` label) depends on that check and must still pass.
- `property_fields` checks the rewritten `epic:` labels.
- `rewrite_cases` gets labels from `ticket_texts(IDS)`, which are prose. Append drawn `epic:` labels naming mapped IDs, unmapped IDs and a name such as `epic:other`, never `epic:<target>`.

Out of scope: a ticket that already holds a dangling `epic:<new>` before renumbering; a `chitty check` warning for an `epic:<ID>` label that names no ticket (renumbering was the only known cause), and repairing labels already left dangling.

## Acceptance Criteria

- [ ] Property test `tests/test_property_renumbering.py::TestRewriteProperties::test_fields` (Hypothesis, `rewrite_cases` extended as described): for any ticket and mapping, after `rewrite_task` each label equal to `epic:<old>` with `old` in the mapping is `epic:<mapping[old]>`, and every other label, the label order and the label count are unchanged. Fails without the change.
- [ ] New test `tests/test_renumber.py::TestRenumberUnique::test_rewrites_epic_labels_naming_the_renumbered_ticket`, built like `test_rewrites_references_for_numbered_and_provisional_tickets`: through the CLI, a ticket added with labels `epic:<old>` and `epic:other` has labels `epic:<new>` and `epic:other` after `chitty renumber` of the target, for both a numbered and a provisional target, and `chitty check` passes. Fails without the change. Regression tests: `tests/test_property_renumbering.py::TestRewriteProperties::test_preserved` and `::test_rendered_mutation_fails_preserved_multiline_labels`.

## History

- 2026-12-02T15:48:15Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:16Z kind-ebony-gannet: changed notes
- 2026-12-02T15:50:22Z kind-ebony-gannet: changed labels
- 2026-12-02T16:06:22Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T19:58:11Z plan-loop: changed owner
- 2026-12-02T19:58:11Z plan-loop to-plan → planning
- 2026-12-02T19:59:08Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-02T19:59:08Z plan-loop planning → cold-read
- 2026-12-02T20:00:20Z plan-loop: changed description, acceptance criteria
- 2026-12-02T20:00:20Z plan-loop cold-read → planning
- 2026-12-02T20:00:26Z plan-loop planning → cold-read
- 2026-12-02T20:01:14Z plan-loop: changed description
- 2026-12-02T20:01:14Z plan-loop cold-read → planning
- 2026-12-02T20:01:18Z plan-loop planning → to-approve
- 2026-12-02T20:39:13Z human: changed owner
- 2026-12-02T20:39:13Z human to-approve → todo
