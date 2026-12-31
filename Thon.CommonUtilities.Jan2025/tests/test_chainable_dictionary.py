import ast
import copy
import json
import pickle
from pathlib import Path
from types import ModuleType

import pytest

import chainable_dictionary
import chainable_list
import multimap
from chainable_dictionary import ChainableDictionary

_AGES = ChainableDictionary({"ann": 31, "bob": 25, "cy": 40, "di": 25})

# --- it is a dict ---


def test_is_a_dict_and_equals_a_plain_dict() -> None:
    d = ChainableDictionary({"a": 1, "b": 2})

    assert isinstance(d, dict)
    assert d == {"a": 1, "b": 2}
    assert {"a": 1, "b": 2} == d  # noqa: SIM300 - exercises the reflected comparison


def test_inherited_behaviour_is_unchanged() -> None:
    d = ChainableDictionary({"a": 1})

    d["b"] = 2
    d.update({"c": 3})
    d.setdefault("d", 4)

    assert list(d) == ["a", "b", "c", "d"]
    assert d.pop("a") == 1
    with pytest.raises(KeyError):
        d["missing"]


def test_none_keys_and_values_are_accepted_like_any_other() -> None:
    d = ChainableDictionary[str | None, int | None]()

    d[None] = None
    d["x"] = None

    assert d == {None: None, "x": None}


def test_is_unhashable_like_a_dict() -> None:
    with pytest.raises(TypeError):
        hash(ChainableDictionary({"a": 1}))


def test_json_deepcopy_and_pickle_round_trip() -> None:
    d = ChainableDictionary({"a": [1]})

    assert json.dumps(d) == '{"a": [1]}'
    deep = copy.deepcopy(d)
    assert type(deep) is ChainableDictionary
    assert deep == d
    assert deep["a"] is not d["a"]
    assert type(pickle.loads(pickle.dumps(d))) is ChainableDictionary  # noqa: S301 - our own data


# --- operations that keep the type ---


def test_copy_returns_an_independent_chainable_dictionary() -> None:
    d = ChainableDictionary({"a": 1})

    duplicate = d.copy()
    duplicate["b"] = 2

    assert type(duplicate) is ChainableDictionary
    assert d == {"a": 1}
    assert type(copy.copy(d)) is ChainableDictionary


def test_or_operators_return_a_chainable_dictionary() -> None:
    d = ChainableDictionary({"a": 1, "b": 2})

    assert type(d | {"b": 9, "c": 3}) is ChainableDictionary
    assert d | {"b": 9, "c": 3} == {"a": 1, "b": 9, "c": 3}
    assert type({"x": 0} | d) is ChainableDictionary
    assert {"a": 0, "z": 0} | d == {"a": 1, "z": 0, "b": 2}
    assert d == {"a": 1, "b": 2}


def test_in_place_or_modifies_and_keeps_the_type() -> None:
    d = ChainableDictionary({"a": 1})

    d |= {"b": 2}

    assert type(d) is ChainableDictionary
    assert d == {"a": 1, "b": 2}


def test_fromkeys_returns_a_chainable_dictionary() -> None:
    assert type(ChainableDictionary.fromkeys(["a", "b"], 0)) is ChainableDictionary


# --- from_items ---


def test_from_items_maps_key_to_item() -> None:
    result = ChainableDictionary.from_items(["apple", "kiwi"], len)

    assert type(result) is ChainableDictionary
    assert result == {5: "apple", 4: "kiwi"}


def test_from_items_with_value_selector() -> None:
    result = ChainableDictionary.from_items(["apple", "kiwi"], lambda s: s[0], len)

    assert result == {"a": 5, "k": 4}


def test_from_items_rejects_duplicate_keys() -> None:
    with pytest.raises(ValueError, match="duplicate key"):
        ChainableDictionary.from_items(["apple", "avocado"], lambda s: s[0])


def test_from_items_of_empty_input_is_empty() -> None:
    assert ChainableDictionary.from_items([], str) == {}


# --- reading ---


def test_contains_key_and_contains_value() -> None:
    assert _AGES.contains_key("ann")
    assert not _AGES.contains_key("zed")
    assert _AGES.contains_value(40)
    assert not _AGES.contains_value(99)


def test_contains_value_works_with_unhashable_values() -> None:
    d = ChainableDictionary({"a": [1, 2]})

    assert d.contains_value([1, 2])
    assert not d.contains_value([3])


def test_first_and_last_without_predicate() -> None:
    assert _AGES.first() == ("ann", 31)
    assert _AGES.last() == ("di", 25)


def test_first_and_last_with_predicate() -> None:
    assert _AGES.first(lambda k, v: v == 25) == ("bob", 25)
    assert _AGES.last(lambda k, v: v == 25) == ("di", 25)


def test_first_and_last_default_when_nothing_matches() -> None:
    assert _AGES.first(lambda k, v: v > 100) is None
    assert _AGES.first(lambda k, v: v > 100, default=("none", 0)) == ("none", 0)
    assert ChainableDictionary[str, int]().last(default="empty") == "empty"


def test_any_and_all() -> None:
    assert _AGES.any(lambda k, v: v > 35)
    assert not _AGES.any(lambda k, v: v > 50)
    assert _AGES.all(lambda k, v: v >= 25)
    assert not _AGES.all(lambda k, v: v > 25)


def test_any_is_false_and_all_is_true_when_empty() -> None:
    empty = ChainableDictionary[str, int]()

    assert not empty.any(lambda k, v: True)
    assert empty.all(lambda k, v: False)


def test_min_by_and_max_by_return_the_entry_and_the_first_of_ties() -> None:
    assert _AGES.min_by(lambda k, v: v) == ("bob", 25)
    assert _AGES.max_by(lambda k, v: v) == ("cy", 40)
    assert _AGES.max_by(lambda k, v: len(k)) == ("ann", 31)


def test_min_by_and_max_by_raise_on_empty() -> None:
    with pytest.raises(ValueError, match="empty"):
        ChainableDictionary[str, int]().min_by(lambda k, v: v)
    with pytest.raises(ValueError, match="empty"):
        ChainableDictionary[str, int]().max_by(lambda k, v: v)


def test_min_by_and_max_by_reject_a_none_selection() -> None:
    d = ChainableDictionary({"a": 1, "b": None})

    with pytest.raises(ValueError, match="None key"):
        d.min_by(lambda k, v: v)  # type: ignore[arg-type, return-value]
    with pytest.raises(ValueError, match="None key"):
        d.max_by(lambda k, v: v)  # type: ignore[arg-type, return-value]


# --- transforming ---


def test_filter_variants_keep_order_and_return_new_dictionaries() -> None:
    by_both = _AGES.filter(lambda k, v: v == 25 or k == "cy")
    by_key = _AGES.filter_keys(lambda k: len(k) == 2)
    by_value = _AGES.filter_values(lambda v: v > 30)

    assert type(by_both) is ChainableDictionary
    assert list(by_both.items()) == [("bob", 25), ("cy", 40), ("di", 25)]
    assert by_key == {"cy": 40, "di": 25}
    assert by_value == {"ann": 31, "cy": 40}
    assert len(_AGES) == 4


def test_partition_splits_in_order() -> None:
    young, old = _AGES.partition(lambda k, v: v < 30)

    assert list(young) == ["bob", "di"]
    assert list(old) == ["ann", "cy"]
    assert type(young) is ChainableDictionary
    assert type(old) is ChainableDictionary


def test_map_returns_a_plain_list() -> None:
    result = _AGES.map(lambda k, v: f"{k}:{v}")

    assert type(result) is list
    assert result == ["ann:31", "bob:25", "cy:40", "di:25"]


def test_map_values_keeps_keys_and_order() -> None:
    result = _AGES.map_values(lambda v: v * 2)

    assert type(result) is ChainableDictionary
    assert list(result.items()) == [("ann", 62), ("bob", 50), ("cy", 80), ("di", 50)]


def test_map_keys_keeps_values_and_order() -> None:
    result = _AGES.map_keys(str.upper)

    assert type(result) is ChainableDictionary
    assert list(result.items()) == [("ANN", 31), ("BOB", 25), ("CY", 40), ("DI", 25)]


def test_map_keys_rejects_collisions() -> None:
    with pytest.raises(ValueError, match="duplicate key"):
        _AGES.map_keys(len)


def test_transforms_of_an_empty_dictionary_are_empty() -> None:
    empty = ChainableDictionary[str, int]()

    assert empty.filter(lambda k, v: True) == {}
    assert empty.map(lambda k, v: v) == []
    assert empty.map_values(str) == {}
    assert empty.order_by(lambda k, v: v) == {}
    assert empty.partition(lambda k, v: True) == ({}, {})


# --- order_by ---


def test_order_by_value_ascending_is_stable() -> None:
    result = _AGES.order_by(lambda k, v: v)

    assert type(result) is ChainableDictionary
    assert list(result) == ["bob", "di", "ann", "cy"]


def test_order_by_descending_is_stable() -> None:
    result = _AGES.order_by(lambda k, v: v, descending=True)

    assert list(result) == ["cy", "ann", "bob", "di"]


def test_order_by_can_use_the_key() -> None:
    assert list(_AGES.order_by(lambda k, v: k, descending=True)) == ["di", "cy", "bob", "ann"]


def test_order_by_does_not_modify_the_original() -> None:
    _AGES.order_by(lambda k, v: v)

    assert list(_AGES) == ["ann", "bob", "cy", "di"]


def test_order_by_rejects_none_unless_na_position_is_given() -> None:
    d = ChainableDictionary({"a": 2, "b": None, "c": 1})

    with pytest.raises(ValueError, match="None key"):
        d.order_by(lambda k, v: v)  # type: ignore[arg-type, return-value]
    assert list(d.order_by(lambda k, v: v, na_position="first")) == ["b", "c", "a"]
    assert list(d.order_by(lambda k, v: v, na_position="last")) == ["c", "a", "b"]
    assert list(d.order_by(lambda k, v: v, descending=True, na_position="last")) == ["a", "c", "b"]


# --- merge, except_keys, intersect_keys ---


def test_merge_other_wins_by_default_and_original_positions_are_kept() -> None:
    d = ChainableDictionary({"a": 1, "b": 2})

    result = d.merge({"b": 20, "c": 30})

    assert type(result) is ChainableDictionary
    assert list(result.items()) == [("a", 1), ("b", 20), ("c", 30)]
    assert d == {"a": 1, "b": 2}


def test_merge_with_resolver_only_resolves_conflicts() -> None:
    calls: list[tuple[str, int, int]] = []

    def resolve(key: str, mine: int, theirs: int) -> int:
        calls.append((key, mine, theirs))
        return mine + theirs

    result = ChainableDictionary({"a": 1, "b": 2}).merge({"b": 20, "c": 30}, resolve)

    assert result == {"a": 1, "b": 22, "c": 30}
    assert calls == [("b", 2, 20)]


def test_merge_accepts_any_mapping() -> None:
    from types import MappingProxyType

    assert ChainableDictionary({"a": 1}).merge(MappingProxyType({"b": 2})) == {"a": 1, "b": 2}


def test_except_keys_and_intersect_keys_keep_order_and_ignore_unknown_keys() -> None:
    assert list(_AGES.except_keys(["bob", "zed"])) == ["ann", "cy", "di"]
    assert list(_AGES.intersect_keys(["di", "ann", "zed"])) == ["ann", "di"]
    assert _AGES.except_keys([]) == _AGES
    assert _AGES.intersect_keys([]) == {}


def test_except_and_intersect_return_independent_dictionaries() -> None:
    result = _AGES.except_keys([])

    result["new"] = 1

    assert "new" not in _AGES
    assert type(result) is ChainableDictionary


# --- modifying ---


def test_add_rejects_an_existing_key_and_changes_nothing() -> None:
    d = ChainableDictionary({"a": 1})

    d.add("b", 2)
    with pytest.raises(ValueError, match="already exists"):
        d.add("a", 99)

    assert d == {"a": 1, "b": 2}


def test_try_add() -> None:
    d = ChainableDictionary({"a": 1})

    assert d.try_add("b", 2) is True
    assert d.try_add("a", 99) is False
    assert d == {"a": 1, "b": 2}


def test_remove_never_raises() -> None:
    d = ChainableDictionary({"a": 1})

    assert d.remove("a") is True
    assert d.remove("a") is False
    assert d == {}


def test_remove_where_returns_the_count() -> None:
    d = ChainableDictionary(_AGES)

    removed = d.remove_where(lambda k, v: v == 25)

    assert removed == 2
    assert list(d) == ["ann", "cy"]
    assert d.remove_where(lambda k, v: False) == 0


def test_get_or_add_calls_the_factory_only_when_absent() -> None:
    d = ChainableDictionary({"a": 1})
    calls: list[str] = []

    def factory(key: str) -> int:
        calls.append(key)
        return len(key)

    assert d.get_or_add("a", factory) == 1
    assert d.get_or_add("bbb", factory) == 3
    assert d == {"a": 1, "bbb": 3}
    assert calls == ["bbb"]


def test_get_or_add_adds_nothing_if_the_factory_raises() -> None:
    d = ChainableDictionary[str, int]()

    def failing(key: str) -> int:
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        d.get_or_add("a", failing)

    assert d == {}


def test_get_or_add_supports_the_grouping_idiom() -> None:
    groups = ChainableDictionary[str, list[int]]()

    for word_length in [1, 2, 1]:
        groups.get_or_add("k", lambda key: []).append(word_length)

    assert groups == {"k": [1, 2, 1]}


def test_add_or_update_adds_then_updates_and_returns_the_stored_value() -> None:
    d = ChainableDictionary[str, int]()

    assert d.add_or_update("a", 1, lambda k, v: v + 10) == 1
    assert d.add_or_update("a", 1, lambda k, v: v + 10) == 11
    assert d == {"a": 11}


# --- design guard ---


def _modules_imported_by(module: ModuleType) -> set[str]:
    source = Path(module.__file__ or "").read_text(encoding="utf-8")
    imported: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported.add(node.module)
    return imported


def test_modules_are_independent() -> None:
    """None of chainable_dictionary, chainable_list and multimap may import another, so a circular import is impossible."""
    assert "chainable_list" not in _modules_imported_by(chainable_dictionary)
    assert "multimap" not in _modules_imported_by(chainable_dictionary)
    assert "chainable_dictionary" not in _modules_imported_by(multimap)
    assert "chainable_dictionary" not in _modules_imported_by(chainable_list)
