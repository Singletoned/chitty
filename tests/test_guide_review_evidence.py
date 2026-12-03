from pathlib import Path


def test_readme_review_example_uses_a_real_newline():
    """The README's review example uses `$'...'` so its newline escape is real, giving one line
    per criterion as review notes need.
    """
    readme = Path(__file__).parents[1] / "README.md"
    text = readme.read_text()
    example = next(line for line in text.splitlines() if "chitty edit 1 -s done --note" in line)
    assert "$'Reviewed: ready to merge.\\n1: pass" in example
    assert '"Reviewed: ready to merge.\\n1: pass' not in example
