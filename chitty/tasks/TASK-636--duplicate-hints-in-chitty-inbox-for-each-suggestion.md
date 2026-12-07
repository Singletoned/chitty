---
title: Duplicate hints in `chitty inbox` for each suggestion
status: backlog
labels:
  - epic:TASK-635
created: 2026-11-23
---

## Description

Triaging pulled suggestions is mostly checking each one against existing tickets by hand (TASK-635: 7 of 20 were already done or ticketed). Show likely duplicates next to each suggestion so the triager does not have to search.

Behaviour:

- `chitty inbox` with no `PROJECT` prints, under each waiting suggestion, one indented line per similar ticket: `  similar: <ID> (<status>) <title>`.
- `chitty inbox --json` and the MCP `inbox` tool (both read `list_waiting` in `src/chitty/inbox.py`) give each suggestion a `similar` list of `{"id", "status", "title"}` objects (status as in `chitty list --json`), empty when nothing matches. When the inbox is read by `PROJECT` name or path, `list_waiting` has no repository, so the `similar` key is left out rather than given as a misleading `[]`.
- `chitty inbox --pull` prints `similar:` lines under each `pulled <ID>` line. `pull()` keeps its return value; the CLI reads each new ticket's title and compares it with every ticket except the ones created by this pull.
- Candidates are every ticket from `Repo.all_tasks()` in `src/chitty/store.py`: active and archived, any status.

Internal surface, all in `src/chitty/inbox.py`:

- `significant_words(title) -> frozenset[str]`: the distinct tokens of `re.findall(r"[^\W_]+", title.lower())` that are at least 3 characters long and not in `STOP_WORDS`. Start `STOP_WORDS` as: `the and for with from into that this not are was when its but all any each can does should add make use`.
- `similar_titles(title, candidates) -> list[str]`: `candidates` is a sequence of `(id, title)` pairs. A candidate matches when the two titles share at least `MIN_SHARED_WORDS` (2) significant words. Return matching IDs, most shared words first, ties in input order, at most `MAX_SIMILAR` (3).
- One helper that both `list_waiting` and the CLI pull path call to build the `{"id", "status", "title"}` list from a `Repo`, a title and IDs to exclude.

Keep `STOP_WORDS`, `MIN_SHARED_WORDS` and `MAX_SIMILAR` as module constants.

Out of scope: hints for `chitty inbox PROJECT`, the MCP `inbox` tool with `pull=true`, fuzzy or stemmed matching, new options, and the observations listing.

## Acceptance Criteria

- [ ] Property tests in `tests/test_inbox_similar.py` (Hypothesis) call `similar_titles` with generated titles and show: with one candidate, matching is symmetric (`b` matches `a` exactly when `a` matches `b`); the result never exceeds `MAX_SIMILAR`, only contains candidate IDs; for ASCII titles, upper-casing either title or putting spaces or punctuation between its words, does not change the result; with one candidate of the same title, it matches exactly when `significant_words(title)` has at least `MIN_SHARED_WORDS` words; and titles made only of stop words and words under 3 characters never match.
- [ ] `tests/test_cli.py::test_inbox_shows_similar_tickets`: in a repository with an active ticket and an archived `done` ticket (reach `done` through `review`, as other tests in `tests/test_cli.py` do, then `chitty archive`) that each share two significant title words with a waiting suggestion, and one unrelated ticket, `chitty inbox` prints a `similar:` line for each of the two and none for the unrelated ticket; `chitty inbox --json` lists the same two IDs in the suggestion's `similar`; `chitty inbox <name>` prints no `similar:` line and its `--json` has no `similar` key.
- [ ] `tests/test_cli.py::test_inbox_pull_shows_similar_tickets`: pulling two suggestions with near-identical titles, both similar to an existing ticket, prints a `similar:` line naming the existing ticket under each `pulled <ID>` line, and no `similar:` line naming either new ticket.

## Notes

### 2026-12-03T10:42:20Z human

Sent back to backlog from planning. Planner's summary:

`chitty inbox` will show up to three existing tickets with similar titles under each waiting suggestion, so a triager can spot duplicates without searching. The same hints go in `--json`, in the MCP `inbox` tool, and under each `pulled <ID>` line from `--pull`. Two titles count as similar when they share at least two significant words (lower-cased, 3 or more characters, not stop words). Candidates are all tickets, active and archived, of any status. `Repo.all_tasks()` loads them in about 0.7 s here, so the listing stays quick.

### 2026-12-07T22:20:41Z kind-ochre-toad

Example from TASK-10418 (taidy, 2026-12-04): one pull brought 7 suggestions, 4 distinct; four reports of one taplo panic shared the words `taplo`, `panic` and `comment`. In chitty on 2026-12-07, 47 pulled suggestions held about 25 distinct issues.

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
