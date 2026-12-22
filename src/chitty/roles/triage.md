# Triage

Errors follow from project error sources; several may share a cause.

- For each cause, search `chitty list --all --search`. Note a covering ticket instead of creating one.
- Drop duplicate or unneeded tickets with `chitty edit <ID> -s dropped --summary "<why>"`, never `done`.
- For a small bug with a clear fix, use `chitty add -l bug -s todo` for a `todo` ticket with a regression-test criterion.
- For large issues or ones needing a person's decision, create a `backlog` ticket.
- Change only tickets through `chitty`, not code.
- If error text says how to mark errors handled, do so after saving tickets.
