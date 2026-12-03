from hypothesis import given
from hypothesis import strategies as st

from chitty.run import session_model


@given(
    words=st.lists(st.text().filter(lambda word: not word.startswith("--model"))),
    selections=st.lists(
        st.tuples(
            st.integers(min_value=0),
            st.booleans(),
            st.text(min_size=1).filter(lambda word: not word.startswith("--")),
        )
    ),
)
def test_session_model_is_last_model_option(words, selections):
    entries = [
        (position % (len(words) + 1), index, equals, value)
        for index, (position, equals, value) in enumerate(selections)
    ]
    entries.sort()
    session = []
    for position in range(len(words) + 1):
        for _, _, equals, value in (entry for entry in entries if entry[0] == position):
            session.extend([f"--model={value}"] if equals else ["--model", value])
        if position < len(words):
            session.append(words[position])
    assert session_model(session) == (entries[-1][3] if entries else None)


def test_incomplete_options_and_option_like_values():
    assert session_model(["--model=first", "--model=", "--model"]) == "first"
    assert session_model(["--model", "--model=literal"]) == "--model=literal"
    assert session_model(["--model="]) is None
