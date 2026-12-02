import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "mutate.py"
_spec = importlib.util.spec_from_file_location("mutate_script", SCRIPT)
assert _spec is not None and _spec.loader is not None
module = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = module
_spec.loader.exec_module(module)


class FormatReportTest(unittest.TestCase):
    @given(
        st.lists(
            st.builds(
                module.Survivor,
                file=st.sampled_from(["a.py", "b.py", "c.py"]),
                line=st.integers(),
                name=st.text(alphabet="abc012", max_size=10),
                status=st.text(alphabet="xyz012", max_size=10),
                diff=st.text(),
            ),
            max_size=10,
        )
    )
    def test_format(self, survivors):
        report = module.format_report(survivors)
        if not survivors:
            self.assertEqual(report, "No surviving mutants.")
            return
        remainder = report
        for file in sorted({s.file for s in survivors}):
            prefix = f"## {file}\n\n"
            self.assertTrue(remainder.startswith(prefix))
            remainder = remainder[len(prefix) :]
            for survivor in sorted(
                (s for s in survivors if s.file == file), key=lambda s: (s.line, s.name)
            ):
                heading = f"### line {survivor.line}: {survivor.status}: {survivor.name}\n\n"
                self.assertTrue(remainder.startswith(heading))
                remainder = remainder[len(heading) :]
                fence, remainder = remainder.split("\n", 1)
                self.assertGreaterEqual(len(fence), 3)
                self.assertEqual(set(fence), {"`"})
                self.assertNotIn(fence, survivor.diff)
                block = survivor.diff + "\n" + fence + "\n"
                self.assertTrue(remainder.startswith(block))
                remainder = remainder[len(block) :]
                if remainder:
                    self.assertTrue(remainder.startswith("\n"))
                    remainder = remainder[1:]
        self.assertEqual(remainder, "")


class MutateScriptTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.write("Makefile", "install:\n\t@echo $(CURDIR) >> ../../install.log\n")
        self.write(
            "pyproject.toml",
            '[tool.mutmut]\nsource_paths = ["src/foo/"]\n'
            'pytest_add_cli_args_test_selection = ["tests/"]\n',
        )
        self.write("src/foo/__init__.py", "")
        self.write("src/foo/mod.py", "def add(a, b):\n    return a + b\n")
        self.write(
            "tests/test_mod.py",
            "import unittest\nfrom foo.mod import add\n\n"
            "class TestAdd(unittest.TestCase):\n"
            "    def test_add(self):\n        add(1, 2)\n",
        )
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "initial")

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, check=True, capture_output=True, text=True
        ).stdout

    def run_script(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT)],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_survivors(self):
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        reports = list((self.root / "tmp/mutate").glob("*.md"))
        self.assertEqual(len(reports), 1)
        self.assertEqual(result.stdout.strip(), str(reports[0]))
        report = reports[0].read_text()
        self.assertIn("## src/foo/mod.py", report)
        self.assertIn("### line 2: survived:", report)
        self.assertIn("-    return a + b", report)
        installs = (self.root / "install.log").read_text().splitlines()
        self.assertEqual(len(installs), 1)
        self.assertTrue(installs[0].startswith(str(self.root / ".worktrees/mutate-")))
        self.assertEqual(self.git("worktree", "list", "--porcelain").count("worktree "), 1)

    def test_unmutated_failure(self):
        self.write(
            "tests/test_mod.py",
            "import unittest\nclass TestAdd(unittest.TestCase):\n"
            "    def test_add(self):\n        self.fail()\n",
        )
        self.git("add", "tests/test_mod.py")
        self.git("commit", "--quiet", "-m", "fail")
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CalledProcessError", result.stderr)
        self.assertIn("mutmut', 'run'", result.stderr)
        self.assertFalse(list((self.root / "tmp/mutate").glob("*")))
        self.assertEqual(self.git("worktree", "list", "--porcelain").count("worktree "), 1)
