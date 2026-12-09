---
title: 'Plan guide: cold-read `untestable` tickets'
status: done
labels:
  - epic:owner-labels
  - untestable
created: 2026-12-07
moved_from: TASK-ANBAD4
---

## Description

The plan guide (`src/chitty/roles/plan.md`, lines 9-11) tells planners to give an `untestable` ticket the owner `untestable` and to skip its cold read. Both are rules hard-coded to one label:

- The owner is no longer needed: from `TASK-10390` the label alone describes the ticket, and `[label_owners]` (`TASK-10437`) decides who works and reviews it.
- A ticket that cannot be tested still has to say clearly what to change, and a cold read is how planning checks that.

Delete "Set its owner to `untestable` too and skip the cold read." Keep the rest of the paragraph: when to use the label, describe the change and why, criteria are optional, and the note on guide and prompt text. The guide gets shorter. In the `untestable` bullet of `docs/plan/pipeline-and-feedback.md`, change "get the label and owner `untestable`" (line 10) to "get the label `untestable`" and delete "They skip cold reads." (line 15).

## Plan

1. In `src/chitty/roles/plan.md`, delete the sentence "Set its owner to `untestable` too and skip the cold read." and keep the rest of the paragraph intact.
2. In `docs/plan/pipeline-and-feedback.md`, update the `untestable` bullet to say "get the label `untestable`" (removing "and owner") and delete "They skip cold reads.".
3. Run `make check` and `make test`, commit, and move `TASK-10434` to `review`.

## Notes

### 2026-12-09T21:19:06Z tidy-ebony-dormouse

Reviewed: guide and doc wording only, no numbered criteria. description: pass - `src/chitty/roles/plan.md` drops only "Set its owner to `untestable` too and skip the cold read." and keeps the rest of the paragraph; the guide's existing "Cold-read every ticket" rule now applies without exception. `docs/plan/pipeline-and-feedback.md` says "get the label `untestable`" and no longer says "They skip cold reads." The change only cuts text, so there is no shorter wording to ask for. Non-blocking: in that bullet, "(selection treats the label alone as that owner)" now has no antecedent; `TASK-10390` rewrites this bullet when it removes label-as-owner selection. Checks: `make check` and `make test` (1847 passed) in the ticket worktree.

## Summary

Removed the hard-coded `untestable` owner and skip-cold-read rules from `src/chitty/roles/plan.md` and `docs/plan/pipeline-and-feedback.md`:
- Deleted "Set its owner to `untestable` too and skip the cold read." from `src/chitty/roles/plan.md`, keeping the rest of the paragraph.
- Updated `docs/plan/pipeline-and-feedback.md` to say "get the label `untestable`" and deleted "They skip cold reads.".
- Verified `ruff format --check`, `ruff check`, and `pyright` pass.

## History

- 2026-12-07T21:38:43Z plucky-ebony-falcon → planning
- 2026-12-07T21:39:25Z plucky-ebony-falcon planning → cold-read
- 2026-12-07T21:40:05Z plucky-ebony-falcon: changed description
- 2026-12-07T21:40:05Z plucky-ebony-falcon cold-read → planning
- 2026-12-07T21:41:06Z plucky-ebony-falcon planning → todo
- 2026-12-07T21:41:18Z plucky-ebony-falcon: renumbered from TASK-ANBAD4
- 2026-12-08T09:14:52Z mellow-zinc-zander: changed owner
- 2026-12-08T09:14:52Z mellow-zinc-zander todo → doing
- 2026-12-08T09:16:40Z mellow-zinc-zander: wrote the plan
- 2026-12-08T09:22:18Z mellow-zinc-zander: changed owner, summary
- 2026-12-08T09:22:18Z mellow-zinc-zander doing → review
- 2026-12-09T21:19:06Z tidy-ebony-dormouse: changed notes
- 2026-12-09T21:19:06Z tidy-ebony-dormouse review → done
