---
title: "Withdraw: front matter indent churn was not chitty's fault"
status: dropped
created: 2026-12-02
---

## Description

Withdraws the suggestion 'Task front matter list indent disagrees with taidy, causing format churn' (id 53c9996546934b0ab3bd3c961cf76a19, 2026-12-01). The cause was prettier reading the user's ~/.editorconfig (4-space indents for \*.md) when run in a sibling git worktree, whose .git is a file, so the lookup did not stop at the checkout. circuitry fixed it with a root .editorconfig (commit 8bccae7). No chitty change is needed; close both suggestions.

## Notes

### 2026-12-02T15:48:24Z kind-ebony-gannet

Suggestion origin: circuitry

## Summary

Junk: a withdrawal notice for TASK-10220, not work.

## History

- 2026-12-02T15:48:23Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:24Z kind-ebony-gannet: changed notes
- 2026-12-02T15:49:40Z kind-ebony-gannet: changed summary
- 2026-12-02T15:49:40Z kind-ebony-gannet backlog → dropped
