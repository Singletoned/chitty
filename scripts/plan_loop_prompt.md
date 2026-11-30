Plan ticket {id} in {worktree}, session {session}.

Check the ticket against the code rather than trusting it. Split it if needed;
leave tickets owned by others alone. Cold-read with the cold-reader agent. Stop
and ask as soon as a decision belongs to the person.

Finish with one outcome and one YAML record per ticket finished, including
split-off tickets. Write this ticket's record to {record}; put split-off records
beside it, named <ID>.yaml. Each record must contain `id`, `session`, `cwd`,
`outcome`, `summary`, `changes`, `cold_read`, and `questions`. The summary is
3–5 plain sentences; changes explains what changed from the original ticket and
why; cold_read is one line; questions is a list of strings.

Outcomes:
- `ready`: move the ticket to `to-approve` and land the plan branch with `chitty land`.
- `questions`: leave the ticket in `planning`, land nothing, and list questions.
- `drop`: leave the ticket in `planning` for the person, with no questions.

Planning guide:
