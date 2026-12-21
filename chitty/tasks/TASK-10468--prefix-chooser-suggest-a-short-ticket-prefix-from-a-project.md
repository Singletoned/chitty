---
title: 'Prefix chooser: suggest a short ticket prefix from a project name'
status: done
labels:
  - epic:cross-project
priority: high
created: 2026-12-11
moved_from: TASK-PXYJXE
---

## Description

Every project uses the prefix `TASK`, so IDs mean nothing outside their repository. `chitty init` will suggest a project prefix such as `PLTH` (`TASK-10466`). This ticket provides the suggestion.

Add a pure function to `src/chitty/ids.py`:

`suggest_prefix(name: str, taken: frozenset[str], group: frozenset[str]) -> str`

- `name` is a project slug or title, such as `plinth` or `Circuitry.lol`.
- `taken` holds prefixes the result must not equal, as `[A-Z]+` strings from already validated config.
- `group` holds the names of related projects. The caller decides what the group is, and later callers may choose groups differently, so keep it a plain set of names.
- It returns a `[A-Z]+` prefix, the same for the same input. It is only a suggestion, so there is no blocklist.

The rule, agreed with the person on 2026-12-21:

- Words split at punctuation and camelCase; only ASCII letters count, so `x2` gives `X`.
- Candidates are the subsequences of those letters that keep the first letter: 3 and 4 letters, then 5, then 6 if all shorter ones are taken. A name with fewer than 3 letters gives all its letters (`cv` gives `CV`). When every candidate is taken, or the name has no letters, raise `IdError`; for the first, say to choose a prefix by hand.
- Prefer consonants near the front of each word and adjacent pairs, especially clusters such as `st`, `ch` and `str`. Avoid vowels and splitting digraphs such as `th`. Each later word counts for less.
- Avoid sharing two or more letters, after the first, in the same places as in a taken prefix that has the same first letter. Favour letters from words that set the name apart from names in `group` starting with the same word: beside `cde-apps` (`CDPP`), `cde-apps-tofu` gets something like `CDTF`, not `CDPS`.

Start from the four commits on branch `hotfix/prefix-chooser`, which implement this with the weights as module constants, then add what the criteria need.

Out of scope: non-ASCII names and digits (`TASK-10575`); wider tuning and 2-letter prefixes (`TASK-10576`); `chitty init` (`TASK-10466`).

## Acceptance Criteria

- [x] `tests/test_suggest_prefix.py::test_suggests_an_accepted_prefix`, once per name, with empty `taken` and `group`: `plinth` gives `PLTH`; `echonomicon` `ECHO`, `ECH` or `ECHN`; `strigil` `STRG`; `taidy` `TDY`; `circuitry` `CRCT` or `CIRC`; `shelfpath` `SHLF`; `injustice-league` `INLG`, `INJS` or `INJL`; `singletoned-com` `SNG` or `SNGL`; `mullion` `MLLN`.
- [x] `tests/test_suggest_prefix.py::test_uses_the_word_that_tells_related_names_apart`: with `group` `{"cde-apps", "cde-apps-tofu"}`, `cde-apps` gets prefix P (`taken` empty), then `cde-apps-tofu` with `taken` `{P}` gets a prefix with `T` after its first letter and at most one letter after the first in the same place as in P.
- [x] A Hypothesis property test in `tests/test_suggest_prefix.py` varies names of ASCII letters, digits, spaces, `-`, `_` and `.`, `group`, and `taken` (`[A-Z]+` entries, often drawn from the name's own candidates so each length runs out). The result is a candidate as defined above, is not in `taken`, and repeats on a second call. A 5 or 6 letter result means every shorter candidate is taken. `IdError` is raised exactly when the name has no letters or every candidate is taken.

## Plan

Cherry-pick the four prefix chooser commits, then add independent candidate-property coverage and adjust the implementation for any uncovered criterion; run formatting, checks and tests before review.

## Notes

### 2026-12-21T21:01:43Z vivid-ginger-otter

Reviewed: make check and make test passed (2282 tests). In a detached merge-base worktree, copied the new tests and injected a naive first-three-letters implementation; running the three criterion tests produced 10 failures, 1 pass.
1: pass - test_suggests_an_accepted_prefix passed for all nine names; naive implementation failed eight cases, including plinth returning PLI instead of PLTH.
2: pass - test_uses_the_word_that_tells_related_names_apart passed; naive implementation failed with CDE for both names, lacking T.
3: pass - test_suggestion_obeys_candidate_rules passed; naive implementation failed on exhausted AAA for AAAA and failed to raise IdError for an empty name.

## Summary

Cherry-picked the prefix chooser and added property coverage for candidate exhaustion, determinism and related-name separation. make check and make test pass (2282 tests).

## History

- 2026-12-11T23:12:21Z youthful-russet-wren → to-plan
- 2026-12-11T23:23:02Z youthful-russet-wren: renumbered from TASK-PXYJXE
- 2026-12-21T19:14:20Z friendly-violet-yellowhammer: changed notes
- 2026-12-21T20:01:38Z friendly-violet-yellowhammer to-plan → planning
- 2026-12-21T20:02:20Z friendly-violet-yellowhammer: replaced notes; changed labels, owner, description, acceptance criteria
- 2026-12-21T20:02:38Z friendly-violet-yellowhammer planning → cold-read
- 2026-12-21T20:03:05Z friendly-violet-yellowhammer: cold read
- 2026-12-21T20:03:06Z friendly-violet-yellowhammer cold-read → planning
- 2026-12-21T20:03:25Z friendly-violet-yellowhammer: changed description, acceptance criteria
- 2026-12-21T20:03:27Z friendly-violet-yellowhammer planning → cold-read
- 2026-12-21T20:04:08Z friendly-violet-yellowhammer: cold read
- 2026-12-21T20:04:09Z friendly-violet-yellowhammer cold-read → planning
- 2026-12-21T20:04:18Z friendly-violet-yellowhammer: changed description, acceptance criteria
- 2026-12-21T20:04:19Z friendly-violet-yellowhammer planning → cold-read
- 2026-12-21T20:04:42Z friendly-violet-yellowhammer: cold read
- 2026-12-21T20:04:43Z friendly-violet-yellowhammer cold-read → planning
- 2026-12-21T20:04:51Z friendly-violet-yellowhammer: changed description, acceptance criteria
- 2026-12-21T20:07:42Z friendly-violet-yellowhammer planning → cold-read
- 2026-12-21T20:09:06Z friendly-violet-yellowhammer: cold read
- 2026-12-21T20:09:06Z friendly-violet-yellowhammer cold-read → planning
- 2026-12-21T20:09:12Z friendly-violet-yellowhammer planning → todo
- 2026-12-21T20:42:10Z daring-coral-heron todo → doing
- 2026-12-21T20:45:27Z daring-coral-heron: ran work with agent_command
- 2026-12-21T20:45:44Z daring-coral-heron: wrote the plan
- 2026-12-21T20:50:45Z daring-coral-heron: changed summary
- 2026-12-21T20:53:43Z daring-coral-heron: changed owner
- 2026-12-21T20:53:43Z daring-coral-heron doing → review
- 2026-12-21T20:57:59Z vivid-ginger-otter: ran review with agent_command
- 2026-12-21T21:01:43Z vivid-ginger-otter: changed notes; ticked acceptance criteria
- 2026-12-21T21:01:43Z vivid-ginger-otter review → done
