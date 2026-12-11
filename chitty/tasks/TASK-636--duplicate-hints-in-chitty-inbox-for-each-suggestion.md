---
title: Duplicate hints in `chitty inbox` for each suggestion
status: done
labels:
  - epic:TASK-635
priority: high
created: 2026-11-23
---

## Description

Triaging pulled suggestions is mostly checking each one against existing tickets by hand (`TASK-635`: 7 of 20 were already done or ticketed). Show likely related tickets next to each suggestion.

Matching weights shared words by rarity across title and Description. On the 2026-12-11 inbox it found a relevant ticket for 4 of 6 suggestions; title overlap alone found 1.

Behaviour:
- `chitty inbox` with no `PROJECT` prints, under each waiting suggestion, one indented line per similar ticket: `  similar: <ID> (<status>) <title>`.
- `chitty inbox --json` and the MCP `inbox` tool (both read `list_waiting` in `src/chitty/inbox.py`) give each suggestion a `similar` list of `{"id", "status", "title"}` objects, empty when nothing matches. Read by `PROJECT` name or path, `list_waiting` has no repository, so the key is left out.
- `chitty inbox --pull` prints `similar:` lines under each `pulled <ID>` line, matching each new ticket against every ticket except the ones this pull created. `pull()` keeps its return value.
- Candidates: every ticket from `Repo.all_tasks()` in `src/chitty/store.py`, active and archived, any status; each candidate's text is its title plus its Description. A suggestion's text is its title plus description.

Internal surface, in `src/chitty/inbox.py`:
- `significant_words(text) -> frozenset[str]`: distinct tokens of `re.findall(r"[^\W_]+", text.lower())`, at least 3 characters, not in `STOP_WORDS` (start with: `the and for with from into that this not are was when its but all any each can does should add make use`).
- `similar_tickets(text, candidates) -> list[str]`: `candidates` is a sequence of `(id, text)` pairs with unique IDs. A word's weight is `log(1 + N / n)`: `N` candidates, `n` of them containing the word. A candidate's score is the sum of the weights of the significant words it shares with `text`. Return IDs with a positive score, highest first, ties in input order, at most `MAX_SIMILAR` (3).
- One helper, used by `list_waiting` and the pull path, that builds the `similar` list from a `Repo`, a text and IDs to exclude.

Out of scope: hints for `chitty inbox PROJECT`, the MCP `inbox` tool with `pull=true`, stemming, new options, the observations listing.

## Acceptance Criteria

- [x] Hypothesis property tests in `tests/test_inbox_similar.py`: for generated queries and candidate lists (unique IDs; empty lists and empty texts included), `similar_tickets` equals a straightforward reference implementation of the scoring above written in the test; and for texts built from generated ASCII words, changing case or the separators between those words (runs of spaces or punctuation) does not change the result. Fixed example: query `alpha beta gamma` with candidates `A: alpha` and `B` to `F`, each `beta gamma`, returns `A` first.
- [x] `tests/test_cli.py::test_inbox_shows_similar_tickets`: with an active ticket sharing two rare title words with a waiting suggestion, an archived `done` ticket matching it only through words in its Description, and one unrelated ticket, `chitty inbox` prints the full `  similar: <ID> (<status>) <title>` line for each of the first two and none for the third; `--json` gives the same two as `{"id", "status", "title"}` objects; `chitty inbox <name>` prints no `similar:` line and its `--json` has no `similar` key.
- [x] `tests/test_cli.py::test_inbox_pull_shows_similar_tickets`: pulling two suggestions with near-identical titles, both similar to an existing ticket, prints a `similar:` line naming the existing ticket under each `pulled <ID>` line, and none naming either new ticket.
- [x] `tests/test_mcp.py::test_inbox_similar`: the MCP `inbox` tool on a repository gives a waiting suggestion a `similar` list naming a matching ticket; given a project name instead, its suggestions have no `similar` key.

## Plan

Implement rarity-weighted matching in inbox, enrich repository waiting items and CLI pull output while excluding newly pulled IDs, and cover scoring and CLI/MCP behavior with property and integration tests.

## Notes

### 2026-12-11T10:42:39Z vivid-silver-otter

Before implementation, the new scoring tests failed to import the missing API and each CLI/MCP integration test failed on missing hints. After implementation, all pass; make check and make test passed (1895 tests).

### 2026-12-11T10:50:21Z kind-jade-yellowhammer

Reviewed: make check and make test passed (1895 tests).
1: pass - tests/test_inbox_similar.py passes; on merge base with test changes, pytest fails importing STOP_WORDS and similar_tickets.
2: pass - test_inbox_shows_similar_tickets passes; on merge base it fails on the missing similar line.
3: pass - test_inbox_pull_shows_similar_tickets passes; on merge base it fails on the missing similar line.
4: pass - test_inbox_similar passes; on merge base it fails with KeyError: similar.

## Summary

Added rarity-weighted similar-ticket hints to repository inbox listings and CLI pulls, including archived tickets and excluding tickets created by the current pull. Added property and CLI/MCP integration tests.

## History

- 2026-11-23T10:41:19Z witty-russet-gannet → backlog
- 2026-12-01T16:42:03Z sunny-bronze-yellowhammer backlog → to-plan
- 2026-12-02T23:19:19Z plan-loop: changed owner
- 2026-12-02T23:19:19Z plan-loop to-plan → planning
- 2026-12-02T23:19:43Z plan-loop: changed owner
- 2026-12-02T23:19:43Z plan-loop planning → to-plan
- 2026-12-03T07:40:29Z plan-loop: changed owner
- 2026-12-03T07:40:29Z plan-loop to-plan → planning
- 2026-12-03T07:41:48Z plan-loop: changed title, description, acceptance criteria
- 2026-12-03T07:41:48Z plan-loop planning → cold-read
- 2026-12-03T07:43:02Z plan-loop: changed description, acceptance criteria
- 2026-12-03T07:43:39Z plan-loop: changed description, acceptance criteria
- 2026-12-03T07:43:39Z plan-loop cold-read → to-approve
- 2026-12-03T10:42:20Z human: changed owner, notes
- 2026-12-03T10:42:20Z human to-approve → backlog
- 2026-12-07T22:20:41Z kind-ochre-toad: changed notes
- 2026-12-11T10:30:35Z youthful-russet-wren backlog → planning
- 2026-12-11T10:30:38Z youthful-russet-wren: replaced notes; changed priority, description
- 2026-12-11T10:30:40Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T10:30:50Z youthful-russet-wren: changed description
- 2026-12-11T10:30:53Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:31:17Z youthful-russet-wren: cold read
- 2026-12-11T10:31:20Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:31:37Z youthful-russet-wren: changed description, acceptance criteria
- 2026-12-11T10:31:39Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:32:01Z youthful-russet-wren: cold read
- 2026-12-11T10:32:04Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:32:15Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T10:32:18Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T10:32:20Z youthful-russet-wren planning → cold-read
- 2026-12-11T10:32:50Z youthful-russet-wren: cold read
- 2026-12-11T10:32:52Z youthful-russet-wren cold-read → planning
- 2026-12-11T10:33:01Z youthful-russet-wren: changed acceptance criteria
- 2026-12-11T10:33:05Z youthful-russet-wren: changed description
- 2026-12-11T10:33:05Z youthful-russet-wren planning → todo
- 2026-12-11T10:36:03Z vivid-silver-otter todo → doing
- 2026-12-11T10:38:09Z vivid-silver-otter: ran work with agent_command
- 2026-12-11T10:38:26Z vivid-silver-otter: wrote the plan
- 2026-12-11T10:42:39Z vivid-silver-otter: changed notes, summary
- 2026-12-11T10:44:39Z vivid-silver-otter: changed owner
- 2026-12-11T10:44:39Z vivid-silver-otter doing → review
- 2026-12-11T10:47:40Z kind-jade-yellowhammer: ran review with agent_command
- 2026-12-11T10:50:21Z kind-jade-yellowhammer: changed notes; ticked acceptance criteria
- 2026-12-11T10:50:21Z kind-jade-yellowhammer review → done
