import pytest

from chitty.config import chitty_data_path


def test_data_home_is_temporary(tmp_path_factory: pytest.TempPathFactory) -> None:
    assert chitty_data_path().resolve().is_relative_to(tmp_path_factory.getbasetemp().resolve())
