---
title: Dismiss an inbox suggestion with a reason, without pulling it
status: to-plan
labels:
  - epic:TASK-635
created: 2026-12-02
---

## Description

Triagers pull every suggestion into the backlog and then drop the junk one ticket at a time, because the inbox cannot dismiss a suggestion. On 2026-12-02 triaging 56 suggestions meant pulling all of them and then 24 separate `chitty edit -s dropped` calls. `chitty inbox --pull --id` already pulls chosen suggestions; what is missing is a way to remove one from the inbox with a recorded reason, so it is neither pulled nor left waiting.

Decided (the person, 2026-12-02): narrow this ticket to dismissing. Keep the command surface small (an option on `chitty inbox`, not a new command). Related: TASK-636 (show likely duplicates per suggestion).

## Notes

### 2026-12-02T15:48:34Z kind-ebony-gannet

Suggestion origin: echonomicon

## History

- 2026-12-02T15:48:34Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:34Z kind-ebony-gannet: changed notes
- 2026-12-02T15:51:22Z kind-ebony-gannet: changed labels
- 2026-12-02T18:10:48Z kind-ebony-gannet: changed title, description
- 2026-12-03T19:44:11Z kind-ebony-gannet backlog → to-plan
