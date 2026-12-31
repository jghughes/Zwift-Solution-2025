import importlib

import pytest

import zsun_data_root_folders


@pytest.fixture(autouse=True)
def _restore_module() -> object:
    yield
    importlib.reload(zsun_data_root_folders)


def test_defaults_to_the_original_developer_machine_location(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ZSUN_STUFF_ROOT", raising=False)
    module = importlib.reload(zsun_data_root_folders)
    assert module.DIRPATH_FROM_DAVEK_ROOT == "C:/Users/johng/holding_pen/StuffForZsun/!StuffFromDaveK/live_data/"
    assert module.DIRPATH_STUFF_BY_JGH_ROOT == "C:/Users/johng/holding_pen/StuffForZsun/!StuffFromDaveK_byJgh/"


def test_environment_variable_relocates_both_roots(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ZSUN_STUFF_ROOT", "D:\\data\\zsun\\")
    module = importlib.reload(zsun_data_root_folders)
    assert module.DIRPATH_FROM_DAVEK_ROOT == "D:/data/zsun/!StuffFromDaveK/live_data/"
    assert module.DIRPATH_STUFF_BY_JGH_ROOT == "D:/data/zsun/!StuffFromDaveK_byJgh/"
