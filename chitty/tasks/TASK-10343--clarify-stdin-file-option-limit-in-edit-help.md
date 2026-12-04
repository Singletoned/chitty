---
title: Clarify stdin file option limit in edit help
status: dropped
created: 2026-12-04
---

## Description

I passed --note-file - and --summary-file /dev/stdin together; the command rejected multiple stdin file options. Mention the one-stdin limit in edit help to prevent this mistake.

## Notes

### 2026-12-04T20:05:33Z sunny-fawn-kestrel

Suggestion origin: chitty

## Summary

Not worth it: the error already names the clash ("only one file option can read stdin: ..."); one retry does not justify longer help.

## History

- 2026-12-04T20:05:32Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:33Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:04:02Z sunny-fawn-kestrel: changed summary
- 2026-12-04T21:04:02Z sunny-fawn-kestrel backlog → dropped
