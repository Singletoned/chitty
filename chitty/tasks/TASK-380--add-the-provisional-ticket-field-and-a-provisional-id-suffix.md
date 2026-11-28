---
title: Add the `provisional` ticket field and a provisional ID suffix
status: done
labels:
  - epic:TASK-376
created: 2026-11-18
---

## Description

Under the new ticket state model (`docs/plan/ticket-state.md`, "Planning decisions"; on branch `plan/ticket-state` until it lands on `main`), only `main` hands out sequential ticket numbers. A ticket created anywhere else (a follow-up found on a ticket branch, possibly in a container that cannot see other branches) gets a provisional ID that cannot clash and is visibly marked for renumbering, apart from its ID. `TASK-381` renumbers them on `main` later; that is cosmetic, so provisional IDs must work everywhere until then.

This ticket adds only the two building blocks, with no caller: the marker field and the ID suffix. `TASK-389` uses them.

Decisions:

- Pure function `provisional_suffix(draw: Callable[[int], int]) -> str` in `src/chitty/ids.py`, where `draw(n)` returns an index below `n`. Module constants `PROVISIONAL_LETTERS = "ABCDEFGHJKMNPQRSTVWXYZ"`, `PROVISIONAL_DIGITS = "23456789"` and `PROVISIONAL_LENGTH = 6`. The first character is drawn from the letters, the other five from `PROVISIONAL_LETTERS + PROVISIONAL_DIGITS` (index 0 is `A`, the last index is `9`), so it always contains a letter with no retry loop. `TaskId.parse(f"{prefix}-{suffix}").number == suffix`, a `str`, never an `int`. `ids.ID_RE` already accepts such suffixes; do not change it.
- New optional frontmatter field `provisional` in `Frontmatter` (`src/chitty/model.py`), typed `Literal[True] | None`. It is written `provisional: true`, after `moved_from`, and absent when `None`. The YAML loader (`_StringLoader`) reads every scalar as a string, and `Literal[True]` alone rejects the string `"true"`, so add a `field_validator("provisional", mode="before")` that maps exactly the string `true` to `True`, passes Python `True` through (as `with_field` supplies it), and passes every other value on unchanged, so `yes`, `on`, `True`, `false`, `1` and an empty value fail with Pydantic's value error naming `provisional`. A quoted `"true"` loads the same as `true` and is accepted. Add the key to `FIELD_ORDER` and `bool` to `FieldValue`, and give `_render_field` (and its type annotation) an explicit branch writing `true` (`render_scalar` takes only strings). `with_field("provisional", value)` accepts only `True` or `None` and raises `TaskError` for anything else, including `False`. Text `show` (`_format` in `src/chitty/cli.py`, which today prints Python `True`) prints `provisional: true`, and no line when absent. Together, so `with_field("provisional", True)` writes it and `with_field("provisional", None)` removes it. `show --json` includes `"provisional": true` or `null`, like other optional fields.
- `chitty check` does not validate the field against the ID form.
- Add its row to the table in `docs/plan/task-file.md`, and `"provisional": True` to the `sample()` fields in `tests/test_formatters.py`, so the formatter round trips cover it.

Tests: Hypothesis properties in a new `tests/test_property_provisional.py`: for `provisional_suffix`, generate `draw` from `st.randoms()` (`lambda n: rng.randrange(n)`) and prefixes matching `[A-Z]+`; for the field, generate tickets with `st.builds` over a base ticket as `tests/test_property_sections.py` does, with `provisional` `True` or absent, and check parse, render and `with_field` round trips; the `True` case is the one that must fail before the change. For the parser, generate any text `s` other than `true` with `st.text()` and write `provisional: <json.dumps(s)>`. Create both first raising `NotImplementedError`: `provisional_suffix`, and the field declared on `Frontmatter` with its before-validator raising, so the tests fail on behaviour rather than on `unknown frontmatter key`. The suffix test builds `f"{prefix}-{suffix}"` itself; `provisional_suffix` takes no prefix.

## Acceptance Criteria

- [ ] The `provisional_suffix` property passes: for generated draws and prefixes the suffix has `PROVISIONAL_LENGTH` characters, a first character from `PROVISIONAL_LETTERS`, only letters and digits from the two constants, and `TaskId.parse` gives it back as a `str`; and it uses the draws: `draw` always returning `0` gives `AAAAAA`, always returning `n - 1` gives `Z99999`; it fails against a `NotImplementedError` stub
- [ ] For generated tickets, rendering then parsing keeps `provisional` (`true` or absent), `with_field("provisional", None)` removes the line, `with_field("provisional", False)` raises `TaskError`, `Task.as_dict` has `"provisional": true` or `null`, and text `chitty show` prints `provisional: true` or no such line; the `True` case fails before the change
- [ ] Parser property: for any generated text other than `true`, a ticket file with `provisional: <json.dumps(text)>` fails with `TaskError` naming `provisional` and never with `unknown frontmatter key` or another exception; the examples `yes`, `on`, `True`, `false` and `1` are among those tested; `provisional: true` parses
- [ ] `tests/test_formatters.py` round trips a `sample()` ticket with `"provisional": True` through prettier and mdformat (today `sample()` raises `TaskError` for it); `docs/plan/task-file.md` has a `provisional` row giving type `true`, not required, and that it marks a provisional ID for renumbering; `make check` passes

## Plan

Close review findings: enforce provisional values by identity, add property coverage for generated ticket round-trips/removal/serialization/show output, and tighten parser rejection cases. Run tests before fixes to capture regression failures, then make check and commit.

## Notes

Review failed (tests): Add the missing specified coverage and fix the newly discovered strict-value defect. No earlier review findings exist.
1: pass - make check printed OK for 634 tests; monkeypatching provisional_suffix to raise NotImplementedError made test_suffix_round_trips print FAILED (errors=1), and boundary draws are asserted.
2: fail - Newly discovered: running new_task(...).with_field("provisional", 1) and with 1.0 printed True for both, although only True or None are allowed; use identity checks and test other values. The property does not exercise text chitty show, assert removal of the rendered line, or build generated tickets with st.builds as requested. Its True-case failure against the specified Frontmatter validator stub is not demonstrated: replacing with_field with a stub produced FAILED on the absent case instead. Add the specified regression evidence and exercise both show outputs.
3: fail - test_only_true_is_accepted uses arbitrary text but does not explicitly include yes, on, True, false and 1, and only checks that the error contains provisional, so an unknown frontmatter key error naming provisional would incorrectly pass. Add explicit examples and reject that error; make check otherwise printed OK.
4: pass - make check printed OK for 634 tests including formatter round trips; tests/test_formatters.py includes provisional True and docs/plan/task-file.md documents the optional true marker for renumbering.

Reviewed: Previous findings are resolved; make check printed OK for 635 tests, with ruff and pyright passing.
1: pass - test_suffix_round_trips and test_suffix_uses_boundary_draws passed in make check; the previous review recorded FAILED (errors=1) with the suffix stub.
2: pass - test_field_round_trips passed in make check, covering generated marker states, removal, dictionary and text output, and strict mutation. Replacing the Frontmatter validator in memory with a NotImplementedError stub printed FAILED (errors=1), with the falsifying example provisional=True.
3: pass - test_only_true_is_accepted, test_yaml_boolean_lookalikes_are_rejected and test_true_parses passed in make check; the property checks the error names provisional and excludes unknown-key errors.
4: pass - make check printed OK for 635 tests including formatter round trips; tests/test_formatters.py supplies provisional True and docs/plan/task-file.md documents the optional renumbering marker.

## Summary

Closed review findings: provisional mutation now accepts only exact True or None, and property coverage checks generated ticket round-trips, rendered line removal, text show formatting, and invalid values including false-like inputs. Parser properties reject arbitrary non-true text and explicitly cover yes/on/True/false/1 without unknown-key errors. Verification: make check passes (635 tests; ruff and pyright clean). Commit 807c67a8 (Task: TASK-380). Prior review note records suffix stub failure evidence and boundary draws; formatter/docs coverage remains passing.

## History

- 2026-11-18T16:20:07Z lively-quartz-crane → backlog
- 2026-11-18T16:22:50Z lively-quartz-crane: changed labels, description, acceptance criteria
- 2026-11-18T16:22:50Z lively-quartz-crane backlog → planning
- 2026-11-18T16:23:29Z lively-quartz-crane planning → cold-read
- 2026-11-18T16:27:46Z lively-quartz-crane: changed title, labels, description, acceptance criteria
- 2026-11-18T16:27:46Z lively-quartz-crane cold-read → planning
- 2026-11-18T16:27:48Z lively-quartz-crane: changed acceptance criteria
- 2026-11-18T16:29:21Z lively-quartz-crane planning → cold-read
- 2026-11-18T16:31:16Z lively-quartz-crane: changed description, acceptance criteria
- 2026-11-18T16:31:16Z lively-quartz-crane cold-read → planning
- 2026-11-18T16:31:31Z lively-quartz-crane planning → cold-read
- 2026-11-18T16:33:05Z lively-quartz-crane: changed description, acceptance criteria
- 2026-11-18T16:33:05Z lively-quartz-crane cold-read → planning
- 2026-11-18T16:33:07Z lively-quartz-crane planning → todo
- 2026-11-18T20:06:44Z honest-pearl-wren todo → doing
- 2026-11-18T20:07:41Z honest-pearl-wren: wrote the plan
- 2026-11-18T20:09:42Z honest-pearl-wren: changed summary
- 2026-11-18T20:09:42Z honest-pearl-wren doing → review
- 2026-11-18T20:12:29Z jolly-jade-eel: changed acceptance criteria, notes
- 2026-11-18T20:12:29Z jolly-jade-eel review → doing
- 2026-11-18T20:17:09Z nimble-violet-yellowhammer: wrote the plan
- 2026-11-18T20:20:52Z nimble-violet-yellowhammer: changed summary
- 2026-11-18T20:20:55Z nimble-violet-yellowhammer doing → review
- 2026-11-18T20:24:13Z daring-violet-adder: changed notes
- 2026-11-18T20:24:13Z daring-violet-adder review → done
