---
title: Loop stop reports lack the child failure reason
status: backlog
labels:
  - epic:TASK-10153
created: 2026-12-12
moved_from: TASK-CV4DCE
---

## Description

On 2026-12-12 at 21:55 UTC, Sump reported `chitty run --loop stopped: exit 1` from actor `brisk-white-adder` (occurrence `b89e28be63ca4045b04bec8cdff89372`, release `ffde310d3`). The report had no diagnostic or reference to one. The latest ticket agent log contained a successful review, not the stop reason, so the cause of this exit is unconfirmed.

`src/chitty/run.py` runs each loop attempt with inherited output and reports the exit code, forwarded arguments, and loop actor. `TASK-502` deliberately reports loop stops separately from child failures; a child can exit before its own reporter runs. Plan how to make the stop report point to the failing attempt's diagnostic even in that case, without buffering live terminal output or sending unbounded or sensitive output to the reporter. Keep exit and idle behavior unchanged.

## Notes

### 2026-12-17T19:03:32Z intrepid-russet-heron

On 2026-12-17 at 17:55 UTC, loop occurrence `1bf8aff75ff844e3a9eb61c824deb82a` reported only exit 1. A separate child report (`2d664e0b8a3a4ca99b8b0f99b4b83f55`), captured 100 ms earlier on the same release, names the `TASK-10510` coverage-floor failure and its log. The loop report does not link to it.

### 2026-12-17T19:45:02Z friendly-dusky-badger

Recurred at 19:06 UTC on 2026-12-17: loop occurrence `6d641dc117a14858b8e6ece853eba93d` reports only exit 1. The separate child occurrence `cc756784b2db4cd28fcf649a5130dca8`, captured 100 ms earlier on the same release, identifies the `TASK-10510` preflight coverage-floor failure and gives the saved log path. The loop report still has no link to the diagnostic. Coverage variation is tracked in `TASK-10530`.

### 2026-12-17T19:52:44Z nimble-pearl-newt

On 2026-12-17 at 19:49:24 UTC, loop occurrence `4e445d4643e94ca0868efc3ccbcba574` again reported only exit 1. On the same release (`3cc04cd23`), the child occurrence `633cb087e7184f9297a3c443af82e503`, captured 117 ms earlier, identifies the `TASK-10532` preflight coverage-floor failure and links to `.git/chitty/run/TASK-10532-20261217194516952794Z.log`. The loop report still does not link to that diagnostic. The coverage failure itself was fixed separately (`TASK-10530`).

### 2026-12-17T22:31:31Z witty-lilac-raven

Recurred on 2026-12-17 at 22:22:57 UTC: Sump occurrence `f1ef05423ba1411b999fc4cbb5e1964b` reports only exit 1. The event context identifies actor `lively-russet-eel`, arguments `--mode plan`, and release `69585faaa`, but contains no diagnostic or log reference. No matching child error was found in Sump; the underlying cause is unconfirmed.

## History

- 2026-12-12T22:45:26Z calm-quartz-eel → backlog
- 2026-12-12T22:45:38Z calm-quartz-eel: renumbered from TASK-CV4DCE
- 2026-12-17T19:03:32Z intrepid-russet-heron: changed notes
- 2026-12-17T19:45:02Z friendly-dusky-badger: changed notes
- 2026-12-17T19:52:44Z nimble-pearl-newt: changed notes
- 2026-12-17T22:31:31Z witty-lilac-raven: changed notes
