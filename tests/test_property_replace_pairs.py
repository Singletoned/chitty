import re
import unittest

from hypothesis import given
from hypothesis import strategies as st

from chitty.errors import ChittyError
from chitty.store import replace_pairs

PART = st.text(alphabet="abcXYZ.*+?[]()\\1", min_size=1, max_size=12)
SPACE = st.text(alphabet=" \t\n", min_size=1, max_size=5)
NEW = st.text(alphabet="abc\\1 ", max_size=20)


class TestReplacePairs(unittest.TestCase):
    @given(PART, PART, SPACE, SPACE, NEW)
    def test_rewrapped_literal_replacement(self, left, right, original_space, wrapped_space, new):
        old = left + original_space + right
        wrapped = left + wrapped_space + right
        text = "<" + wrapped + ">"
        pattern = r"\s+".join(re.escape(part) for part in re.split(r"\s+", old))
        matches = list(re.finditer(pattern, text))
        self.assertEqual([(m.start(), m.end()) for m in matches], [(1, 1 + len(wrapped))])
        self.assertEqual(replace_pairs(text, [(old, new)]), "<" + new + ">")

    @given(PART, PART, NEW)
    def test_exact_precedence(self, left, right, new):
        old = left + " " + right
        variant = left + "\n  " + right
        self.assertEqual(replace_pairs(old + "|" + variant, [(old, new)]), new + "|" + variant)

    @given(PART, PART, st.integers(min_value=0, max_value=5).filter(lambda n: n != 1))
    def test_flexible_refusals(self, left, right, count):
        old = left + " " + right
        text = "|".join([left + "\n" + right] * count)
        with self.assertRaisesRegex(ChittyError, rf"found {count} of "):
            replace_pairs(text, [(old, "x")])

    @given(st.sampled_from([" a b", "a b ", " ", "\t\n", "word"]))
    def test_boundary_and_whitespace_only_are_exact_only(self, old):
        with self.assertRaisesRegex(ChittyError, "found 0 of "):
            replace_pairs("a\nb", [(old, "x")])

    @given(PART, PART, NEW)
    def test_ordered_wrapped_pairs(self, left, right, new):
        old = left + " " + right
        wrapped = left + "\n" + right
        self.assertEqual(replace_pairs("seed", [("seed", wrapped), (old, new)]), new)
        with self.assertRaisesRegex(ChittyError, "found 2 of "):
            replace_pairs("seed", [("seed", wrapped + "|" + wrapped), (old, new)])
