import contextlib
import io
import os
from unittest.mock import patch

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from chitty import config as config_module
from chitty.config import CHITTY_VERSION, find_root, load_repo_config, load_user_contexts
from chitty.errors import ChittyError
from chitty.ids import PREFIX_RE
from chitty.store import Repo
from tests import examples
from tests.support import CONFIG, RepoTestCase

PYPROJECT_CONFIG = CONFIG.replace("[contexts.", "[tool.chitty.contexts.")


class TestRepoConfig(RepoTestCase):
    def test_loads(self):
        config = load_repo_config(self.root)
        self.assertEqual(config.default_context, "tasks")
        self.assertEqual(config.contexts["human"].prefix, "HUMAN")
        self.assertIsNone(config.contexts["human"].review)
        self.assertEqual(config.archive, "move")
        self.assertTrue(config.review)
        self.assertEqual(config.agent_command, "pi --chitty-{mode} {id}")
        self.assertEqual(config.agent_timeout, 7200)

    def test_job_order_validates_statuses_and_duplicates(self):
        config_path = self.root / "chitty.toml"
        config_path.write_text(
            CONFIG.replace(
                "autocommit = false", 'job_order = ["todo", "review"]\nautocommit = false'
            )
        )
        self.assertEqual(load_repo_config(self.root).job_order, ["todo", "review"])
        for value, message in (
            ("[]", "empty"),
            ('["typo"]', "typo"),
            ('["todo", "todo"]', "repeat"),
        ):
            with self.subTest(value=value):
                config_path.write_text(
                    CONFIG.replace("autocommit = false", f"job_order = {value}\nautocommit = false")
                )
                with self.assertRaisesRegex(ChittyError, message):
                    load_repo_config(self.root)

    def test_protected_paths_validation(self):
        config_path = self.root / "chitty.toml"
        config_path.write_text(
            CONFIG.replace("autocommit = false", 'protected_paths = ["a..b"]\nautocommit = false')
        )
        self.assertEqual(load_repo_config(self.root).protected_paths, ["a..b"])
        for entry, value in (
            ("", "''"),
            ("  ", "'  '"),
            ("/x", '"/x"'),
            ("x/", '"x/"'),
            ("a//b", '"a//b"'),
            ("./x", '"./x"'),
            ("a/../b", '"a/../b"'),
            ("a\\b", "'a\\b'"),
        ):
            with self.subTest(entry=entry):
                config_path.write_text(
                    CONFIG.replace(
                        "autocommit = false",
                        f"protected_paths = [{value}]\nautocommit = false",
                    )
                )
                with self.assertRaises(ChittyError) as raised:
                    load_repo_config(self.root)
                self.assertIn(repr(entry), str(raised.exception))

    @settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
    @given(st.integers(min_value=-(2**63), max_value=2**63 - 1))
    def test_command_timeout_signed_integer(self, value):
        config_path = self.root / "chitty.toml"
        config_path.write_text(
            CONFIG.replace("autocommit = false", f"command_timeout = {value}\nautocommit = false")
        )
        if value < 0:
            with self.assertRaisesRegex(ChittyError, "command_timeout"):
                load_repo_config(self.root)
        else:
            self.assertEqual(load_repo_config(self.root).command_timeout, value)

    def test_command_timeout_default_and_invalid_types(self):
        config_path = self.root / "chitty.toml"
        self.assertEqual(load_repo_config(self.root).command_timeout, 3600)
        for value in ("true", "1.0", '"1"'):
            with self.subTest(value=value):
                config_path.write_text(
                    CONFIG.replace(
                        "autocommit = false", f"command_timeout = {value}\nautocommit = false"
                    )
                )
                with self.assertRaisesRegex(ChittyError, "command_timeout"):
                    load_repo_config(self.root)

    def test_agent_timeout_can_be_disabled_and_uses_patchable_default(self):
        config_path = self.root / "chitty.toml"
        config_path.write_text(
            CONFIG.replace("autocommit = false", "agent_timeout = 0\nautocommit = false")
        )
        self.assertEqual(load_repo_config(self.root).agent_timeout, 0)
        config_path.write_text(CONFIG)
        with patch.object(config_module, "DEFAULT_AGENT_TIMEOUT", 2):
            self.assertEqual(load_repo_config(self.root).agent_timeout, 2)

    def test_agent_timeout_requires_nonnegative_toml_integer(self):
        config_path = self.root / "chitty.toml"
        for value in ("-5", '"10"'):
            with self.subTest(value=value):
                config_path.write_text(
                    CONFIG.replace(
                        "autocommit = false", f"agent_timeout = {value}\nautocommit = false"
                    )
                )
                with self.assertRaisesRegex(ChittyError, "agent_timeout"):
                    load_repo_config(self.root)

    def test_context_review_override_loads(self):
        config_path = self.root / "chitty.toml"
        config_path.write_text(
            config_path.read_text().replace('prefix = "HUMAN"', 'prefix = "HUMAN"\nreview = false')
        )

        config = load_repo_config(self.root)

        self.assertFalse(config.contexts["human"].review)

    def test_loads_pyproject_tool_table(self):
        (self.root / "chitty.toml").unlink()
        (self.root / "pyproject.toml").write_text(f"[tool.chitty]\n{PYPROJECT_CONFIG}")

        config = load_repo_config(self.root)

        self.assertEqual(config.default_context, "tasks")
        self.assertEqual(config.contexts["human"].prefix, "HUMAN")
        self.assertEqual(config.agent_command, "pi --chitty-{mode} {id}")

    def test_main_branch_defaults_and_loads_from_both_sources(self):
        for config_name, config_text in (
            ("chitty.toml", CONFIG),
            ("pyproject.toml", f"[tool.chitty]\n{PYPROJECT_CONFIG}"),
        ):
            with self.subTest(config_name=config_name):
                (self.root / "chitty.toml").unlink(missing_ok=True)
                (self.root / "pyproject.toml").unlink(missing_ok=True)
                path = self.root / config_name
                path.write_text(config_text)
                self.assertEqual(load_repo_config(self.root).main_branch, "main")
                path.write_text(
                    config_text.replace(
                        "autocommit = false", 'main_branch = "master"\nautocommit = false'
                    )
                )
                self.assertEqual(load_repo_config(self.root).main_branch, "master")

    def test_rejects_both_config_sources(self):
        (self.root / "pyproject.toml").write_text(f"[tool.chitty]\n{PYPROJECT_CONFIG}")

        with self.assertRaisesRegex(ChittyError, "both chitty.toml and pyproject.toml"):
            load_repo_config(self.root)

    def test_project_name_is_validated(self):
        text = CONFIG.replace(
            'default_context = "tasks"', 'default_context = "tasks"\nproject = "Bad Name"'
        )
        (self.root / "chitty.toml").write_text(text)
        with self.assertRaisesRegex(ChittyError, "lowercase"):
            load_repo_config(self.root)

    def test_unknown_keys_warn_and_load_from_both_sources(self):
        for config_name, config_text in (
            ("chitty.toml", CONFIG),
            ("pyproject.toml", f"[tool.chitty]\n{PYPROJECT_CONFIG}"),
        ):
            for version in ("99.0.0", CHITTY_VERSION, "0.0.0", None):
                with self.subTest(config_name=config_name, version=version):
                    config_module._WARNED_UNKNOWN_KEYS.clear()
                    (self.root / "chitty.toml").unlink(missing_ok=True)
                    config_path = self.root / config_name
                    text = config_text.replace(
                        f'chitty_version = "{CHITTY_VERSION}"',
                        (f'chitty_version = "{version}"\n' if version else "") + 'colour = "blue"',
                    )
                    text = text.replace('prefix = "TASK"', 'prefix = "TASK"\ncolour = true')
                    config_path.write_text(text)
                    stderr = io.StringIO()
                    with contextlib.redirect_stderr(stderr):
                        config = load_repo_config(self.root)
                        load_repo_config(self.root)

                    self.assertEqual(config.default_context, "tasks")
                    self.assertEqual(
                        stderr.getvalue(),
                        f"{config_path}: ignoring unknown configuration key(s) "
                        "colour, contexts.tasks.colour; check the spelling or upgrade Chitty\n",
                    )

    def test_agent_command_names_are_not_unknown(self):
        config_path = self.root / "chitty.toml"
        config_path.write_text(config_path.read_text() + '\n[agent_commands]\ncolour = "x"\n')
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            config = load_repo_config(self.root)
        self.assertEqual(config.agent_commands, {"colour": "x"})
        self.assertEqual(stderr.getvalue(), "")

    def test_non_table_contexts_is_still_rejected(self):
        config_path = self.root / "chitty.toml"
        text = config_path.read_text().split("[contexts.tasks]")[0]
        config_path.write_text(text + 'contexts = "not a table"\n')
        with self.assertRaisesRegex(ChittyError, "contexts"):
            load_repo_config(self.root)

    @settings(max_examples=examples(150))
    @given(
        st.sampled_from(["A", "B", "C", "bad"]),
        st.lists(st.sampled_from(["A", "B", "C", "bad"]), max_size=3),
        st.sampled_from(["A", "B", "C", "bad"]),
        st.lists(st.sampled_from(["A", "B", "C", "bad"]), max_size=3),
    )
    def test_context_prefixes_are_valid_and_unique(self, first, first_old, second, second_old):
        text = CONFIG.replace(
            'prefix = "TASK"', f'prefix = "{first}"\nold_prefixes = {first_old!r}'
        )
        text = text.replace(
            'prefix = "HUMAN"', f'prefix = "{second}"\nold_prefixes = {second_old!r}'
        )
        (self.root / "chitty.toml").write_text(text)
        prefixes = [first, *first_old, second, *second_old]
        invalid = {p for p in prefixes if not PREFIX_RE.fullmatch(p)}
        duplicates = {p for p in prefixes if prefixes.count(p) > 1}
        if invalid or duplicates:
            with self.assertRaises(ChittyError) as raised:
                load_repo_config(self.root)
            self.assertTrue(any(p in str(raised.exception) for p in invalid or duplicates))
        else:
            load_repo_config(self.root)

    @settings(max_examples=examples(300))
    @given(
        st.one_of(st.none(), st.sampled_from(["A", "B", "bad"])),
        st.one_of(st.none(), st.lists(st.sampled_from(["A", "B", "bad"]), max_size=2)),
        st.sampled_from([None, "tasks", "other", "missing"]),
        st.dictionaries(
            st.sampled_from(["tasks", "other"]),
            st.tuples(
                st.one_of(st.none(), st.sampled_from(["A", "B", "bad"])),
                st.one_of(st.none(), st.lists(st.sampled_from(["A", "B", "bad"]), max_size=2)),
            ),
        ),
    )
    def test_top_level_prefix_resolution(self, prefix, old, default, tables):
        lines = ["format = 1", "autocommit = false"]
        if prefix is not None:
            lines.append(f"prefix = {prefix!r}")
        if old is not None:
            lines.append(f"old_prefixes = {old!r}")
        if default is not None:
            lines.append(f"default_context = {default!r}")
        for name, (current, previous) in tables.items():
            lines.append(f"[contexts.{name}]")
            if current is not None:
                lines.append(f"prefix = {current!r}")
            if previous is not None:
                lines.append(f"old_prefixes = {previous!r}")
        (self.root / "chitty.toml").write_text("\n".join(lines) + "\n")
        effective = dict(tables)
        selected = default or "tasks"
        if prefix is not None and (selected in effective or selected == "tasks"):
            effective[selected] = (prefix, old or [])
        values = [
            p
            for current, previous in effective.values()
            for p in ([current] + (previous or []))
            if p is not None
        ]
        valid = (
            not (prefix is None and (old is not None or default is None))
            and selected in effective
            and all(current is not None for current, _ in effective.values())
            and all(PREFIX_RE.fullmatch(p) for p in values)
            and len(values) == len(set(values))
        )
        if not valid:
            with self.assertRaises(ChittyError):
                load_repo_config(self.root)
        else:
            config = load_repo_config(self.root)
            self.assertEqual(config.default_context, selected)
            for name, (current, previous) in effective.items():
                self.assertEqual(config.contexts[name].prefix, current)
                self.assertEqual(config.contexts[name].old_prefixes, previous or [])

    def test_top_level_prefix_errors_and_ignored_context_values(self):
        path = self.root / "chitty.toml"
        for text, message in (
            ("old_prefixes = []", "old_prefixes"),
            ("", "prefix"),
            ('prefix = "bad"', "prefix"),
            ('prefix = "A"\nold_prefixes = ["bad"]', "old_prefixes"),
        ):
            path.write_text(f"format = 1\nautocommit = false\n{text}\n")
            with self.subTest(text=text), self.assertRaisesRegex(ChittyError, message):
                load_repo_config(self.root)
        path.write_text(
            'format = 1\nautocommit = false\nprefix = "A"\n'
            "[contexts.tasks]\nprefix = 42\nold_prefixes = false\nreview = false\n"
        )
        context = load_repo_config(self.root).contexts["tasks"]
        self.assertEqual(context.prefix, "A")
        self.assertEqual(context.old_prefixes, [])
        self.assertFalse(context.review)

    def test_context_old_prefixes(self):
        path = self.root / "chitty.toml"
        path.write_text(CONFIG.replace('prefix = "TASK"', 'prefix = "TK"\nold_prefixes = ["TASK"]'))
        repo = Repo.open(self.root)
        self.assertEqual(repo.context("tasks").old_prefixes, ("TASK",))
        self.assertEqual(repo.context("human").old_prefixes, ())

    def test_rejections(self):
        cases = {
            "default_context 'nope'": CONFIG.replace('"tasks"', '"nope"', 1),
            "used by more than one": CONFIG.replace('"HUMAN"', '"TASK"'),
            "upper-case": CONFIG.replace('"HUMAN"', '"human"'),
            "autocommit": CONFIG.replace("autocommit = false", 'autocommit = "no"'),
            "archive": CONFIG.replace("autocommit = false", 'archive = "remove"'),
            "review": CONFIG.replace("autocommit = false", 'review = "sometimes"'),
            "contexts.human.review": CONFIG.replace(
                'prefix = "HUMAN"', 'prefix = "HUMAN"\nreview = "sometimes"'
            ),
            "format": CONFIG.replace("format = 1", "format = 2"),
            "invalid TOML": CONFIG + "[[[",
            "not allowed": CONFIG.replace("contexts.human", "contexts.archive"),
        }
        for reason, text in cases.items():
            with self.subTest(reason=reason):
                (self.root / "chitty.toml").write_text(text)
                with self.assertRaisesRegex(ChittyError, reason):
                    load_repo_config(self.root)


class TestFindRoot(RepoTestCase):
    def test_walks_up(self):
        nested = self.root / "a" / "b"
        nested.mkdir(parents=True)
        self.assertEqual(find_root(nested), self.root)

    def test_walks_up_to_pyproject_tool_table(self):
        (self.root / "chitty.toml").unlink()
        (self.root / "pyproject.toml").write_text(f"[tool.chitty]\n{PYPROJECT_CONFIG}")
        nested = self.root / "a" / "b"
        nested.mkdir(parents=True)

        self.assertEqual(find_root(nested), self.root)

    def test_ignores_pyproject_without_chitty_config(self):
        (self.root / "chitty.toml").unlink()
        (self.root / "pyproject.toml").write_text("[project]\nname = 'other'\n")

        with self.assertRaisesRegex(ChittyError, "chitty init"):
            find_root(self.root)

    def test_env_override(self):
        os.environ["CHITTY_ROOT"] = str(self.root)
        self.assertEqual(find_root(self.tmp), self.root)
        os.environ["CHITTY_ROOT"] = str(self.tmp)
        with self.assertRaisesRegex(ChittyError, "has no Chitty configuration"):
            find_root(self.root)

    def test_missing(self):
        with self.assertRaisesRegex(ChittyError, "chitty init"):
            find_root(self.tmp)


class TestUserContexts(RepoTestCase):
    def test_absent_file_is_empty(self):
        self.assertEqual(load_user_contexts().contexts, {})

    def test_loads(self):
        path = self.config_home / "chitty" / "contexts.toml"
        path.parent.mkdir(parents=True)
        path.write_text('[contexts.notes]\nrepo = "~/notes"\n')
        self.assertEqual(load_user_contexts().contexts["notes"].repo, "~/notes")
