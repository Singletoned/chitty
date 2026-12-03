from hypothesis import given
from hypothesis import strategies as st
from markdown_it import MarkdownIt

from chitty.markdown import escape_literal_asterisks
from tests.test_formatters import run_formatter

PARSER = MarkdownIt("commonmark")
ALPHABET = "*_\\`/.<>[]()!#- \t\n1abé"


def shape(text: str) -> str:
    return PARSER.render(text).replace("<em>", "*").replace("</em>", "*")


@given(st.text(alphabet=ALPHABET))
def test_shape_and_idempotence(text: str) -> None:
    """Escaping keeps the rendered text, showing would-be emphasis as literal asterisks, and
    escaping twice changes nothing.
    """
    escaped = escape_literal_asterisks(text)
    assert shape(escaped) == shape(text)
    assert escape_literal_asterisks(escaped) == escaped


@given(st.text(alphabet=ALPHABET.replace("_", "")))
def test_no_emphasis_without_underscores(text: str) -> None:
    """After escaping, asterisks never render as emphasis, so globs and literal stars survive."""
    assert "<em>" not in PARSER.render(escape_literal_asterisks(text))


def test_examples(subtests) -> None:
    """Literal asterisks are escaped, while bold, code spans, autolinks and existing escapes are
    left alone.
    """
    examples = {
        "files/*.jpg and c/*.png": r"files/\*.jpg and c/\*.png",
        "x `a*b` <http://x/*>": "x `a*b` <http://x/*>",
        "**bold** and *em*": r"**bold** and \*em\*",
        "**_*_": r"\*\*_\*_",
        r"a\*b": r"a\*b",
    }
    for text, expected in examples.items():
        with subtests.test(text=text):
            assert escape_literal_asterisks(text) == expected


def test_prettier(subtests) -> None:
    """Prettier leaves escaped text unchanged, so formatting a ticket never undoes the escapes."""
    for text in ("files/*.jpg and c/*.png", "a * b and c `*` d", r"a \* b and c * d"):
        with subtests.test(text=text):
            escaped = escape_literal_asterisks(text) + "\n"
            assert run_formatter("prettier", escaped) == escaped
