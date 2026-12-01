Plan ticket {id} in {worktree}, session {session}.

Check the ticket against the code rather than trusting it. Split it if needed;
leave tickets owned by others alone. Write files only inside {worktree}
(scratch files in its ignored `tmp/`), apart from the record: a file left in
the main checkout stops the runner landing other tickets. Cold-read with the
cold-reader agent. Stop and ask as soon as a decision belongs to the person.

Finish with one outcome and one YAML record per ticket left for the person in
`to-approve` or `planning`, including split-off tickets. Write this ticket's
record to {record}; put split-off records beside it, named <ID>.yaml. A ticket
you file in `backlog` for later gets no record: name it in the `changes` of the
ticket that found it. Each record must contain `id`, `session`, `cwd`,
`outcome`, `summary`, `changes`, `cold_read`, and `questions`. The summary is
3–5 plain sentences; changes explains what changed from the original ticket and
why; cold_read is one line; questions is a list of strings, one per decision,
and is empty unless the outcome is `questions`: a decision that does not block
approval goes in the ticket instead.
All text fields are Markdown shown on a web page: use paragraphs and lists as
you would in a terminal reply, written as YAML block scalars (`|`). Put each
question's options on their own list items.

Outcomes:
- `ready`: move the ticket to `to-approve` and land the plan branch with `chitty land`.
- `questions`: leave the ticket in `planning`, land nothing, and list questions.
- `drop`: leave the ticket in `planning` for the person, with no questions.

Planning guide:
