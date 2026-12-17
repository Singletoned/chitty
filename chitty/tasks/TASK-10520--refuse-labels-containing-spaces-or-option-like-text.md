---
title: Refuse labels containing spaces or option-like text
status: done
labels:
  - bug
priority: medium
created: 2026-12-16
moved_from: TASK-RMT953
---

## Description

A shell script in another project passed an unsplit variable to `chitty add`, so `-l` received `' epic:s3-episode-storage -s planning -p medium'` as one label. Chitty stored it: five tickets got that label, stayed `todo` instead of `planning`, and had no priority. Each one needed a manual edit to repair. Nobody means to create a label like that, so Chitty should refuse it with a clear error.

Every label a person or agent types goes through `parse_label` in `src/chitty/model.py`: `add`, `edit --add-label`/`--rm-label` and `list -l`, on the command line and over MCP. Its existing prefix errors stay. After it converts `+`, `#` and `@` short forms, also check the stored form:

- An owner label starts with `owner:`; its name is the text after that. Refuse it when the name starts with `-` or whitespace. Inner spaces stay allowed: archived tickets in other projects store `owner:Ed Singleton`.
- Any other label is a keyword label. Refuse it when it starts with `-` or contains whitespace anywhere.

The error includes `repr` of the input, like the existing `invalid label` error, and is raised before anything is written.

Out of scope: checking labels already stored in ticket files (`Frontmatter` validation and `chitty check`). Changing that would make existing tickets fail to read.

## Acceptance Criteria

- [x] Property test in `tests/test_label_syntax.py` (Hypothesis): over label inputs in every short form that `model.parse_label` accepts today, it now raises `ChittyError` with `repr` of the input in the message when the rules above refuse the stored form, and otherwise returns the same result as today. Update existing tests in the file that expect refused inputs to succeed.
- [x] CLI test in `tests/test_label_syntax.py`: `chitty add` with `-l ' epic:x -s planning -p medium'` exits 1 and creates no ticket, and `chitty edit <ID> --add-label 'a b'` exits 1 and leaves the ticket file unchanged. Both outputs name the refused label.
- [x] Regression test in `tests/test_label_syntax.py`: `chitty add -l '@Ed Singleton'` still succeeds and stores `owner:Ed Singleton`.

## Plan

After the short-form conversion in `model.parse_label`, check the stored form: `owner:` labels refuse a name starting with `-` or whitespace (`str.isspace`); other labels refuse a leading `-` or any whitespace. Raise `TaskError` with `repr` of the input. Tests in `tests/test_label_syntax.py`: rewrite `test_parse_label` to compute the expected refusal itself over every short form and plain input; keep `label_inputs` to valid labels; add the CLI refusal test and the `@Ed Singleton` regression test.

## Notes

### 2026-12-17T22:04:42Z able-silver-gannet

Without the fix, `test_parse_label` failed (DID NOT RAISE) and `test_refuses_option_like_labels_cli` failed; `test_owner_label_with_inner_space_cli` passed (regression test). Decided: "whitespace" means `str.isspace`, so `\x0b`, `\x85`, `\u2028` and `\u2029` are refused in keyword labels -> because a label must be one shell word. Decided: `tests/test_model.py::test_rendered_frontmatter_matches_safe_loader` and `tests/test_filter_tokens.py::test_classifier_matches_options` drew labels the rule now refuses -> restricted their strategies to valid labels and moved the odd whitespace characters in the round-trip examples into the owner name, which still allows inner whitespace.

### 2026-12-17T22:21:13Z able-silver-gannet

Without the fix, `test_parse_label` failed (DID NOT RAISE) and `test_refuses_option_like_labels_cli` failed; `test_owner_label_with_inner_space_cli` passed (regression test). Decided: "whitespace" means `str.isspace`, so `\x0b`, `\x85`, `\u2028` and `\u2029` are refused in keyword labels -> because a label must be one shell word. Decided: `parse_owner` (`--owner @name`) keeps only the short-form prefix checks -> because `--owner` is not a label input and `--owner -x` without `@` was already accepted; refusing only the `@` form would be inconsistent. Decided: property tests in `test_model.py`, `test_filter_tokens.py`, `test_formatters.py` and `test_label_display.py` drew labels the rule now refuses -> restricted their label strategies to valid labels; odd whitespace and YAML-awkward `: `/`- ` values still ride in titles and owner names. Thorough-profile failures for owner/label `+` in `test_model.py` and `test_owner_label.py` predate this change (`chitty edit --owner +` fails on `main`); sent as a suggestion.

### 2026-12-17T22:40:50Z quick-white-dormouse

Reviewed: make check and make test passed (2086 tests, 767 subtests).
1: pass - test_parse_label passed; on the merge base with the branch test applied, pytest failed with DID NOT RAISE for name='-'.
2: pass - test_refuses_option_like_labels_cli passed; on the merge base it failed because add exited 0, and separately isolating the edit assertion failed because edit exited 0.
3: pass - test_owner_label_with_inner_space_cli passed in make test.

## Summary

`model.parse_label` now refuses, after short-form conversion, an `owner:` name starting with `-` or whitespace, and any other label starting with `-` or holding whitespace (`str.isspace`); the error carries `repr` of the input and is raised before anything is written, so `add`, `edit --add-label/--rm-label` and `list -l` on CLI and MCP all refuse. `parse_owner` keeps only the prefix checks (shared `_expand_short_form`). Tests in `tests/test_label_syntax.py`: `test_parse_label` (property, expected refusal computed independently), `test_refuses_option_like_labels_cli`, `test_owner_label_with_inner_space_cli`. Four other test files' label strategies now draw only valid labels.

## History

- 2026-12-16T20:54:53Z golden-white-urchin → backlog
- 2026-12-16T20:54:55Z golden-white-urchin: changed notes
- 2026-12-16T20:59:02Z golden-white-urchin: changed labels, priority
- 2026-12-16T20:59:02Z golden-white-urchin backlog → to-plan
- 2026-12-16T20:59:58Z golden-white-urchin: renumbered from TASK-RMT953
- 2026-12-17T11:18:57Z plan-loop: changed owner
- 2026-12-17T11:18:57Z plan-loop to-plan → planning
- 2026-12-17T11:19:54Z plan-loop: replaced notes; changed description, acceptance criteria
- 2026-12-17T11:19:59Z plan-loop planning → cold-read
- 2026-12-17T11:20:19Z plan-loop: cold read
- 2026-12-17T11:20:20Z plan-loop cold-read → planning
- 2026-12-17T11:20:32Z plan-loop: changed description, acceptance criteria
- 2026-12-17T11:20:33Z plan-loop planning → cold-read
- 2026-12-17T11:21:02Z plan-loop: cold read
- 2026-12-17T11:21:03Z plan-loop cold-read → planning
- 2026-12-17T11:21:14Z plan-loop: changed description, acceptance criteria
- 2026-12-17T11:21:15Z plan-loop planning → cold-read
- 2026-12-17T11:21:34Z plan-loop: cold read
- 2026-12-17T11:21:35Z plan-loop cold-read → planning
- 2026-12-17T11:21:38Z plan-loop planning → to-approve
- 2026-12-17T11:21:54Z plan-loop: changed owner
- 2026-12-17T17:31:42Z human to-approve → todo
- 2026-12-17T21:40:21Z able-silver-gannet: changed owner
- 2026-12-17T21:40:21Z able-silver-gannet todo → doing
- 2026-12-17T21:54:03Z able-silver-gannet: wrote the plan
- 2026-12-17T22:04:42Z able-silver-gannet: changed notes
- 2026-12-17T22:21:13Z able-silver-gannet: changed notes
- 2026-12-17T22:27:34Z able-silver-gannet: changed owner, summary
- 2026-12-17T22:27:34Z able-silver-gannet doing → review
- 2026-12-17T22:36:57Z quick-white-dormouse: ran review with agent_command
- 2026-12-17T22:40:50Z quick-white-dormouse: changed notes; ticked acceptance criteria
- 2026-12-17T22:40:50Z quick-white-dormouse review → done
