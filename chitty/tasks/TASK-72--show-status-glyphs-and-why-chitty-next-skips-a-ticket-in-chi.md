---
title: Show status glyphs, and why `chitty next` skips a ticket, in `chitty list`
status: done
priority: high
created: 2026-11-01
---

## Description

The human wants `chitty list` to tell a person accurately what the queue is doing. On 2026-11-06 it listed several `todo` tickets while `chitty next --mode work` said `no next ticket`: some were owned by `human` and the rest waited on unfinished dependencies, and the list showed neither. Words are also slower to scan than symbols.

Rescoped by the human on 2026-11-06: this no longer waits for `TASK-70` or `TASK-74`. When those add `queued` or `blocked_by`, they give them glyphs in the same mapping. The older note below about 🔒 and ⛔ is superseded by this description.

Two changes to the human-readable `chitty list` output (`list_` in `src/chitty/cli.py`); `--json` keeps its words.

1. Each row shows a fixed glyph for its status before the status word, from one mapping in `src/chitty/model.py`: `backlog` 💤, `todo` 📋, `doing` 🔨, `review` 👀, `blocked` ⛔, `done` ✅. Keep the status word, so rows still grep. Every glyph is two columns wide, so plain padding keeps the columns aligned; pad the status word to the longest status (`backlog`, `blocked`: 7 characters), which also fixes today's misalignment of `blocked`.
2. A ticket that `chitty next` skips says why, at the very end of its row after any labels and branch: `👤 human` for owner `human` or a ticket in the `human` context, `🔒 waits on TASK-190, TASK-191` for a `todo` ticket with unfinished dependencies (only those not done, judged by `_dependency_is_done` exactly as `chitty next` judges them, which looks at `main`), and `⚠️ <message>` when a dependency reference is broken, so one bad ticket cannot make `chitty list` fail. `doing` and `review` tickets ignore dependencies in `chitty next` (`PLAN.md`, "Next action and runner"), so they never get 🔒. Rows for `backlog`, `blocked` and `done` get no reason: their status already says it. When several reasons apply, show the first one `chitty next` checks.

The reason must come from the same code as `next_action`, so the two cannot disagree. Split `_ticket_action` in `src/chitty/store.py` into a public `skip_reason(repo, stored) -> str | None`, holding the rules and returning the text above, and the part that builds the `NextAction`. `next_action` skips a ticket with a reason; `ticket_action` (the `--ticket` path) keeps its current `ChittyError` messages, which existing tests check. A ticket with no reason shown is one `chitty next` could select. The CLI `list --json` and the MCP `list` tool in `src/chitty/mcp.py` each add a `skipped` field, the reason or `null`; do not put it in `StoredTask.as_dict`, which `show`, `add` and `edit` also use.

`TASK-197` (in `doing`) adds owners other than `human` that `chitty next` skips at `todo` and `doing`; whichever of the two lands second makes that rule return `👤 <owner>` from `skip_reason`. Update the `CLI` and "Next action and runner" sections of `PLAN.md`, and the `chitty list` paragraph in `README.md`. Out of scope: `chitty show`, colour, and run locks (`TASK-200`).

## Acceptance Criteria

- [x] `README.md` and `PLAN.md` describe the glyphs and the reasons
- [x] Tests show each status's glyph in `chitty list` with the columns aligned, and `--json` and the MCP `list` tool unchanged apart from `skipped`
- [x] Tests show a `todo` ticket waiting on an unfinished dependency, one owned by `human` and one with a broken dependency marked with their reasons, a `todo` ticket with a finished dependency and a `doing` ticket with an unfinished one unmarked, and every unmarked `todo`, `doing` or `review` ticket being one `chitty next` can select

## Plan

Inspect existing list/next/store/MCP behavior and tests, add a shared skip_reason plus status glyph rendering and JSON skipped fields, update documentation, then run the focused regression tests and full make check.

## Notes

With the human: the queued emoji must read as blocked by another ticket, not just waiting. Candidates: 🔒 for queued (it unlocks by itself when the task in front finishes) and ⛔ for `blocked_by` (needs someone to act).

Cold read by a fresh Sonnet subagent, 2026-11-06. Fixed: the shape of the refactor (`skip_reason` plus unchanged `ticket_action` errors), that dependency reasons use `_dependency_is_done` on `main`, alignment by fixed two-column glyphs and a seven-character status, where the reason goes, no reason for `backlog`/`blocked`/`done`, the first reason winning, `skipped` only in the two list outputs, the `human` context, broken dependencies shown not raised, 🔒 only on `todo` because `doing` and `review` ignore dependencies, and which doc sections change. Rejected: none.

Review failed (work): skip_reason does not report non-human owners. A todo or doing ticket owned by another agent is unmarked by chitty list, but \_ticket_action skips it when chitty next runs without --owner, so criterion 3 is unmet. Return the owner reason (for example, 👤 agent) from the shared skip logic and add regression coverage.
1: pass - documentation describes the glyphs and reasons
2: pass - status glyph and skipped-field coverage is present
3: fail - non-human owned tickets are unmarked even though chitty next skips them

Regression test for non-human owners failed before the fix: list omitted 👤 agent. skip_reason now reports non-human owners for todo/doing, while --owner selection still preserves dependency checks. Focused test passes; make check Python suite passes (332 tests), Node tests emit 26 dots but do not exit before timeout.

Reviewed: all acceptance criteria pass; focused CLI/MCP regressions and full Python checks pass. npm test prints 26 passing tests but does not exit, an existing verification issue unrelated to this ticket.
1: pass - documentation describes the glyphs and reasons
2: pass - status glyph and skipped-field coverage is present
3: pass - list skip reasons agree with next selection, including non-human owners

## Summary

Added non-human owner skip reasons for todo/doing tickets and preserved dependency checks for --owner selection. Added regression coverage proving list shows 👤 agent and chitty next selects only the unowned ticket. Verification: focused regression passed; make check passed Ruff, Pyright, and 332 Python tests; Node tests printed 26 passing dots but did not exit before the command timeout. chitty fix reports only pre-existing Markdown warnings.

## History

- 2026-11-01 → backlog
- 2026-11-06T09:26:17Z youthful-toad: changed title, priority, dependencies, description, acceptance criteria
- 2026-11-06T09:29:01Z youthful-toad: changed description, acceptance criteria, notes
- 2026-11-06T09:31:13Z youthful-toad backlog → todo
- 2026-11-06T16:33:27Z calm-ibis todo → doing
- 2026-11-06T16:33:39Z calm-ibis: wrote the plan
- 2026-11-06T16:52:58Z calm-ibis: changed summary; ticked acceptance criteria
- 2026-11-06T16:52:58Z calm-ibis doing → review
- 2026-11-06T17:01:44Z vivid-dormouse: changed acceptance criteria, notes
- 2026-11-06T17:01:44Z vivid-dormouse review → doing
- 2026-11-06T18:00:58Z kind-badger: changed notes
- 2026-11-06T18:00:59Z kind-badger: ticked acceptance criteria
- 2026-11-06T18:01:13Z kind-badger: changed summary
- 2026-11-06T18:01:14Z kind-badger doing → review
- 2026-11-06T18:22:33Z zesty-newt: changed notes
- 2026-11-06T18:22:33Z zesty-newt review → done
