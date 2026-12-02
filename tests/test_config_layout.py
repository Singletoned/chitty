import re
import tomllib
from collections import Counter

from hypothesis import given
from hypothesis import strategies as st

from chitty.config import CONFIG_LAYOUT, load_repo_config
from chitty.store import init_repo, standard_layout
from tests.config_strategies import valid_configs
from tests.support import RepoTestCase


class TestStandardLayout(RepoTestCase):
    @given(valid_configs(), st.sampled_from(["work_model", "archive", "setup"]), st.booleans())
    def test_layout_keeps_config(self, case, commented_key, crlf):
        text, pyproject = case
        start = text.index("\n", text.index("[tool.chitty]")) + 1 if pyproject else 0
        text = (
            text[:start]
            + f'# note\n# {commented_key} = "example"\n\n'
            + 'unknown = [\n  "value",\n]\n'
            + text[start:]
        )
        if crlf:
            text = text.replace("\n", "\r\n")
            start = text.index("\n", text.index("[tool.chitty]")) + 1 if pyproject else 0
        table = re.search(r"(?m)^\[", text[start:])
        boundary = start + table.start() if table else len(text)
        before, after = text[:start], text[boundary:]
        result = standard_layout(text, pyproject)
        self.assertTrue(result.startswith(before))
        self.assertTrue(result.endswith(after))
        self.assertEqual(tomllib.loads(result), tomllib.loads(text))

        def comments(s):
            return Counter(line for line in s.splitlines() if line.lstrip().startswith("#"))

        self.assertEqual(comments(result), comments(text))
        order = {key: i for i, key in enumerate(k for group in CONFIG_LAYOUT for k in group)}
        section = result[start : len(result) - len(after) if after else len(result)]
        keys = []
        for line in section.splitlines():
            match = re.match(r"^\s*(?:#\s*)?([\w-]+)\s*=", line)
            if match and match.group(1) in order:
                keys.append(order[match.group(1)])
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(standard_layout(result, pyproject), result)
        for name in ("chitty.toml", "pyproject.toml"):
            (self.root / name).unlink(missing_ok=True)
        (self.root / ("pyproject.toml" if pyproject else "chitty.toml")).write_text(result)
        load_repo_config(self.root)

    def test_comments_and_unknown_keys_keep_their_order(self):
        text = (
            '# ordinary\n"format" = 1\nz.part = 2\n'
            '# archive = "move"\n# format = 1\n# trailing\n[table]\nx = 1\n'
        )
        expected = (
            '# format = 1\n\n# archive = "move"\n\n'
            '# ordinary\n"format" = 1\nz.part = 2\n# trailing\n\n[table]\nx = 1\n'
        )
        self.assertEqual(standard_layout(text, False), expected)
        self.assertEqual(standard_layout(expected, False), expected)

    def test_init_restores_shuffled_fresh_config(self):
        path = self.root / "chitty.toml"
        path.unlink()
        init_repo(self.root, False, None)
        fresh = path.read_text()
        self.assertEqual(standard_layout(fresh, False), fresh)
        section, tables = fresh.split("[", 1)
        path.write_text(
            "\n".join(reversed([line for line in section.splitlines() if line])) + "\n\n[" + tables
        )
        init_repo(self.root, False, None)
        self.assertEqual(path.read_text(), fresh)
