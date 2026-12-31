import importlib

import pytest

import jgh_data_roots


@pytest.fixture(autouse=True)
def _restore_module() -> object:
    yield
    importlib.reload(jgh_data_roots)


def test_defaults_to_the_original_developer_machine_location(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ZSUN_STUFF_ROOT", raising=False)
    module = importlib.reload(jgh_data_roots)
    assert module.DIRPATH_FROM_DAVEK_ROOT == "C:/Users/johng/holding_pen/StuffForZsun/!StuffFromDaveK/live_data/"
    assert module.DIRPATH_STUFF_BY_JGH_ROOT == "C:/Users/johng/holding_pen/StuffForZsun/!StuffFromDaveK_byJgh/"


def test_environment_variable_relocates_both_roots(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ZSUN_STUFF_ROOT", "D:\\data\\zsun\\")
    module = importlib.reload(jgh_data_roots)
    assert module.DIRPATH_FROM_DAVEK_ROOT == "D:/data/zsun/!StuffFromDaveK/live_data/"
    assert module.DIRPATH_STUFF_BY_JGH_ROOT == "D:/data/zsun/!StuffFromDaveK_byJgh/"
