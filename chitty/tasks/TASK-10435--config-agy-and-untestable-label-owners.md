---
title: 'Config: agy and `untestable` label owners'
status: done
labels:
  - epic:owner-labels

depends_on:
  - TASK-10437
  - TASK-10387
created: 2026-12-07
moved_from: TASK-ME2CKD
---

## Description

Once label owners (`TASK-10437`) and agent owners (`TASK-10387`) have landed and a release with them is installed, set this repository's config so `untestable` tickets are written by agy and reviewed by the person. Ticket branches never edit `chitty.toml`, so the person does this in the main checkout.

- Add an `agy` entry to `[agent_commands]` (and to `[join_commands]` for `chitty join`), in `chitty.toml` or the machine config.
- Add `[label_owners.untestable]` with `work = "agy"` and `review = "human"`.
- Set owner `agy` on any `untestable` ticket already in `todo` or `doing` (the rule only acts when a ticket changes status).
- Check: `chitty next` names an `untestable` `todo` ticket and `chitty run` runs it with agy.

## Notes

### 2026-12-11T23:32:31Z human

Reviewed: Yes, definitely

## Summary

agy is configured in `chitty.toml` as an agent and join command; `[label_owners.untestable]` gives work to agy and review to the person. `chitty run` ran TASK-595 with `agent_commands.agy`, and the rule moved it to the person for review.

## History

- 2026-12-07T21:38:12Z plucky-ebony-falcon → todo
- 2026-12-07T21:41:18Z plucky-ebony-falcon: renumbered from TASK-ME2CKD
- 2026-12-07T21:55:01Z plucky-ebony-falcon: changed description
- 2026-12-11T23:26:27Z brisk-ochre-falcon: changed owner, summary
- 2026-12-11T23:26:27Z brisk-ochre-falcon todo → review
- 2026-12-11T23:32:31Z human: changed notes
- 2026-12-11T23:32:31Z human review → done
