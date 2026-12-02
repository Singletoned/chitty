import tomllib

from hypothesis import example, given

from chitty.config import CHITTY_VERSION, load_repo_config
from chitty.store import upgrade_config
from tests.config_strategies import valid_configs
from tests.support import RepoTestCase


class TestUpgradeConfig(RepoTestCase):
    @given(valid_configs())
    def test_upgrade_moves_prefix_to_top_level(self, case):
        text, pyproject = case
        path = self.root / ("pyproject.toml" if pyproject else "chitty.toml")
        (self.root / ("chitty.toml" if pyproject else "pyproject.toml")).unlink(missing_ok=True)
        path.write_text(text)
        config = load_repo_config(self.root)
        selected = config.contexts[config.default_context]
        updated = upgrade_config(text, pyproject, "example", config)
        path.write_text(updated)
        result = load_repo_config(self.root)
        data = tomllib.loads(text)
        new_data = tomllib.loads(updated)
        old = data["tool"]["chitty"] if pyproject else data
        new = new_data["tool"]["chitty"] if pyproject else new_data
        self.assertEqual(new["prefix"], selected.prefix)
        self.assertEqual(
            result.contexts[result.default_context].old_prefixes, selected.old_prefixes
        )
        self.assertEqual(new.get("contexts"), old.get("contexts"))
        self.assertEqual(upgrade_config(updated, pyproject, "example", result), updated)

    @example(
        (
            (
                '[tool.chitty] # settings\nformat = 1\ndefault_context = "tasks"\n'
                'autocommit = false\n[tool.chitty.contexts.tasks]\nprefix = "TASK"\n'
            ),
            True,
        )
    )
    @example(
        (
            (
                'format = 1\ndefault_context = "tasks"\nautocommit = false\n'
                'chitty_version = "0.4.2" # old\n[contexts.tasks]\nprefix = "TASK"\n'
            ),
            False,
        )
    )
    @example(
        (
            (
                'format = 1\ndefault_context = "tasks"\nautocommit = false\n'
                'contexts = { tasks = { prefix = "TASK" } }'
            ),
            False,
        )
    )
    @given(valid_configs())
    def test_upgrade_keeps_old_config(self, case):
        text, pyproject = case
        for name in ("chitty.toml", "pyproject.toml"):
            (self.root / name).unlink(missing_ok=True)
        path = self.root / ("pyproject.toml" if pyproject else "chitty.toml")
        path.write_text(text)
        config = load_repo_config(self.root)
        updated = upgrade_config(text, pyproject, "example", config)
        path.write_text(updated)
        new_config = load_repo_config(self.root)
        old_data = tomllib.loads(text)
        new_data = tomllib.loads(updated)
        old_settings = old_data["tool"]["chitty"] if pyproject else old_data
        new_settings = new_data["tool"]["chitty"] if pyproject else new_data
        old_settings.pop("chitty_version", None)
        self.assertEqual(new_settings["chitty_version"], CHITTY_VERSION)

        def contains(old, new):
            for key, value in old.items():
                self.assertIn(key, new)
                if isinstance(value, dict):
                    contains(value, new[key])
                else:
                    self.assertEqual(value, new[key])

        contains(old_data, new_data)
        self.assertEqual(upgrade_config(updated, pyproject, "example", new_config), updated)
