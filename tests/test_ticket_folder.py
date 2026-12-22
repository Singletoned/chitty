from tests.conftest import CliRepo
from tests.support import SourceCopy


def test_json_keeps_context_field(cli: CliRepo, source: SourceCopy):
    source.file(1)
    archived = source.file(2)
    archive = archived.parent / "archive"
    archive.mkdir()
    archived.rename(archive / archived.name)

    assert cli.json("show", "TASK-1")["context"] == "tasks"
    assert cli.json("show", "TASK-2")["context"] == "tasks"
    listed = cli.json("list")
    assert [(ticket["id"], ticket["context"]) for ticket in listed] == [("TASK-1", "tasks")]
