---
title: 'Ticket text: survive a Markdown formatter; verbatim attachments'
status: backlog
priority: low
created: 2026-12-21
moved_from: TASK-QMDDV2
---

## Description

Need: Chitty should write free text (notes, criteria, summaries) into ticket files so that the raw file says exactly what the author meant, and a standard Markdown formatter leaves the meaning unchanged. Optionally, let tickets carry verbatim file attachments (logs, command output, long evidence) stored beside the ticket and never formatted.

Why: in echonomicon, `taidy format .` (chitty.toml also has `autoformat = "uv run --extra dev taidy format"`) rewrites about 15 old ticket files on `main`. Every rewrite renders to identical HTML under CommonMark (checked with markdown-it), so the formatter is correct. But agents read the raw source, not the rendered HTML, and the raw text changes:
- `grep -n 'librosa.load\|sf.read'` (a regex, written unfenced) becomes `grep -n 'librosa.load|sf.read'`: a different command.
- Notes passed with literal `\n` (an agent meant newlines) become `\\n`.
- `start <5s` becomes `start \<5s`; code spans wrapped across lines get joined.
Chitty puts the text into Markdown as-is, so Markdown-special characters in commands and regexes mean something other than what the author meant. Cost: every `mate check` (which runs `mate format`) dirties the worktree with ~20 unrelated files; reviewers revert them because Chitty will not mark a ticket done in a dirty worktree. One agent misreported this as a taidy bug.

Ideas (receiver decides):
- Escape Markdown specials in free text on write, or put command-like text in code spans or fences, so the stored source survives a formatter round-trip; run the configured `autoformat` on every write, including the runner's notes.
- Reject or convert literal `\n` in `--note` and similar arguments (likely an agent quoting mistake).
- A `chitty fix` step that normalizes legacy ticket files once.
- Attachments: `chitty note ID --attach FILE` storing verbatim content (e.g. `chitty/tasks/<ticket>/attachments/`), excluded from formatting, linked from the note. Owner raised this idea.

Evidence: echonomicon `main` at 5f76b078; run `taidy format .` in a detached worktree and `git diff -- chitty` (e.g. TASK-145, TASK-143 notes).

## Notes

### 2026-12-21T20:41:54Z quick-zinc-ibis

Suggestion origin: echonomicon

## History

- 2026-12-21T20:41:54Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:54Z quick-zinc-ibis: changed notes
- 2026-12-21T20:48:01Z quick-zinc-ibis: changed title, priority
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-QMDDV2
