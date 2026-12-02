import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from hypothesis import example, given, settings
from hypothesis import strategies as st

from chitty import inbox
from chitty.config import inbox_path, load_repo_config, register_project, registered_projects
from chitty.errors import ChittyError
from chitty.inbox import pull, suggest
from chitty.store import BACKLOG_DESCRIPTION, Repo, _default_project
from tests import examples
from tests.support import RepoTestCase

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


def _expected_description(description: str | None) -> str:
    text = (description or "").strip()
    if not text:
        return BACKLOG_DESCRIPTION
    return "\n".join(line.rstrip() for line in text.split("\n"))


class TestInboxProperties(RepoTestCase):
    def setUp(self):
        super().setUp()
        self._actor = mock.patch.dict(os.environ, {"CHITTY_ACTOR": "test-agent"})
        self._actor.start()
        self.addCleanup(self._actor.stop)
        config = (self.root / "chitty.toml").read_text()
        (self.root / "chitty.toml").write_text(
            config.replace('default_context = "tasks"', PROJECT_LINE)
        )
        register_project("target", self.root)
        self.repo = Repo(self.root, load_repo_config(self.root))

    @settings(max_examples=examples(EXAMPLES), deadline=None)
    @given(
        st.lists(
            st.tuples(
                st.sampled_from(["missing", "empty", "whitespace", "live", "gone", "file"]),
                st.sets(
                    st.sampled_from(
                        ["suggestion-1.md", "observation-1.md", ".processing", "subdir"]
                    )
                ),
            ),
            min_size=1,
            max_size=10,
        )
    )
    def test_registered_projects_hides_only_dead_inboxes(self, registrations):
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
            self.assertEqual(registered_projects(), sorted(expected))
            self.assertEqual(snapshot(), before)

    @settings(max_examples=examples(EXAMPLES), deadline=None)
    @given(st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789-", min_size=1, max_size=12))
    def test_resolve_and_list_project_names(self, name):
        name = "p-" + name
        unknown = "unknown-" + name
        path = suggest(name, "Waiting", None, True, self.root)
        try:
            self.assertEqual(inbox.resolve_project(name), name)
            self.assertEqual([item["title"] for item in inbox.list_waiting(name)], ["Waiting"])
            for operation in (inbox.resolve_project, inbox.list_waiting):
                with self.assertRaisesRegex(ChittyError, "known projects:.*target"):
                    operation(unknown)
                self.assertFalse(inbox_path(unknown).exists())
        finally:
            path.unlink()
            (inbox_path(name) / "repo").unlink(missing_ok=True)
            inbox_path(name).rmdir()

    @settings(max_examples=examples(EXAMPLES), deadline=None)
    @given(
        st.text(
            alphabet=st.characters(min_codepoint=32, max_codepoint=126, blacklist_characters="/"),
            min_size=1,
            max_size=40,
        ).filter(lambda name: any(c.isascii() and c.isalnum() for c in name))
    )
    def test_create_with_path_registers_init_name(self, name):
        with (
            TemporaryDirectory(dir=self.tmp) as tmp,
            mock.patch.dict(os.environ, {"XDG_DATA_HOME": str(Path(tmp) / "data")}),
        ):
            directory = Path(tmp) / name
            directory.mkdir()
            path = suggest(str(directory), "Title", None, True, self.root)
            expected = inbox_path(_default_project(directory.resolve().name))
            try:
                self.assertEqual(path.parent, expected)
                self.assertEqual((expected / "repo").read_text().strip(), str(directory.resolve()))
            finally:
                path.unlink()
                (expected / "repo").unlink()
                expected.rmdir()

    @given(st.uuids(), st.booleans(), st.booleans())
    def test_parse_suggestion_id(self, value, prefix, suffix):
        raw = ("suggestion-" if prefix else "") + value.hex + (".md" if suffix else "")
        self.assertEqual(inbox.parse_suggestion_id(raw), value.hex)

    @given(st.sampled_from(["", "../" + "a" * 32, "g" * 32, "A" * 32, "a" * 31]))
    def test_invalid_suggestion_id(self, raw):
        with self.assertRaises(ChittyError):
            inbox.parse_suggestion_id(raw)

    @settings(max_examples=examples(10), deadline=None)
    @given(st.lists(st.booleans(), min_size=1, max_size=5))
    def test_withdraw_subset_before_pull(self, withdrawn):
        paths = [
            suggest("target", f"Item {i}", None, False, self.root) for i in range(len(withdrawn))
        ]
        for path, remove in zip(paths, withdrawn, strict=True):
            if remove:
                inbox.withdraw("target", path.name)
                with self.assertRaises(ChittyError):
                    inbox.withdraw("target", path.name)
        ids = pull(self.repo, ())
        titles = {
            self.repo.find(self.repo.resolve(task_id)).task.frontmatter.title for task_id in ids
        }
        self.assertEqual(titles, {f"Item {i}" for i, remove in enumerate(withdrawn) if not remove})

    @settings(max_examples=examples(10), deadline=None)
    @given(count=st.integers(min_value=1, max_value=5), data=st.data())
    def test_pull_selected_ids_imports_only_those(self, count, data):
        paths = [suggest("target", f"Selected {i}", None, False, self.root) for i in range(count)]
        ids = [inbox.suggestion_id(path) for path in paths]
        selected = data.draw(st.lists(st.sampled_from(ids), min_size=1, max_size=8))
        before = set((self.root / "chitty").rglob("*.md"))
        missing = "f" * 32
        if missing in ids:
            missing = "e" * 32
        try:
            with self.assertRaisesRegex(ChittyError, missing):
                pull(self.repo, [*selected, missing])
            self.assertEqual(set((self.root / "chitty").rglob("*.md")), before)
            self.assertEqual({item["id"] for item in inbox.list_waiting(self.repo)}, set(ids))
            result = pull(self.repo, selected)
            self.assertEqual(len(result), len(set(selected)))
            titles = {
                self.repo.find(self.repo.resolve(task_id)).task.frontmatter.title
                for task_id in result
            }
            self.assertEqual(
                titles, {f"Selected {i}" for i, ident in enumerate(ids) if ident in selected}
            )
            self.assertEqual(
                {item["id"] for item in inbox.list_waiting(self.repo)}, set(ids) - set(selected)
            )
        finally:
            for path in paths:
                path.unlink(missing_ok=True)

    def _suggestion_files(self):
        return sorted(inbox_path("target").glob("suggestion-*.md"))

    @settings(max_examples=examples(EXAMPLES), deadline=None)
    @example(title="valid", description="evidence")
    @given(title=TITLES, description=DESCRIPTIONS)
    def test_observation_is_listed_and_never_pulled(self, title, description):
        before = inbox.list_observations(self.repo)
        waiting = inbox.list_waiting(self.repo)
        try:
            path = suggest(
                "target", title, description, True, self.root, task="TASK-1", observation=True
            )
        except ChittyError:
            self.assertEqual(inbox.list_observations(self.repo), before)
            self.assertEqual(inbox.list_waiting(self.repo), waiting)
            return
        try:
            observations = inbox.list_observations(self.repo)
            self.assertEqual(len(observations), len(before) + 1)
            item = next(item for item in observations if item not in before)
            self.assertEqual(item["title"], title)
            self.assertEqual(item["task"], "TASK-1")
            self.assertEqual(item["description"], _expected_description(description))
            self.assertEqual(inbox.list_waiting(self.repo), waiting)
            self.assertEqual(pull(self.repo, ()), [])
            self.assertEqual(inbox.list_observations(self.repo), observations)
        finally:
            path.unlink()

    @settings(max_examples=examples(EXAMPLES), deadline=None)
    @example(title="0\x85", description="evidence")
    @example(title="0\u2028\x85", description="evidence")
    @example(title="valid", description="## Notes")
    @example(title="valid", description="```")
    @example(title="valid", description="~~~")
    @example(title="valid", description="\f")
    @given(title=TITLES, description=DESCRIPTIONS)
    def test_accepted_suggestion_pulls_with_the_same_title_and_description(
        self, title, description
    ):
        before = set(self._suggestion_files())
        try:
            suggest("target", title, description, True, self.root)
        except ChittyError:
            self.assertEqual(set(self._suggestion_files()), before)
            return

        self.assertEqual(len(self._suggestion_files()), len(before) + 1)
        try:
            task_ids = pull(self.repo, ())
        except BaseException:
            for path in set(self._suggestion_files()) - before:
                path.unlink(missing_ok=True)
            raise
        self.assertEqual(len(task_ids), 1)
        self.assertEqual(len(self._suggestion_files()), 0)
        task = self.repo.find(self.repo.resolve(task_ids[0])).task
        self.assertEqual(task.frontmatter.title, title)
        self.assertEqual(task.section("Description"), _expected_description(description))
