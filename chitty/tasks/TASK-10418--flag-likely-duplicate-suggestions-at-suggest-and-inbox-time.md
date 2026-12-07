---
title: Flag likely duplicate suggestions at suggest and inbox time
status: dropped
created: 2026-12-07
moved_from: TASK-RY3K3R
---

## Description

### Problem

`chitty inbox --pull` imports every waiting suggestion as a new ticket with no duplicate check. In taidy on 2026-12-04 one pull brought in 7 suggestions, but only 4 distinct issues; the planner then had to read all of them, spot the overlaps by hand and drop 4 tickets.

### Examples from that pull

- Four reports of one taplo panic, from three projects:
  - `Formatting TOML panics on a long line with an inline comment` (from chitty)
  - `taidy format fails when taplo 0.9.0 panics on a long trailing TOML comment` (from echonomicon)
  - `TOML formatter panics on a valid file with trailing comments` (from a shelfpath scratchpad path)
  - `taplo formatter panics on chitty.toml inline comment` (from shelfpath)

  Two quote the same signature, `formatter/mod.rs:684` with `assertion failed: entry.comment.is_none()`; the other two quote `taplo::formatter::add_entries`. All four share `taplo`, `panic`, and an inline or trailing comment.
- `Publish a working release to PyPI (promote taidy TASK-13)` names an existing taidy ticket in its own title. That ticket already says in its notes that an earlier copy of the same echonomicon request was merged into it.

### Proposal (deterministic; a human or agent makes only the final call)

1. Compare a new suggestion's title and description with the target project's open tickets and its other waiting suggestions, by word overlap (stdlib `difflib` or token Jaccard is enough).
2. Extract error signatures and match them exactly: `file:line` references, panic or assertion messages, quoted commands, and ticket IDs (`TASK-13`, `other TASK-4`). An ID match to an open ticket is a near-certain duplicate.
3. At `chitty suggest` time, show the sender the top matches and let them add their evidence to an existing suggestion or ticket instead of creating a new one (for example a way to append to a named suggestion). This stops duplicates at the source, where the sender still has the context.
4. As a backstop, mark likely duplicates in `chitty inbox` output (`possible duplicate of TASK-13`, `same signature as <suggestion id>`), and when pulling, offer to merge a flagged one as a note on the matched ticket.

Flag, do not auto-merge: the matching is cheap, but the final decision needs judgement.

Also: the error above (`Description text changed section boundaries; use ### for headings`) hit this very suggestion on first try because it used `##` headings. `chitty suggest` could demote headings itself rather than refuse.

## Notes

### 2026-12-07T21:40:13Z kind-ochre-toad

Suggestion origin: taidy

## Summary

Duplicate of TASK-636 (duplicate hints in `chitty inbox`); its examples are noted there.

## History

- 2026-12-07T21:40:12Z kind-ochre-toad → backlog
- 2026-12-07T21:40:13Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-RY3K3R
- 2026-12-07T22:17:19Z kind-ochre-toad: changed summary
- 2026-12-07T22:17:19Z kind-ochre-toad backlog → dropped
