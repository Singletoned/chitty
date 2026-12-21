---
title: Owner-confirmed human tickets cannot be closed by the session that records the confirmation
status: dropped
created: 2026-12-21
provisional: true
---

## Description

Echonomicon HUMAN-5, 2026-12-19: the owner said 'human-5 is done' (their own playback confirmation is the only criterion). Closing it took: edit -s review (runs the full check, ~60s, and failed once on a flaky test), then -s done, which refused because the same session moved it to review. So it now sits in review waiting for another session to rubber-stamp the owner's own words. Also: chitty note followed by edit -s done does not count the note as the review, and after it is added the note cannot be removed while in review (--rm-note refused), so a stray 'Reviewed:' note remains. Suggest: let a human-owned ticket go to done straight away on a recorded owner confirmation (for example edit -s done --owner-confirmed --note ...), without running checks for ticket-only edits.

## Notes

### 2026-12-21T20:41:46Z quick-zinc-ibis

Suggestion origin: echonomicon

## Summary

Already fixed by TASK-10539: a human closes a human-owned `todo` or `doing` ticket in one step with a summary, without going through `review`.

## History

- 2026-12-21T20:41:45Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:46Z quick-zinc-ibis: changed notes
- 2026-12-21T20:46:52Z quick-zinc-ibis: changed summary
- 2026-12-21T20:46:52Z quick-zinc-ibis backlog → dropped
