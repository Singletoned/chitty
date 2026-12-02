---
title: Allow --set-ac and --check on the same criterion, and reject criterion text starting with a checkbox
status: planning
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

In circuitry, `chitty edit HUMAN-6 --set-ac 1 "..." --check 1` failed with "criterion 1 is given to both --set-ac and --check", although rewording a criterion and ticking it in one edit is a normal step when closing a human ticket. As a workaround the agent passed `--set-ac 1 "[x] text"`. Chitty accepted it and stored `1. [ ] [x] text`, a literal checkbox inside the text, and it needed a third edit to fix. What would have prevented it: apply --set-ac before --check so both can name the same criterion, and refuse criterion text that starts with `[ ]` or `[x]`, with an error pointing to --check.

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
