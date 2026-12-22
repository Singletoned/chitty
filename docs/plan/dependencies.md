# Dependencies

- `depends_on` may name a ticket in the same repository.
- An ID that does not exist is a `check` error. An archived ticket is fine.
- `check` warns when a blocked ticket has dependencies and all are done or archived.
- `renumber` gives a ticket a new ID and records `moved_from`. It reports
  references to the old ID for manual review without rewriting them.
- For work in another repository, send a request with `chitty insist` and add its
  `REQ-<n>` ID to `depends_on`. Only a request whose tracked ticket is done
  releases the dependency. Request state comes from local shared records.
