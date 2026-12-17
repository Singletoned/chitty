import subprocess
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty_dev import release_notes
from chitty_dev.release_notes import Entry, Release

titles = st.text(
    alphabet=st.characters(blacklist_categories=("Cs", "Cc", "Zl", "Zp")), min_size=1
).filter(lambda title: title.strip() == title)
entries = st.builds(
    Entry,
    ticket=st.integers(1, 99999).map(lambda number: f"TASK-{number}"),
    title=titles,
    fixed=st.booleans(),
)
releases = st.lists(
    st.builds(
        Release,
        tag=st.tuples(st.integers(0, 9), st.integers(0, 99), st.integers(0, 99)).map(
            lambda parts: "v" + ".".join(map(str, parts))
        ),
        date=st.dates().map(lambda day: day.isoformat()),
        entries=st.lists(entries, max_size=5, unique_by=lambda entry: entry.ticket).map(tuple),
    ),
    max_size=5,
    unique_by=lambda release: release.tag,
)


@given(releases)
def test_each_release_section_reads_back_from_the_changelog(items: list[Release]):
    changelog = release_notes.render_changelog(items)
    for item in items:
        section = release_notes.section(changelog, item.tag)
        assert section == release_notes.render_release(item).strip() + "\n"
        for entry in item.entries:
            assert f"- {entry.title} ({entry.ticket})" in section
        assert ("### Fixed" in section) == any(entry.fixed for entry in item.entries)


def test_section_refuses_a_missing_tag():
    with pytest.raises(ValueError, match="no section for v9.9.9"):
        release_notes.section(release_notes.render_changelog([]), "v9.9.9")


def ticket(title: str, status: str, labels: list[str]) -> str:
    label_lines = "".join(f"  - {label}\n" for label in labels)
    labels_block = f"labels:\n{label_lines}" if labels else ""
    return f"---\ntitle: {title}\nstatus: {status}\n{labels_block}---\n\n## Description\n\nx\n"


def test_release_lists_done_tickets_landed_since_the_previous_tag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    def git(*args: str) -> None:
        subprocess.run(
            ["git", "-c", "user.name=T", "-c", "user.email=t@example.com", *args],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )

    def land(ticket_id: str, text: str, touched: str = "src/chitty/app.py") -> None:
        path = tmp_path / "chitty" / "tasks" / f"{ticket_id}--slug.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        if touched:
            changed = tmp_path / touched
            changed.parent.mkdir(parents=True, exist_ok=True)
            changed.write_text(f"# {ticket_id}\n")
        git("add", ".")
        git("commit", "-q", "-m", f"Land {ticket_id}\n\nTask: {ticket_id}")

    git("init", "-q", "-b", "main")
    land("TASK-1", ticket("Old work", "done", []))
    git("tag", "v0.1.0")
    land("TASK-2", ticket("New feature", "done", []))
    land("TASK-3", ticket("Crash fix", "done", ["bug"]))
    land("TASK-4", ticket("Group of work", "done", ["parent"]))
    land("TASK-5", ticket("Still open", "doing", []))
    land("TASK-6", ticket("Internal script", "done", []), touched="scripts/dev.py")
    land("TASK-7", ticket("Internal cleanup", "done", ["internal"]))
    land("TASK-8", ticket("Epic wrapper (parent)", "done", []))
    git("tag", "v0.2.0")
    monkeypatch.chdir(tmp_path)

    assert release_notes.release("v0.2.0", "v0.2.0", "v0.1.0", "2026-12-17") == Release(
        "v0.2.0",
        "2026-12-17",
        (Entry("TASK-2", "New feature", fixed=False), Entry("TASK-3", "Crash fix", fixed=True)),
    )
    release_notes.main(["changelog", "--next", "0.3.0"])
    changelog = (tmp_path / "CHANGELOG.md").read_text()
    assert (
        changelog.index("## v0.3.0") < changelog.index("## v0.2.0") < changelog.index("## v0.1.0")
    )
    release_notes.main(["notes", "v0.2.0"])
    assert capsys.readouterr().out == release_notes.section(changelog, "v0.2.0")


def test_entry_refuses_tickets_it_cannot_read():
    with pytest.raises(ValueError, match="TASK-1 has no frontmatter"):
        release_notes.entry("TASK-1", "no frontmatter\n")
    with pytest.raises(TypeError, match="TASK-1: labels must be a list"):
        release_notes.entry("TASK-1", "---\ntitle: x\nstatus: done\nlabels: bug\n---\n")
