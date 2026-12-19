import os
import re
import subprocess
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock
from uuid import uuid4

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from chitty import inbox
from chitty.config import (
    dismissed_path,
    inbox_path,
    load_repo_config,
    register_project,
    registered_projects,
)
from chitty.errors import ChittyError
from chitty.inbox import pull, suggest
from chitty.model import escape_literal_asterisks
from chitty.store import Repo, _default_project
from tests import examples
from tests.conftest import RepoDirs

EXAMPLES = 50
PROJECT_LINE = 'default_context = "tasks"\nproject = "target"'

TITLE_SPECIALS = st.sampled_from(["\u2028", "\u2029", "\x84", "\x85", "-", "--", "---"])
CHARACTERS = st.characters(blacklist_characters="\r\n", blacklist_categories=("Cs",))
TITLES = st.lists(st.one_of(CHARACTERS, TITLE_SPECIALS), max_size=12).map("".join)


DESCRIPTION_LINES = st.one_of(
    st.lists(st.one_of(CHARACTERS, st.sampled_from(["\u2028", "-", " ", "\t"])), max_size=40).map(
        "".join
    ),
    st.sampled_from(["## Notes", "```", "~~~", "text\n## Notes", "text\n---", "\f"]),
)
DESCRIPTIONS = st.one_of(st.none(), st.lists(DESCRIPTION_LINES, max_size=6).map("\n".join))


def _expected_description(title: str, description: str | None) -> str:
    text = (description or "").strip() or title.strip()
    return escape_literal_asterisks("\n".join(line.rstrip() for line in text.split("\n")))


@pytest.fixture
def store(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> Repo:
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    config = (repo.root / "chitty.toml").read_text()
    (repo.root / "chitty.toml").write_text(
        config.replace('default_context = "tasks"', PROJECT_LINE)
    )
    register_project("target", repo.root)
    return Repo(repo.root, load_repo_config(repo.root))


def _suggestion_files():
    return sorted(inbox_path("target").glob("suggestion-*.md"))


@settings(max_examples=examples(EXAMPLES), deadline=None)
@given(
    st.lists(
        st.tuples(
            st.sampled_from(["missing", "empty", "whitespace", "live", "gone", "file"]),
            st.sets(
                st.sampled_from(["suggestion-1.md", "observation-1.md", ".processing", "subdir"])
            ),
        ),
        min_size=1,
        max_size=10,
    )
)
def test_registered_projects_hides_only_dead_inboxes(store: Repo, registrations):
    """`registered_projects` hides only inboxes whose owner path is gone and that hold nothing else,
    and changes no files.
    """
    with TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"XDG_DATA_HOME": tmp}):
        root = Path(tmp)
        live = root / "live"
        live.mkdir()
        regular = root / "regular"
        regular.write_text("file")
        values = {
            "empty": "",
            "whitespace": " \n\t",
            "live": str(live),
            "gone": str(root / "gone"),
            "file": str(regular),
        }
        expected = []
        for i, (owner, entries) in enumerate(registrations):
            name = f"project-{i:02}"
            directory = inbox_path(name)
            directory.mkdir(parents=True)
            if owner != "missing":
                (directory / "repo").write_text(values[owner])
            for entry in entries:
                if entry == "subdir":
                    (directory / entry).mkdir()
                else:
                    (directory / entry).write_bytes(b"waiting")
            # Dead means a nonempty owner path that is not a directory, with no other entries.
            if not (owner in {"gone", "file"} and not entries):
                expected.append(name)
        base = inbox_path("_").parent

        def snapshot():
            return sorted(
                (p.relative_to(base), p.read_bytes()) for p in base.rglob("*") if p.is_file()
            )

        before = snapshot()
        assert registered_projects() == sorted(expected)
        assert snapshot() == before


PART = st.text(alphabet="abABxyzXYZ", min_size=1, max_size=4)
NAME = (
    st.lists(PART, min_size=1, max_size=3)
    .flatmap(
        lambda parts: st.tuples(
            st.just(parts),
            st.lists(st.sampled_from(["-", "_"]), min_size=len(parts) - 1, max_size=len(parts) - 1),
        )
    )
    .map(
        lambda pair: "".join(
            p + (pair[1][i] if i < len(pair[1]) else "") for i, p in enumerate(pair[0])
        )
    )
)


@settings(max_examples=examples(EXAMPLES), deadline=None)
@example(
    {
        "make-mate": "live",
        "mate_cli": "live",
        "mate": "live",
        "material": "live",
        "x-mate": "missing",
        "mate-z": "empty",
    },
    "MATE",
)
@given(st.dictionaries(NAME, st.sampled_from(["live", "missing", "empty"]), max_size=15), NAME)
def test_near_miss_projects(store: Repo, registrations, name):
    def parts(value):
        return re.split("[-_]", value.lower())

    wanted = parts(name)
    expected = sorted(
        candidate
        for candidate, live in registrations.items()
        if live == "live"
        and candidate != name
        and any(
            parts(candidate)[i : i + len(wanted)] == wanted for i in range(len(parts(candidate)))
        )
    )
    assert (
        inbox.near_miss_projects(
            name, {key: value == "live" for key, value in registrations.items()}
        )
        == expected
    )
    with TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"XDG_DATA_HOME": tmp}):
        live = Path(tmp) / "live"
        live.mkdir()
        for candidate, owner in registrations.items():
            directory = inbox_path(candidate)
            directory.mkdir(parents=True)
            (directory / "repo").write_text(
                {"live": str(live), "missing": str(Path(tmp) / "missing"), "empty": ""}[owner]
            )
        assert inbox._near_misses(name) == expected


@settings(max_examples=examples(EXAMPLES), deadline=None)
@given(st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789-", min_size=1, max_size=12))
def test_resolve_and_list_project_names(store: Repo, name):
    """A registered project name resolves and lists its suggestions; an unknown name is refused with
    the known projects and never created.
    """
    name = "p-" + name
    unknown = "unknown-" + name
    path = suggest(name, "Waiting", None, True, store.root)
    try:
        assert inbox.resolve_project(name) == name
        assert [item["title"] for item in inbox.list_waiting(name)] == ["Waiting"]
        for operation in (inbox.resolve_project, inbox.list_waiting):
            with pytest.raises(ChittyError, match="known projects:.*target"):
                operation(unknown)
            assert not inbox_path(unknown).exists()
    finally:
        path.unlink()
        (inbox_path(name) / "repo").unlink(missing_ok=True)
        inbox_path(name).rmdir()


@settings(max_examples=examples(EXAMPLES), deadline=None)
@example(name="0 ")
@given(
    st.text(
        alphabet=st.characters(min_codepoint=32, max_codepoint=126, blacklist_characters="/"),
        min_size=1,
        max_size=40,
    ).filter(lambda name: any(c.isascii() and c.isalnum() for c in name))
)
def test_create_with_path_registers_init_name(store: Repo, name):
    """Suggesting to a repository path registers it under the name `chitty init` would give it, so
    the repository later reads the same inbox.
    """
    with (
        TemporaryDirectory(dir=store.root.parent) as tmp,
        mock.patch.dict(os.environ, {"XDG_DATA_HOME": str(Path(tmp) / "data")}),
    ):
        directory = Path(tmp) / name
        directory.mkdir()
        path = suggest(str(directory), "Title", None, True, store.root)
        expected = inbox_path(_default_project(directory.resolve().name))
        try:
            assert path.parent == expected
            assert (expected / "repo").read_text().removesuffix("\n") == str(directory.resolve())
            if name == "0 ":
                (Path(tmp) / "0").mkdir()
            second = suggest(str(directory), "Second", None, True, store.root)
            assert second.parent == expected
            second.unlink()
        finally:
            path.unlink()
            (expected / "repo").unlink()
            expected.rmdir()


@given(st.uuids(), st.booleans(), st.booleans(), st.sampled_from(["suggestion", "observation"]))
def test_parse_suggestion_id(value, prefix, suffix, kind):
    """Suggestion IDs parse from the bare hex, the file stem or the file name, so whichever form
    people copy works.
    """
    raw = (f"{kind}-" if prefix else "") + value.hex + (".md" if suffix else "")
    assert inbox.parse_suggestion_id(raw, kind) == value.hex
    other = "observation" if kind == "suggestion" else "suggestion"
    with pytest.raises(ChittyError):
        inbox.parse_suggestion_id(f"{other}-{value.hex}", kind)


@given(st.sampled_from(["", "../" + "a" * 32, "g" * 32, "A" * 32, "a" * 31]))
def test_invalid_suggestion_id(raw):
    """Malformed suggestion IDs, including path traversal, are refused."""
    with pytest.raises(ChittyError):
        inbox.parse_suggestion_id(raw, "suggestion")


@settings(max_examples=examples(10), deadline=None)
@given(st.lists(st.booleans(), min_size=1, max_size=5))
def test_withdraw_subset_before_pull(store: Repo, withdrawn):
    """Withdrawn suggestions are never pulled or withdrawn twice; the rest are imported."""
    paths = [suggest("target", f"Item {i}", None, False, store.root) for i in range(len(withdrawn))]
    for path, remove in zip(paths, withdrawn, strict=True):
        if remove:
            inbox.withdraw("target", path.name)
            with pytest.raises(ChittyError):
                inbox.withdraw("target", path.name)
    ids = pull(store, ()).task_ids
    titles = {store.find(store.resolve(task_id)).task.frontmatter.title for task_id in ids}
    assert titles == {f"Item {i}" for i, remove in enumerate(withdrawn) if not remove}


@settings(max_examples=examples(10), deadline=None)
@given(count=st.integers(min_value=1, max_value=5), data=st.data())
def test_pull_selected_ids_imports_only_those(store: Repo, count, data):
    """Pulling chosen IDs imports exactly those, once each, and an unknown ID refuses the whole pull
    with nothing changed.
    """
    paths = [suggest("target", f"Selected {i}", None, False, store.root) for i in range(count)]
    ids = [inbox.suggestion_id(path) for path in paths]
    try:
        # Hypothesis can abort a draw, so it must be covered by cleanup too.
        selected = data.draw(st.lists(st.sampled_from(ids), min_size=1, max_size=8))
        before = set((store.root / "chitty").rglob("*.md"))
        missing = "f" * 32
        if missing in ids:
            missing = "e" * 32
        with pytest.raises(ChittyError, match=missing):
            pull(store, [*selected, missing])
        assert set((store.root / "chitty").rglob("*.md")) == before
        assert {item["id"] for item in inbox.list_waiting(store)} == set(ids)
        result = pull(store, selected).task_ids
        assert len(result) == len(set(selected))
        titles = {store.find(store.resolve(task_id)).task.frontmatter.title for task_id in result}
        assert titles == {f"Selected {i}" for i, ident in enumerate(ids) if ident in selected}
        assert {item["id"] for item in inbox.list_waiting(store)} == set(ids) - set(selected)
    finally:
        for path in paths:
            path.unlink(missing_ok=True)


@settings(max_examples=examples(10), deadline=None)
@given(count=st.integers(min_value=1, max_value=5), data=st.data())
def test_dismiss_selected_ids_keeps_rest(store: Repo, count, data):
    paths = [suggest("target", f"Item {i}", None, False, store.root) for i in range(count)]
    ids = [inbox.suggestion_id(path) for path in paths]
    missing = "f" * 32 if "f" * 32 not in ids else "e" * 32
    try:
        selected = data.draw(st.lists(st.sampled_from(ids), min_size=1, max_size=8))
        with pytest.raises(ChittyError):
            inbox.dismiss(store, [*selected, missing], "reason", observations=False)
        assert {item["id"] for item in inbox.list_waiting(store)} == set(ids)
        assert not list(dismissed_path("target").glob("*.md"))
        assert inbox.dismiss(store, selected, "reason", observations=False) == list(
            dict.fromkeys(selected)
        )
        assert {item["id"] for item in inbox.list_waiting(store)} == set(ids) - set(selected)
    finally:
        for path in paths:
            path.unlink(missing_ok=True)
            (dismissed_path("target") / path.name).unlink(missing_ok=True)


@settings(max_examples=examples(10), deadline=None)
@given(suggestions=st.integers(0, 4), observations=st.integers(1, 5), data=st.data())
def test_dismiss_observations_keeps_suggestions(store: Repo, suggestions, observations, data):
    paths = [
        suggest("target", f"Suggestion {i}", None, False, store.root) for i in range(suggestions)
    ]
    paths += [
        suggest("target", f"Observation {i}", None, False, store.root, observation=True)
        for i in range(observations)
    ]
    try:
        waiting = inbox.list_waiting(store)
        before = inbox.list_observations(store)
        ids = [str(item["id"]) for item in before]
        selections = data.draw(
            st.lists(st.tuples(st.sampled_from(ids), st.booleans()), min_size=1, max_size=8)
        )
        selected = [
            ident if prefixed else ident.removeprefix("observation-")
            for ident, prefixed in selections
        ]
        expected = list(dict.fromkeys(ident for ident, _ in selections))
        if waiting:
            with pytest.raises(ChittyError):
                inbox.dismiss(
                    store, [*selected, str(waiting[0]["id"])], "reason", observations=True
                )
            assert inbox.list_observations(store) == before
            assert inbox.list_waiting(store) == waiting
            assert not list(dismissed_path("target").glob("*.md"))
        assert inbox.dismiss(store, selected, "reason", observations=True) == expected
        assert inbox.list_observations(store) == [
            item for item in before if item["id"] not in expected
        ]
        assert inbox.list_waiting(store) == waiting
        assert {p.name for p in dismissed_path("target").glob("*.md")} == {
            f"{ident}.md" for ident in expected
        }
    finally:
        for path in paths:
            path.unlink(missing_ok=True)
            (dismissed_path("target") / path.name).unlink(missing_ok=True)


@settings(max_examples=examples(EXAMPLES), deadline=None)
@given(
    title=TITLES,
    description=DESCRIPTIONS,
    reason=st.text(alphabet=st.characters(blacklist_categories=("Cs",))),
)
def test_dismiss_record_round_trip(store: Repo, title, description, reason):
    try:
        path = suggest("target", title, description, False, store.root)
    except ChittyError:
        return
    ident = inbox.suggestion_id(path)
    record = dismissed_path("target") / path.name
    try:
        before = next(item for item in inbox.list_waiting(store) if item["id"] == ident)
        if not reason.strip() or "\n" in reason.strip():
            with pytest.raises(ChittyError):
                inbox.dismiss(store, [ident], reason, observations=False)
            assert path.exists()
        else:
            assert inbox.dismiss(store, [ident], reason, observations=False) == [ident]
            after = inbox._read_suggestion(record)
            for field in ("title", "origin", "created", "description"):
                assert after[field] == before[field]
            assert after["reason"] == reason.strip()
            assert str(after["dismissed"]) == date.today().isoformat()
    finally:
        path.unlink(missing_ok=True)
        record.unlink(missing_ok=True)


@settings(max_examples=examples(EXAMPLES), deadline=None)
@example(title="valid", description="evidence")
@example(title="a*b", description=None)
@example(title="Plain words", description=" ")
@given(title=TITLES, description=DESCRIPTIONS)
def test_observation_is_listed_and_never_pulled(store: Repo, title, description):
    """Observations are listed with their title, task and description but never pulled."""
    before = inbox.list_observations(store)
    waiting = inbox.list_waiting(store)
    try:
        path = suggest(
            "target", title, description, True, store.root, task="TASK-1", observation=True
        )
    except ChittyError:
        assert inbox.list_observations(store) == before
        assert inbox.list_waiting(store) == waiting
        return
    try:
        observations = inbox.list_observations(store)
        assert len(observations) == len(before) + 1
        item = next(item for item in observations if item not in before)
        assert item["title"] == title
        assert item["task"] == "TASK-1"
        assert item["description"] == _expected_description(title, description)
        assert inbox.list_waiting(store) == waiting
        assert pull(store, ()).task_ids == []
        assert inbox.list_observations(store) == observations
    finally:
        path.unlink()


@settings(max_examples=examples(EXAMPLES), deadline=None)
@example(title="a*b", description=None)
@example(title="Plain words", description=" ")
@example(title="0\x85", description="evidence")
@example(title="0\u2028\x85", description="evidence")
@example(title="valid", description="## Notes")
@example(title="valid", description="```")
@example(title="valid", description="~~~")
@example(title="valid", description="\f")
@given(title=TITLES, description=DESCRIPTIONS)
def test_accepted_suggestion_pulls_with_the_same_title_and_description(
    store: Repo, title, description
):
    """An accepted suggestion becomes a ticket with the same title and description, and a refused
    one leaves no file behind.
    """
    before = set(_suggestion_files())
    try:
        suggest("target", title, description, True, store.root)
    except ChittyError:
        assert set(_suggestion_files()) == before
        return

    assert len(_suggestion_files()) == len(before) + 1
    try:
        task_ids = pull(store, ()).task_ids
    except BaseException:
        for path in set(_suggestion_files()) - before:
            path.unlink(missing_ok=True)
        raise
    assert len(task_ids) == 1
    assert len(_suggestion_files()) == 0
    task = store.find(store.resolve(task_ids[0])).task
    assert task.frontmatter.title == title
    assert task.section("Description") == _expected_description(title, description)


@pytest.mark.parametrize("observation", [False, True])
@pytest.mark.parametrize("title", ["a*b", "Plain words", "# x"])
def test_title_only_suggestion_examples(store: Repo, title: str, observation: bool):
    before = set(inbox_path("target").glob("*.md"))
    if title == "# x":
        with pytest.raises(ChittyError, match="description"):
            suggest("target", title, None, False, store.root, observation=observation)
        assert set(inbox_path("target").glob("*.md")) == before
        return
    path = suggest("target", title, None, False, store.root, observation=observation)
    try:
        assert inbox._read_suggestion(path)["description"] == _expected_description(title, None)
    finally:
        path.unlink()


def test_waiting_observation_without_description_lists_placeholder(store: Repo):
    # Observations written by older versions may have no description at all.
    path = inbox_path("target") / f"observation-{uuid4().hex}.md"
    path.write_text("---\ntitle: Old\ncreated: 2026-01-01\n---\n")
    try:
        (item,) = [
            item
            for item in inbox.list_observations(store)
            if item["id"] == inbox.suggestion_id(path)
        ]
        assert item["description"] == inbox.BACKLOG_DESCRIPTION
    finally:
        path.unlink()


@settings(max_examples=examples(10), deadline=None)
@given(
    valid=st.integers(0, 3),
    bad=st.lists(
        st.sampled_from(
            [
                ("an odd ` here", "unpaired backtick"),
                ("see foo`bar` here", "code span starts inside a word"),
            ]
        ),
        min_size=1,
        max_size=3,
    ),
)
def test_pull_skips_suggestion_with_markdown_errors(store, valid, bad):
    paths = []
    try:
        for i in range(valid):
            paths.append(suggest("target", f"Good {i}", "valid", False, store.root))
        invalid = {}
        for i, (description, message) in enumerate(bad):
            path = inbox_path("target") / f"suggestion-{uuid4().hex}.md"
            paths.append(path)
            path.write_text(
                f"---\ntitle: Bad {i}\ncreated: 2026-01-01\n---\n\n"
                f"## Description\n\n{description}\n"
            )
            invalid[inbox.suggestion_id(path)] = (path, message)
        result = pull(store, ())
        assert len(result.task_ids) == valid
        assert {task.task.frontmatter.title for task in store.all_tasks()} == {
            f"Good {i}" for i in range(valid)
        }
        assert set(result.skipped) == set(invalid)
        for ident, (path, message) in invalid.items():
            assert message in result.skipped[ident]
            assert path.exists() and not path.with_suffix(".processing").exists()
    finally:
        for path in paths:
            path.unlink(missing_ok=True)
        for task in store.all_tasks():
            task.path.unlink()


@settings(max_examples=examples(30), deadline=None)
@given(
    st.integers(min_value=1, max_value=4),
    st.integers(min_value=0, max_value=3),
    st.sampled_from(["all", "subset", "dismiss", "observations"]),
    st.booleans(),
    st.data(),
)
def test_adopt_ownerless_inbox(store: Repo, count, observations, operation, extra, data):
    from chitty import shared_state

    with TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"XDG_DATA_HOME": tmp}):
        root = Path(tmp) / "checkout"
        root.mkdir()
        (root / "chitty.toml").write_text((store.root / "chitty.toml").read_text())
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        subprocess.run(["git", "-C", str(root), "add", "chitty.toml"], check=True)
        subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.com",
                "commit",
                "-qm",
                "init",
            ],
            check=True,
        )
        linked = Path(tmp) / "linked"
        subprocess.run(
            ["git", "-C", str(root), "worktree", "add", "-qb", "test", str(linked)], check=True
        )
        store = Repo(linked, load_repo_config(linked))
        suggestions = [
            suggest("orphan", f"Suggestion {i}", None, True, store.root) for i in range(count)
        ]
        observed = [
            suggest("orphan", f"Observation {i}", None, False, store.root, observation=True)
            for i in range(observations)
        ]
        suggest("target", "Own", None, True, store.root)
        own_directory = inbox_path("target")
        own_before = {
            p.relative_to(own_directory): p.read_bytes() if p.is_file() else None
            for p in own_directory.rglob("*")
        }
        shared_state.send_request("orphan", "sender", "Request", "Description")
        shared_state.send_request("target", "sender", "Request", "Description")
        requests = {
            p: p.read_bytes() for p in (Path(tmp) / "chitty" / "shared" / "requests").glob("*")
        }
        directory = inbox_path("orphan")
        if extra:
            (directory / "extra").write_text("keep")
        candidates = observed if operation == "observations" else suggestions
        if not candidates:
            return
        chosen = (
            candidates
            if operation == "all"
            else data.draw(st.lists(st.sampled_from(candidates), min_size=1, max_size=4))
        )
        ids = [p.stem.split("-", 1)[1] for p in chosen]
        if operation in ("all", "subset"):
            result = inbox.pull(store, [] if operation == "all" else ids, project="orphan")
            assert len(result.task_ids) == len(set(chosen))
            tasks = list(store.all_tasks())
            assert sorted(task.task.frontmatter.title for task in tasks) == sorted(
                f"Suggestion {suggestions.index(p)}" for p in set(chosen)
            )
            for task in tasks:
                assert "Suggestion origin:" in (task.task.section("Notes") or "")
        else:
            inbox.dismiss(
                store, ids, "reason", observations=operation == "observations", project="orphan"
            )
            for path in set(chosen):
                assert "reason: reason" in (dismissed_path("orphan") / path.name).read_text()
            assert not list(store.all_tasks())
        assert all(p.exists() == (p not in chosen) for p in suggestions + observed)
        assert own_directory.exists()
        assert {
            p.relative_to(own_directory): p.read_bytes() if p.is_file() else None
            for p in own_directory.rglob("*")
        } == own_before
        assert all(p.read_bytes() == content for p, content in requests.items())
        assert directory.exists() == (extra or any(p.exists() for p in suggestions + observed))
