---
title: 'Prefix chooser: suggest a short ticket prefix from a project name'
status: planning
labels:
  - epic:cross-project
  - owner:human
priority: high
created: 2026-12-11
moved_from: TASK-PXYJXE
---

## Description

Every project uses the prefix `TASK`, so IDs mean nothing outside their repository. Cross-project dependencies and a later cross-project view need project prefixes such as `PLTH-812` and `ECHO-457`. `chitty init` will suggest one (the next ticket in `epic:cross-project`); this ticket provides the suggestion.

Wanted: a pure function in `src/chitty/ids.py`, `suggest_prefix(name: str, taken: frozenset[str]) -> str`. It returns a short prefix matching `[A-Z]+` that is not in `taken`, and the same output for the same input. `name` is a project slug or title, such as `plinth`, `circuitry-lol` or `Circuitry.lol`.

The person is exploring the rule (with Jev). Starting idea: choose a subsequence of the name. With the first letter fixed, a 6-letter word has C(5,2)+C(5,3) = 20 candidates of length 3–4; generate them all and score each:

- It must start with the first letter.
- Prefer consonants to vowels.
- Give a bonus for keeping the last letter or final cluster.
- Give a bonus for syllable onsets and word or camelCase boundaries.
- Penalise splitting digraphs (th, ch, sh, ph, ck, ng).
- Reject collisions with existing keys, and keep a blocklist for bad surface readings.

Open: what to do when every candidate is taken or blocked (longer candidates, or raise `ChittyError`).

## Notes

### 2026-12-21T19:14:20Z friendly-violet-yellowhammer

Prototype on branch `hotfix/prefix-chooser` (worktree `.worktrees/hotfix-prefix-chooser`), not landed: `suggest_prefix(name, taken, group)` in `src/chitty/ids.py`, tests in `tests/test_suggest_prefix.py`. Scoring favours consonants near the front of each word, adjacent pairs and clusters (`st`, `ch`, `str`), halves each later word, and penalises vowels and split digraphs. Within a group, a candidate loses points for sharing two or more same-position letters with a taken prefix, and words that set a name apart from related names (same first word) get a bonus, so `cde-apps-tofu` gets `CDTF` beside `cde-apps` `CDPP`.

Decided with the person (2026-12-21):
- Prefixes must be distinct within a group. For `chitty init`, a project's group is the other repositories in the folder it sits in (for example everything in `~/src/efficio`). Good enough for now.
- Order: existing prefixes stay put and only the new project adapts. Shorter names usually register first, and longer names have extra words to tell them apart, so order needs no handling.
- Accepted prefixes, now a test: plinth PLTH; echonomicon ECHO/ECH/ECHN; strigil STRG; taidy TDY; circuitry CRCT/CIRC; shelfpath SHLF (SP also liked, but prefixes are 3+ letters); injustice-league INLG/INJS/INJL; singletoned-com SNG/SNGL; mullion MLLN.

## History

- 2026-12-11T23:12:21Z youthful-russet-wren → to-plan
- 2026-12-11T23:23:02Z youthful-russet-wren: renumbered from TASK-PXYJXE
- 2026-12-21T19:14:20Z friendly-violet-yellowhammer: changed notes
- 2026-12-21T20:01:38Z friendly-violet-yellowhammer to-plan → planning
