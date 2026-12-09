from chitty.model import parse
from tests.conftest import CliRepo
from tests.support import ticket_file


def test_fix_sets_human_owner(cli: CliRepo):
    active = ticket_file(cli.root, "human", "HUMAN-1", title="Active")
    archived = ticket_file(cli.root, "human/archive", "HUMAN-2", title="Archived")
    owned = ticket_file(cli.root, "human", "HUMAN-3", title="Owned", owner="agent")
    before = [p.read_text() for p in (archived, owned)]
    cli.run("fix")
    assert parse(active.read_text()).frontmatter.owner == "human"
    assert [p.read_text() for p in (archived, owned)] == before
