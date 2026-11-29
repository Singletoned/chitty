---
title: Say why the queue is empty when `chitty next` finds no ticket
status: done
created: 2026-11-21
---

## Description

When `chitty next` or `chitty run` finds no selectable ticket, stderr shows only `no next ticket` (or `no next ticket for --mode ...`), hiding why tickets were skipped. Append a short summary to `NoNextTicket` when in-scope tickets are skipped.

### Scope

In `src/chitty/selection.py`:

- Add `status: str | None = None` to `DependencyFact`.
- Add `MAX_EMPTY_QUEUE_BLOCKERS = 5` and pure helper `empty_queue_summary(facts, *, modes=(), owner=None, order=STATUSES) -> str | None`.
- Inspect active in-scope tickets (`not fact.archived`, `fact.status in order`, and in `mode_statuses(modes)` when set) that `choose` skips. Classify each in `skip_reason` / `choose` order:
  - `conflict` (`fact.conflict is not None`);
  - when `fact.status in STATUS_RANK`: `running`, `human`, `untestable` (when `owner is None`), `owned` (when `owner is None` and `fact.owner is not None`);
  - `not owned by {owner}` (when `owner is not None and fact.owner != owner`, checked before dependencies to match lazy loading in `next_action` and cover non-`STATUS_RANK` orders such as `order=("error",)`);
  - when `fact.status == "todo"`: `broken dependency`, then `waiting`.
- Return `None` when no in-scope tickets are skipped.
- Otherwise return up to two lines joined by `\n`:
  - If `waiting > 0`: `{waiting} waiting: <blockers>`, counting direct unfinished dependencies (deduplicated per waiting ticket, normalised via `TaskId.parse`), ranked by `(-count, TaskId.parse(id))`, formatted as `{id} ({status}) blocks {count}` (or `{id} blocks {count}` if `status` is `None`), capped at `MAX_EMPTY_QUEUE_BLOCKERS` with `, and {extra} more` when truncated.
  - If any other count > 0: non-zero counts joined by `, ` in order (`running`, `human`, `untestable`, `owned`/`not owned by {owner}`, `broken dependency`, `conflict`) as `{count} {label}`.

In `src/chitty/store.py`:

- In `_selection_facts`, pass `status=None if complete else dependency.task.frontmatter.status` to `DependencyFact`.
- In `next_action`, append `\n{summary}` to `NoNextTicket` when `empty_queue_summary` returns a string. Callers (`chitty next`, `chitty next --json`, `chitty run`, `chitty run --loop`, MCP `next`) inherit it unchanged.

Update `tests/test_run_lock.py` (`TestRunLock.test_concurrent_reviewers_take_different_tickets`), where two locked `review` tickets now append `2 running`.

### Out of scope

- Transitive dependency chains (count direct unfinished `depends_on` entries only).
- Changing `chitty list`, exit code 3, stdout/`--json` on success, or `run_loop`.

## Acceptance Criteria

- [x] `tests.test_property_next.TestPropertyNext.test_empty_queue_summary_properties` uses Hypothesis over generated `TicketFacts` (sharing one `status` per normalised blocker ID, matching `_selection_facts`), `modes`, `order`, and `owner` to check that when `choose` returns `None`: `empty_queue_summary` is `None` iff no in-scope tickets exist; otherwise category counts sum to the skipped in-scope count, shuffling `facts` leaves output unchanged, and waiting blockers are deduplicated per ticket, ranked by descending count then `TaskId`, and capped at `MAX_EMPTY_QUEUE_BLOCKERS` with `, and {extra} more`.
- [x] `tests.test_next.TestNext.test_next_explains_empty_queue_on_stderr` checks `chitty next --mode work` and `chitty next --mode work --json` with waiting tickets across ranked unfinished blockers (with statuses), `human`, and `untestable` tickets: exit code 3, empty stdout, original first stderr line, then the `waiting:` and skip-count lines; a queue with no in-scope tickets still prints only `no next ticket`.
- [x] `tests.test_run_lock.TestRunLock.test_concurrent_reviewers_take_different_tickets` asserts that when all `review` tickets are locked, `chitty run --mode review` exits 3 with stderr ending in `no next ticket for --mode review` followed by `2 running`. Regression tests: `make check` passes.

## Plan

Strengthen the summary property with valid case-varied equivalent blocker references and Hypothesis-generated permutations; verify the focused test, format, and run the full check before review.

## Notes

The new CLI regression test failed before the fix: stderr contained only the original no-next-ticket line. It passes with the summary.

Review failed (tests): The property test does not exercise normalisation of different references to the same blocker or arbitrary shuffles.
1: fail - `test_empty_queue_summary_properties` generates only `TASK-{n:03d}` references, so duplicate blockers always have identical spelling; it compares only the reversed facts, not a generated shuffle. Generate equivalent valid spellings of blocker IDs and shuffled permutations, and check deduplication and output invariance. With the test applied to the merge base, pytest fails collection because `MAX_EMPTY_QUEUE_BLOCKERS` is absent.
2: pass - `test_next_explains_empty_queue_on_stderr` fails on the merge base with only the original stderr line and passes with the change; existing `test_next_output_and_empty_queue` checks the no-in-scope message.
3: pass - `make check` passed, including the concurrent reviewer regression (1466 passed, 820 subtests passed).

Decided: blocker spelling variants use uppercase and lowercase prefixes without numeric zero padding, because TaskId.parse accepts case variants but rejects zero-padded numeric IDs.

Reviewed: The previous normalization and permutation findings are resolved.
1: pass - `make check` passes the generated summary property; on the merge base with branch tests and `PYTHONPATH` pointing to the base, pytest collection fails because `MAX_EMPTY_QUEUE_BLOCKERS` is absent.
2: pass - `make check` passes the CLI and empty-scope tests; on the merge base the new CLI test fails because stderr contains only the original line.
3: pass - `make check` passes, including the concurrent reviewer regression (1466 passed, 820 subtests passed).

## Summary

Empty selection reports ranked direct blockers and skip counts. The property test now generates case-varied equivalent blocker references and arbitrary permutations; CLI and lock regressions pass. make check passed.

## History

- 2026-11-21T07:57:52Z nimble-umber-gannet → backlog
- 2026-11-21T07:57:53Z nimble-umber-gannet: changed notes
- 2026-11-29T09:25:16Z zesty-teal-gannet backlog → planning
- 2026-11-29T09:26:33Z zesty-teal-gannet: replaced notes; changed description, acceptance criteria
- 2026-11-29T09:26:33Z zesty-teal-gannet planning → cold-read
- 2026-11-29T09:27:34Z zesty-teal-gannet: changed description, acceptance criteria
- 2026-11-29T09:30:09Z zesty-teal-gannet: changed description, acceptance criteria
- 2026-11-29T09:30:09Z zesty-teal-gannet cold-read → planning
- 2026-11-29T09:30:32Z zesty-teal-gannet planning → cold-read
- 2026-11-29T09:33:30Z zesty-teal-gannet cold-read → planning
- 2026-11-29T09:33:58Z zesty-teal-gannet planning → todo
- 2026-11-29T11:39:27Z nimble-ochre-yellowhammer todo → doing
- 2026-11-29T11:41:48Z nimble-ochre-yellowhammer: wrote the plan
- 2026-11-29T12:01:42Z nimble-ochre-yellowhammer: changed notes, summary
- 2026-11-29T12:05:09Z nimble-ochre-yellowhammer doing → review
- 2026-11-29T12:17:37Z jolly-hazel-crane: changed acceptance criteria, notes
- 2026-11-29T12:17:37Z jolly-hazel-crane review → doing
- 2026-11-29T12:23:17Z daring-yellow-badger: wrote the plan
- 2026-11-29T12:28:39Z daring-yellow-badger: changed notes, summary
- 2026-11-29T12:35:15Z daring-yellow-badger doing → review
- 2026-11-29T12:49:02Z calm-umber-crane: changed notes; ticked acceptance criteria
- 2026-11-29T12:49:02Z calm-umber-crane review → done
