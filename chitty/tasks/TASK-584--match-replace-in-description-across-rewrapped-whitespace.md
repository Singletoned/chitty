---
title: Match `--replace-in-description` across rewrapped whitespace
status: done
created: 2026-11-22
---

## Description

Descriptions wrap when saved or formatted, so `chitty edit --replace-in-description OLD NEW` (and MCP `edit`) fails with `found 0` when a phrase is broken across lines or list continuation indentation.

Change `replace_pairs(text, pairs)` in `src/chitty/store.py` (used by `Repo._edit_stored` and `Edit.apply`; `Edit.apply` keeps running `escape_literal_asterisks` on the result):

1. Keep exact matching first: `text.count(old) == 1` replaces that exact match; `> 1` raises the existing `ChittyError` with `found {count}`.
2. When `text.count(old) == 0`, `old == old.strip()` (no leading/trailing whitespace, which also excludes whitespace-only `old`), and `any(c.isspace() for c in old)`:
   - Build `r"\s+".join(re.escape(part) for part in re.split(r"\s+", old))` and collect non-overlapping matches via `re.finditer`.
   - If `len(matches) != 1`, raise `--replace-in-description OLD must occur exactly once; found {len(matches)} of {old!r}`.
   - Replace the matched span with literal `new` (`text[:m.start()] + new + text[m.end():]`, never interpreting regex backreferences like `\1`).
3. Leave `old` with leading/trailing whitespace, whitespace-only `old`, or no whitespace on the exact-match path.

Tests:

- Hypothesis property tests on `replace_pairs` (in `tests/test_store.py` or a new `tests/test_property_replace_pairs.py`):
  - **Rewrapped match & literal `new`**: for `old` with internal whitespace only (including regex metacharacters) rewrapped with arbitrary spaces/tabs/newlines and literal `new` (including backslashes/`\1`), when the flexible pattern matches only the embedded `wrapped_old` span in `prefix + wrapped_old + suffix`, `replace_pairs` returns `prefix + new + suffix`.
  - **Exact precedence**: when `old` occurs literally once alongside a differently-spaced variant, the exact occurrence is replaced.
  - **Refusals**: when `text.count(old) == 0` and flexible matching finds 0 or >=2 matches, `replace_pairs` raises `ChittyError` with `found N`; boundary/only-whitespace `old` stays exact-only.
  - **Ordered pairs**: an earlier replacement can create a later wrapped match, and a later ambiguous wrapped pair raises `ChittyError`.
- `tests/test_cli.py`: `chitty edit --replace-in-description` updates a line-wrapped description and refuses an ambiguous wrapped pair (including after an earlier valid pair) without writing.

Out of scope: matching across Markdown formatting differences (escaped asterisks, backticks) and CLI/MCP flag changes.

## Acceptance Criteria

- [x] Hypothesis property tests on `replace_pairs` cover rewrapped-whitespace replacement, ordered pairs, and `found 0`/`found N` refusals as specified; the rewrapped-match and ordered-wrapped-pair tests fail before the change and pass after it
- [x] `tests/test_cli.py` verifies `chitty edit --replace-in-description` matches a wrapped description and refuses an ambiguous wrapped pair without modifying the file; the wrapped-match test fails before the change and passes after it
- [x] Regression tests: exact-match precedence, boundary/whitespace-only `old` staying exact-only, existing `--replace-in-description` tests in `tests/test_cli.py`, `tests/test_mcp.py`, `tests/test_store.py`, and `make check` pass

## Plan

Add property and CLI regression tests, demonstrate wrapped cases fail, implement exact-first whitespace-flexible span replacement, then format and run checks.

## Notes

Before the fix, property tests for rewrapped and ordered pairs and the CLI wrapped-match test fail with found 0; the ambiguous case also incorrectly reports found 0.

Reviewed: implementation follows exact-first matching and literal span replacement.
1: pass - property tests pass in `make check`; on the merge base, running the rewrapped and ordered tests with the branch tests applied fails with `found 0 of '1 1'`.
2: pass - CLI ambiguity and atomicity test passes in `make check`; the wrapped-match test on the merge base fails with `found 0 of 'alpha beta'`.
3: pass - `make check` passes: 1379 tests and 745 subtests, including exact precedence, exact-only boundaries, and existing CLI, MCP and store tests.

## Summary

Exact matches retain precedence; otherwise internally spaced phrases match rewrapped whitespace with literal replacements and atomic ambiguity refusal. Property and CLI tests cover the behavior. Confirmed wrapped property and CLI tests fail before the fix; make check passes.

## History

- 2026-11-22T13:57:50Z friendly-jade-stoat → backlog
- 2026-11-22T13:57:51Z friendly-jade-stoat: changed notes
- 2026-11-27T11:55:22Z eager-bronze-dormouse backlog → planning
- 2026-11-27T11:57:12Z eager-bronze-dormouse: changed description, acceptance criteria
- 2026-11-27T11:57:12Z eager-bronze-dormouse planning → cold-read
- 2026-11-27T11:59:35Z eager-bronze-dormouse: replaced notes; changed description, acceptance criteria
- 2026-11-27T11:59:35Z eager-bronze-dormouse cold-read → planning
- 2026-11-27T11:59:40Z eager-bronze-dormouse planning → cold-read
- 2026-11-27T12:00:40Z eager-bronze-dormouse: changed description, acceptance criteria
- 2026-11-27T12:02:18Z eager-bronze-dormouse cold-read → planning
- 2026-11-27T12:02:22Z eager-bronze-dormouse planning → todo
- 2026-11-27T23:44:01Z rosy-indigo-newt todo → doing
- 2026-11-27T23:46:05Z rosy-indigo-newt: wrote the plan
- 2026-11-27T23:46:46Z rosy-indigo-newt: changed notes
- 2026-11-27T23:48:49Z rosy-indigo-newt: changed summary
- 2026-11-27T23:50:38Z rosy-indigo-newt doing → review
- 2026-11-27T23:55:36Z daring-umber-marten: changed notes; ticked acceptance criteria
- 2026-11-27T23:55:36Z daring-umber-marten review → done
