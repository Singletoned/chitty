---
title: 'Label owners: set owner by label and status'
status: todo
labels:
  - epic:owner-labels
  - needs-minor
created: 2026-12-07
moved_from: TASK-SK36M7
---

## Description

The planner marks a ticket with a label such as `untestable`. Each repository should decide in config, not in code, who acts on such a ticket at each step: for example agy does the work and the person reviews it. Add an optional `chitty.toml` table:

```toml
[label_owners.untestable]
work = "agy"      # entering todo or doing
review = "human"
```

- `src/chitty/config.py`: parse `[label_owners]` from the repo `chitty.toml` only (no machine-config merge). Keys are labels; each value maps a step to an owner. The only steps are `work` (the ticket enters `todo` or `doing`) and `review` (it enters `review`). After `[agent_commands]` is merged (next to the check near line 513), refuse any other step name, or an owner that is neither `human` nor an `[agent_commands]` name.
- Add a pure function `label_owner(labels, status, label_owners) -> str | None` in `src/chitty/model.py`: the owner configured by the ticket's labels for the step that status belongs to, or `None` (also for statuses outside both steps). Two labels giving the same owner is fine; two giving different owners raise an error naming both labels.
- `src/chitty/store.py`, in `_edit_stored` just before `check_edit` (line 1613): when the edit changes the status and `edit.owner is None`, set `edit.owner` to `label_owner(...)` if it is not `None`. This runs before `check_edit`, so it wins over the owner clearing on entering `review` and on unblocking (lines 2358-2364); an explicit owner, including `--owner ""`, still wins over the rule. Escalations set owner `human` explicitly and are unaffected. The direct write at `store.py:3068` is out of scope.
- Document the table in `docs/plan/config.md`.

Out of scope: running a ticket with the agent its owner names (`TASK-10387`), setting this repository's config (a separate `human` ticket), and how labels are written or shown.

## Acceptance Criteria

- [ ] A Hypothesis property test in `tests/test_label_owners.py` calling `label_owner` directly: for any `[label_owners]` table, set of labels and status, it returns the owner when every label with an entry for that status's step agrees, `None` when none has one or the status is in no step, and raises naming both labels when two disagree; `todo` and `doing` always give the same result.
- [ ] `tests/test_label_owners.py::test_review_owner_from_label`: in a repository with no configured check, with `[label_owners.untestable] review = "human"`, `chitty edit -s review` on a `doing` ticket labelled `untestable` leaves owner `human`; `--owner x` in the same edit leaves owner `x`.
- [ ] `tests/test_config.py::test_label_owners_refuses_unknown_owner`: a `[label_owners]` entry naming an owner that is not `human` or an `[agent_commands]` name, or a step other than `work` and `review`, fails at config load naming the entry.

## History

- 2026-12-07T21:38:01Z plucky-ebony-falcon → planning
- 2026-12-07T21:39:18Z plucky-ebony-falcon planning → cold-read
- 2026-12-07T21:40:42Z plucky-ebony-falcon: changed description
- 2026-12-07T21:40:42Z plucky-ebony-falcon cold-read → planning
- 2026-12-07T21:40:45Z plucky-ebony-falcon: changed acceptance criteria
- 2026-12-07T21:40:55Z plucky-ebony-falcon planning → todo
- 2026-12-07T21:41:18Z plucky-ebony-falcon: renumbered from TASK-SK36M7
- 2026-12-07T21:54:56Z plucky-ebony-falcon: changed description
- 2026-12-07T21:54:59Z plucky-ebony-falcon: changed acceptance criteria
