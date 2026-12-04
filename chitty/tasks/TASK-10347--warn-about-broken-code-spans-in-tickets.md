---
title: Warn about broken code spans in tickets
status: todo
created: 2026-12-04
moved_from: TASK-DPFRKQ
---

## Description

Ticket text with mispaired backticks renders as something other than what its author meant, and a formatter can then make it worse: prettier garbled TASK-10086's text. Nothing catches this. A scan on 2026-12-04 found 37 tickets with such text, almost all code spans paired the wrong way round. Two real examples:

```text
replace `Use `parent` to group flat IDs.` with the new sentence.
fails with ``chitty run` requires setup to be configured`.
```

Add a pure function `code_span_problems(text: str) -> list[str]` in `src/chitty/check.py`. Parse `text` as a standalone string with the existing `MARKDOWN_DELIMITERS` parser, which the delimiter check already uses (block parse, then each `inline` token's children), so an escaped backtick stays a `text_special` token and is allowed. Report:

- a backtick inside a `text` token: a backtick that opens no code span;
- a `code_inline` token whose preceding `text` token ends with a character for which `str.isalnum()` is true: a code span starting inside a word, the usual sign of mispairing.

A letter after a code span (a plural such as `TaskId` followed by `s`) is allowed. Fenced and indented code blocks are not inline, so they are never checked.

Call it from `_markdown_warnings` for the same fields as the delimiter check, adding one warning per field: "<field> has broken backticks: <problem>; check the pairs".

Out of scope: refusing writes (a follow-up ticket makes this an error once existing tickets are fixed); fixing the existing tickets.

## Acceptance Criteria

- [ ] New Hypothesis property test `tests/test_check.py::test_code_span_problems_property`: over text built from words of letters and digits and well-formed code spans (content of letters, digits and inner spaces, not starting or ending with a space, holding no backtick), always separated by a space, `code_span_problems` returns nothing; and inserting one extra backtick anywhere outside a code span, or joining a word directly before a code span's opening backtick, makes it return at least one problem.
- [ ] New test `tests/test_check.py::test_warns_for_broken_code_spans` with the `store` fixture and subtests: each of the two example lines in the Description, used verbatim as a Description, gives exactly one warning naming the Description; a plural `s` straight after a code span, and an escaped backtick (backslash then backtick), give none.

## History

- 2026-12-04T22:19:59Z sunny-fawn-kestrel → planning
- 2026-12-04T22:20:14Z sunny-fawn-kestrel: changed description, acceptance criteria
- 2026-12-04T22:21:05Z sunny-fawn-kestrel planning → cold-read
- 2026-12-04T22:22:51Z sunny-fawn-kestrel: changed description, acceptance criteria
- 2026-12-04T22:22:51Z sunny-fawn-kestrel cold-read → planning
- 2026-12-04T22:22:54Z sunny-fawn-kestrel planning → todo
- 2026-12-04T22:22:59Z sunny-fawn-kestrel: renumbered from TASK-DPFRKQ
