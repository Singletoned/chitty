---
title: 'Prefix chooser: unicode, emoji and digits in names'
status: planning
labels:
  - epic:cross-project
depends_on:
  - TASK-10468
created: 2026-12-21
moved_from: TASK-DQRV34
---

## Description

The prefix chooser, `suggest_prefix(name, taken, group)` in `src/chitty/ids.py` (`TASK-10468`), only reads ASCII letters. Splitting names into words drops everything else, so:

- digits vanish: `x2` gives `X` (accepted by the person on 2026-12-21 for that name, but `web3`, `k8s` or `2048-game` may need digits);
- accented letters split or vanish: `café-app`, `Ångström`;
- names with no ASCII letters raise `IdError`: `日本語`, `🦀-tools`, `42`.

Work out with the person what each of these should give, then make it so. Questions to settle:

- Should digits be allowed in prefixes? The ID pattern (`ID_RE`, `PREFIX_RE` in `src/chitty/ids.py`) is `[A-Z]+`, so allowing them changes every ID parser, not just this function.
- Transliterate accented letters (`é` to `E`) or drop them?
- What to suggest when nothing usable is left: raise as now, so `chitty init` shows no default (`TASK-10466`), or fall back to something?
- Emoji and other symbols: treat as word breaks, or ignore?

Untrusted text, so a property test fits: for any Unicode name, it returns a `[A-Z]+` prefix or raises `IdError` with a clear message, and never crashes.

## History

- 2026-12-21T20:01:57Z friendly-violet-yellowhammer → to-plan
- 2026-12-21T20:09:14Z friendly-violet-yellowhammer: renumbered from TASK-DQRV34
- 2026-12-21T22:56:08Z plan-loop to-plan → planning
