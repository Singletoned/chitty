Plan ticket {id} in {worktree}, session {session}.

Check the ticket against the code rather than trusting it. Split it if needed;
leave tickets owned by others alone. Write files only inside {worktree}
(scratch files in its ignored `tmp/`), apart from the record: a file left in
the main checkout stops the runner landing other tickets. Cold-read as the
planning guide says. Stop and ask as soon as a decision belongs to the person.

Finish with one outcome and one YAML record per ticket left for the person in
`to-approve` or `planning`, including split-off tickets, or deferred to `to-plan`. Write this ticket's
record to {record}; put split-off records beside it, named <ID>.yaml. A ticket
you file in `backlog` for later gets no record: name it in the `changes` of the
ticket that found it. Each record must contain `id`, `session`, `cwd`,
`outcome`, `problem`, `solution`, `why`, `changes`, `cold_read`, and `questions`.
`problem` is 1–3 plain sentences on what is wrong or missing today, as a user of
the code would see it; do not describe the fix. `solution` is 1–3 plain sentences
on what the ticket changes. `why` is 1–3 plain sentences on why this solution,
and why the ticket is worth doing: the benefit, and the main alternative you
rejected. Changes explains what changed from the original ticket and why;
cold_read is one line; questions is a list of strings, one per decision,
and is empty unless the outcome is `questions`: a decision that does not block
approval goes in the ticket instead.
All text fields are Markdown shown on a web page: use paragraphs and lists as
you would in a terminal reply, written as YAML block scalars (`|`). Put each
question's options on their own list items.

Outcomes:
- `ready`: move the ticket to `to-approve` {land}.
- `questions`: leave the ticket in `planning`, land nothing, and list questions.
- `drop`: the ticket should not be built; leave it in `planning` for the person, with no questions.
- `deferred`: the ticket cannot be planned until other tickets finish: set `depends_on` and move it to `to-plan` with no owner {land}.

Planning guide:
