import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.errors import ChittyError
from chitty.model import STATUSES, label_owner
from tests.conftest import CliRepo


@given(
    st.dictionaries(
        st.sampled_from(["a", "b", "c"]),
        st.dictionaries(st.sampled_from(["work", "review"]), st.sampled_from(["human", "agent"])),
    ),
    st.sets(st.sampled_from(["a", "b", "c"])),
    st.sampled_from(STATUSES),
)
def test_label_owner_property(table, labels, status):
    step = "work" if status in ("todo", "doing") else "review" if status == "review" else None
    matches = {
        label: table[label][step] for label in labels if label in table and step in table[label]
    }
    owners = set(matches.values())
    if len(owners) > 1:
        with pytest.raises(ChittyError) as error:
            label_owner(sorted(labels), status, table)
        assert sum(repr(label) in str(error.value) for label in matches) >= 2
    else:
        assert label_owner(sorted(labels), status, table) == next(iter(owners), None)
    if status in ("todo", "doing"):
        if len(owners) > 1:
            with pytest.raises(ChittyError):
                label_owner(sorted(labels), "doing" if status == "todo" else "todo", table)
        else:
            assert label_owner(
                sorted(labels), "doing" if status == "todo" else "todo", table
            ) == next(iter(owners), None)


def test_review_owner_from_label(cli: CliRepo):
    path = cli.root / "chitty.toml"
    path.write_text(path.read_text() + '\n[label_owners.untestable]\nreview = "human"\n')
    for owner in (None, "x", ""):
        cli.run("add", "-s", "todo", "Example", "-d", "description", "--label", "untestable")
        task_id = str((None, "x", "").index(owner) + 1)
        cli.run("edit", task_id, "-s", "doing")
        args = ("--owner", owner) if owner is not None else ()
        cli.run("edit", task_id, "-s", "review", *args)
        labels = cli.json("show", task_id)["labels"]
        assert (
            (f"owner:{owner}" in labels)
            if owner
            else (
                "owner:human" in labels
                if owner is None
                else not any(label.startswith("owner:") for label in labels)
            )
        )
