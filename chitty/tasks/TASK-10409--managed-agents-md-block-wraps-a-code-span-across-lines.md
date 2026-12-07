---
title: Managed AGENTS.md block wraps a code span across lines
status: dropped
created: 2026-12-07
moved_from: TASK-MJSTDF
---

## Description

The block that Chitty manages in AGENTS.md has the code span `Review failed (<cause>):` broken across two lines ("starts `Reviewed:` or `Review failed" then "(<cause>):`, then has..."). mdformat (with mdformat-gfm) joins it onto one line. So any project that formats Markdown with mdformat, as taidy is about to do, disagrees with Chitty every time the block is rewritten. Fix: re-wrap the template so no code span crosses a line break. Evidence: run `uvx --with mdformat-gfm --with mdformat-frontmatter mdformat --number AGENTS.md` in the taidy repo at 567cfc1; that block is the only change in the file.

## Notes

### 2026-12-07T21:40:22Z kind-ochre-toad

Suggestion origin: taidy

## Summary

Fixed directly on `hotfix/review-note-wrap` (landed 2026-12-07): `src/chitty/guide-runner.md` no longer breaks a code span across lines; `AGENTS.md` follows at the next `chitty init`.

## History

- 2026-12-07T21:40:22Z kind-ochre-toad → backlog
- 2026-12-07T21:40:22Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-MJSTDF
- 2026-12-07T23:22:07Z kind-ochre-toad: changed summary
- 2026-12-07T23:22:07Z kind-ochre-toad backlog → dropped
