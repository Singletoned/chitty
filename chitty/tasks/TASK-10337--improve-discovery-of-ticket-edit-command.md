---
title: Improve discovery of ticket edit command
status: dropped
created: 2026-12-04
---

## Description

A reviewer tried chitty update --help to find status and note options; the CLI returned an error directing them to chitty edit. Consider supporting update as an alias or showing edit help for this common form.

## Notes

### 2026-12-04T20:05:31Z sunny-fawn-kestrel

Suggestion origin: chitty

## Summary

Not worth it: `chitty update` already answers "use `chitty edit`"; an alias adds surface area to save one command.

## History

- 2026-12-04T20:05:30Z sunny-fawn-kestrel → backlog
- 2026-12-04T20:05:31Z sunny-fawn-kestrel: changed notes
- 2026-12-04T21:04:05Z sunny-fawn-kestrel: changed summary
- 2026-12-04T21:04:05Z sunny-fawn-kestrel backlog → dropped
