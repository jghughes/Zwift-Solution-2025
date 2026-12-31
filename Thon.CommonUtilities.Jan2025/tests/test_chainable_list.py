import ast
import copy
import json
import pickle
from pathlib import Path
from types import ModuleType

import pytest

import chainable_list
import multimap
from chainable_list import ChainableList
from multimap import Multimap

# --- it is a list ---


def test_is_a_list_and_equals_a_plain_list() -> None:
    items = ChainableList([1, 2, 3])

    assert isinstance(items, list)
    assert items == [1, 2, 3]
    assert [1, 2, 3] == items  # noqa: SIM300 - exercises the reflected comparison


def test_inherited_mutators_are_unchanged() -> None:
    items = ChainableList([3, 1])

    items.append(2)
    items.extend([5])
    items.sort()

    assert items == [1, 2, 3, 5]


def test_none_items_are_accepted_like_any_other_item() -> None:
    items = ChainableList[int | None]()

    items.append(None)
    items.extend([None, 1])
    items += [None]

    assert items == [None, None, 1, None]
    assert ChainableList([None, 2]) == [None, 2]


def test_is_unhashable_like_a_list() -> None:
    with pytest.raises(TypeError):
        hash(ChainableList([1]))


def test_json_deepcopy_and_pickle_round_trip() -> None:
    items = ChainableList([1, 2])

    assert json.dumps(items) == "[1, 2]"
    assert type(copy.deepcopy(items)) is ChainableList
    assert type(pickle.loads(pickle.dumps(items))) is ChainableList  # noqa: S301 - our own data


# --- JSON round trip ---


def test_json_round_trip_preserves_mixed_json_types() -> None:
    items = ChainableList([1, "a", None, [2, 3], {"k": 1.5}, True])

    text = json.dumps(items)
    restored = ChainableList(json.loads(text))

    assert text == '[1, "a", null, [2, 3], {"k": 1.5}, true]'
    assert type(restored) is ChainableList
    assert restored == items
    assert restored is not items


def test_json_round_trip_of_empty_list() -> None:
    text = json.dumps(ChainableList[int]())

    assert text == "[]"
    assert ChainableList(json.loads(text)) == []


# --- operations keep the ChainableList type ---


def test_slice_returns_chainable_list_and_index_returns_item() -> None:
    items = ChainableList([1, 2, 3])

    assert type(items[:2]) is ChainableList
    assert items[:2] == [1, 2]
    assert items[-1] == 3
    assert type(items[::-1]) is ChainableList
    assert items[::-1] == [3, 2, 1]


def test_index_out_of_range_still_raises() -> None:
    with pytest.raises(IndexError):
        _ = ChainableList([1])[5]


def test_add_returns_chainable_list_and_does_not_modify_operands() -> None:
    left = ChainableList([1])
    right = [2]

    result = left + right

    assert type(result) is ChainableList
    assert result == [1, 2]
    assert left == [1]
    assert right == [2]


def test_inplace_add_modifies_and_keeps_type() -> None:
    items = ChainableList([1])

    items += [2]

    assert type(items) is ChainableList
    assert items == [1, 2]


def test_mul_and_rmul_return_chainable_list() -> None:
    items = ChainableList([1, 2])

    assert type(items * 2) is ChainableList
    assert items * 2 == [1, 2, 1, 2]
    assert type(2 * items) is ChainableList
    assert 2 * items == [1, 2, 1, 2]


def test_copy_returns_independent_chainable_list() -> None:
    items = ChainableList([1, 2])

    clone = items.copy()
    clone.append(3)

    assert type(clone) is ChainableList
    assert items == [1, 2]


def test_derived_class_is_preserved_by_slice_add_and_copy() -> None:
    class Derived(ChainableList[int]):
        pass

    items = Derived([1, 2, 3])

    assert type(items[:2]) is Derived
    assert type(items + [4]) is Derived  # noqa: RUF005 - exercises __add__
    assert type(items.copy()) is Derived


# --- first and last ---


def test_first_and_last_return_items() -> None:
    items = ChainableList([1, 2, 3])

    assert items.first() == 1
    assert items.last() == 3


def test_first_and_last_of_empty_return_none_or_default() -> None:
    empty = ChainableList[int]()

    assert empty.first() is None
    assert empty.last() is None
    assert empty.first(default=0) == 0
    assert empty.last(default=-1) == -1


def test_first_returns_a_none_item_rather_than_the_default() -> None:
    assert ChainableList([None, 1]).first(default="default") is None


def test_first_and_last_with_a_predicate() -> None:
    items = ChainableList([1, 2, 3, 4, 5])

    assert items.first(lambda x: x % 2 == 0) == 2
    assert items.last(lambda x: x % 2 == 0) == 4


def test_first_and_last_with_a_predicate_that_matches_nothing_return_none_or_default() -> None:
    items = ChainableList([1, 3])

    assert items.first(lambda x: x > 10) is None
    assert items.last(lambda x: x > 10) is None
    assert items.first(lambda x: x > 10, default=-1) == -1
    assert items.last(lambda x: x > 10, default=-1) == -1


def test_default_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        ChainableList[int]().first(None, 0)  # type: ignore[call-overload]


# --- take and skip ---


def test_take_and_skip() -> None:
    items = ChainableList([1, 2, 3, 4])

    assert items.take(2) == [1, 2]
    assert items.skip(2) == [3, 4]
    assert type(items.take(2)) is ChainableList
    assert type(items.skip(2)) is ChainableList


def test_take_and_skip_beyond_length() -> None:
    items = ChainableList([1, 2])

    assert items.take(10) == [1, 2]
    assert items.skip(10) == []
    assert items.take(0) == []
    assert items.skip(0) == [1, 2]


def test_take_and_skip_reject_negative_count() -> None:
    items = ChainableList([1, 2])

    with pytest.raises(ValueError, match="count must not be negative"):
        items.take(-1)
    with pytest.raises(ValueError, match="count must not be negative"):
        items.skip(-1)


def test_take_and_skip_do_not_modify_the_list() -> None:
    items = ChainableList([1, 2, 3])

    items.take(1)
    items.skip(1)

    assert items == [1, 2, 3]


# --- map, filter, partition ---


def test_map_returns_new_chainable_list_of_results() -> None:
    items = ChainableList([1, 2, 3])

    result = items.map(str)

    assert type(result) is ChainableList
    assert result == ["1", "2", "3"]
    assert items == [1, 2, 3]


def test_filter_keeps_matching_items_in_order() -> None:
    items = ChainableList([1, 2, 3, 4])

    result = items.filter(lambda x: x % 2 == 0)

    assert type(result) is ChainableList
    assert result == [2, 4]
    assert items == [1, 2, 3, 4]


def test_partition_splits_in_order_and_keeps_every_item() -> None:
    items = ChainableList([1, 2, 3, 4, 5])

    matching, remaining = items.partition(lambda x: x % 2 == 1)

    assert matching == [1, 3, 5]
    assert remaining == [2, 4]
    assert type(matching) is ChainableList
    assert type(remaining) is ChainableList
    assert items == [1, 2, 3, 4, 5]


# --- distinct ---


def test_distinct_keeps_first_occurrence_and_order() -> None:
    items = ChainableList([3, 1, 3, 2, 1])

    result = items.distinct()

    assert type(result) is ChainableList
    assert result == [3, 1, 2]
    assert items == [3, 1, 3, 2, 1]


def test_distinct_with_key() -> None:
    items = ChainableList(["apple", "avocado", "banana", "blueberry", "cherry"])

    assert items.distinct(key=lambda s: s[0]) == ["apple", "banana", "cherry"]


def test_distinct_keeps_a_single_none() -> None:
    assert ChainableList([None, 1, None]).distinct() == [None, 1]


def test_distinct_of_unhashable_items_without_key_raises() -> None:
    with pytest.raises(TypeError):
        ChainableList([[1], [1]]).distinct()


def test_distinct_of_unhashable_items_with_key() -> None:
    assert ChainableList([[1], [1], [2]]).distinct(key=tuple) == [[1], [2]]


# --- flatten ---


def test_flatten_one_level_only() -> None:
    items: ChainableList[list[object]] = ChainableList([[1, 2], [], [3, [4]]])

    result = items.flatten()

    assert type(result) is ChainableList
    assert result == [1, 2, 3, [4]]


def test_flatten_accepts_any_iterables() -> None:
    assert ChainableList([(1, 2), range(3)]).flatten() == [1, 2, 0, 1, 2]


# --- batched ---


def test_batched_last_chunk_may_be_shorter() -> None:
    result = ChainableList([1, 2, 3, 4, 5]).batched(2)

    assert result == [[1, 2], [3, 4], [5]]
    assert type(result) is ChainableList
    assert all(type(chunk) is ChainableList for chunk in result)


def test_batched_exact_multiple_and_oversize_and_empty() -> None:
    assert ChainableList([1, 2, 3, 4]).batched(2) == [[1, 2], [3, 4]]
    assert ChainableList([1, 2]).batched(10) == [[1, 2]]
    assert ChainableList[int]().batched(3) == []


def test_batched_rejects_size_below_one() -> None:
    with pytest.raises(ValueError, match="size must be at least 1"):
        ChainableList([1]).batched(0)
    with pytest.raises(ValueError, match="size must be at least 1"):
        ChainableList([1]).batched(-1)


# --- group_by ---


def test_group_by_returns_a_dict_of_chainable_lists_in_order() -> None:
    items = ChainableList(["apple", "banana", "avocado", "blueberry", "cherry"])

    result = items.group_by(lambda s: s[0])

    assert type(result) is dict
    assert result == {"a": ["apple", "avocado"], "b": ["banana", "blueberry"], "c": ["cherry"]}
    assert list(result) == ["a", "b", "c"]
    assert all(type(group) is ChainableList for group in result.values())


def test_group_by_of_empty_list_is_empty() -> None:
    assert ChainableList[int]().group_by(lambda x: x) == {}


def test_group_by_keeps_repeated_items() -> None:
    assert ChainableList([1, 1, 2]).group_by(lambda x: x % 2) == {1: [1, 1], 0: [2]}


def test_group_by_keeps_a_none_key() -> None:
    result = ChainableList([1, 2, 3]).group_by(lambda x: None if x == 2 else "k")

    assert result == {"k": [1, 3], None: [2]}


def test_group_by_keeps_none_items() -> None:
    assert ChainableList([1, None, 2, None]).group_by(lambda x: x is None) == {False: [1, 2], True: [None, None]}


def test_group_by_groups_can_be_chained_and_do_not_alias_the_source() -> None:
    items = ChainableList([1, 2, 3, 4])

    result = items.group_by(lambda x: x % 2)
    result[1].append(99)

    assert result[0].map(lambda x: x * 10) == [20, 40]
    assert items == [1, 2, 3, 4]


def test_group_by_result_can_feed_multimap_from_dict() -> None:
    result = Multimap.from_dict(ChainableList(["apple", "banana", "avocado"]).group_by(lambda s: s[0]))

    assert result.to_dict() == {"a": ["apple", "avocado"], "b": ["banana"]}


# --- order_by and then_by ---

_RIDERS = ChainableList([("bob", 2), ("amy", 3), ("cat", 2), ("dan", 1), ("eve", 3)])


def test_order_by_sorts_ascending_and_does_not_modify_the_source() -> None:
    items = ChainableList([3, 1, 2])

    result = items.order_by(lambda x: x)

    assert result == [1, 2, 3]
    assert items == [3, 1, 2]
    assert result is not items


def test_order_by_descending() -> None:
    assert ChainableList([3, 1, 2]).order_by(lambda x: x, descending=True) == [3, 2, 1]


def test_order_by_is_stable_for_equal_keys() -> None:
    assert _RIDERS.order_by(lambda r: r[1]) == [("dan", 1), ("bob", 2), ("cat", 2), ("amy", 3), ("eve", 3)]
    assert _RIDERS.order_by(lambda r: r[1], descending=True) == [
        ("amy", 3),
        ("eve", 3),
        ("bob", 2),
        ("cat", 2),
        ("dan", 1),
    ]


def test_order_by_of_empty_list_is_empty() -> None:
    assert ChainableList[int]().order_by(lambda x: x) == []


def test_order_by_returns_a_chainable_list() -> None:
    assert isinstance(ChainableList([1]).order_by(lambda x: x), ChainableList)


def test_then_by_breaks_ties() -> None:
    result = _RIDERS.order_by(lambda r: r[1]).then_by(lambda r: r[0])

    assert result == [("dan", 1), ("bob", 2), ("cat", 2), ("amy", 3), ("eve", 3)]


def test_then_by_mixes_ascending_and_descending() -> None:
    result = _RIDERS.order_by(lambda r: r[1], descending=True).then_by(lambda r: r[0], descending=True)

    assert result == [("eve", 3), ("amy", 3), ("cat", 2), ("bob", 2), ("dan", 1)]


def test_then_by_can_be_chained_more_than_once() -> None:
    items = ChainableList(["bb", "a", "ab", "b", "ba"])

    result = items.order_by(len).then_by(lambda s: s[-1]).then_by(lambda s: s[0], descending=True)

    assert result == ["a", "b", "ba", "bb", "ab"]


def test_filter_order_by_then_by_map_chain() -> None:
    result = (
        _RIDERS.filter(lambda r: r[1] >= 2)
        .order_by(lambda r: r[1], descending=True)
        .then_by(lambda r: r[0])
        .map(lambda r: r[0])
    )

    assert result == ["amy", "eve", "bob", "cat"]


def test_order_by_rejects_a_none_key() -> None:
    with pytest.raises(ValueError, match="None key"):
        ChainableList([1, 2]).order_by(lambda x: None if x == 2 else x)  # type: ignore[arg-type, return-value]


def test_order_by_rejects_a_none_key_in_a_single_item_list() -> None:
    with pytest.raises(ValueError, match="None key"):
        ChainableList([1]).order_by(lambda x: None)  # type: ignore[arg-type, return-value]


def test_then_by_rejects_a_none_key() -> None:
    ordered = ChainableList([1, 2]).order_by(lambda x: 0)

    with pytest.raises(ValueError, match="None key"):
        ordered.then_by(lambda x: None if x == 2 else x)  # type: ignore[arg-type, return-value]


def test_order_by_rejects_keys_that_cannot_be_compared() -> None:
    with pytest.raises(TypeError):
        ChainableList([1, "a"]).order_by(lambda x: x)  # type: ignore[arg-type, return-value]


def test_then_by_on_a_derived_list_raises() -> None:
    ordered = ChainableList([2, 1]).order_by(lambda x: x)

    with pytest.raises(ValueError, match="must follow order_by"):
        ordered.take(1).then_by(lambda x: x)  # type: ignore[attr-defined]
    with pytest.raises(ValueError, match="must follow order_by"):
        ordered.copy().then_by(lambda x: x)


def test_ordered_list_copy_and_pickle_yield_a_plain_chainable_list() -> None:
    ordered = ChainableList([2, 1]).order_by(lambda x: x)

    assert type(copy.deepcopy(ordered)) is ChainableList
    assert type(copy.copy(ordered)) is ChainableList
    assert type(pickle.loads(pickle.dumps(ordered))) is ChainableList  # noqa: S301 - our own data
    assert copy.deepcopy(ordered) == [1, 2]


# --- take_while and skip_while ---


def test_take_while_and_skip_while_split_at_the_first_failure() -> None:
    items = ChainableList([1, 2, 5, 1, 2])

    assert items.take_while(lambda x: x < 3) == [1, 2]
    assert items.skip_while(lambda x: x < 3) == [5, 1, 2]
    assert type(items.take_while(lambda x: x < 3)) is ChainableList
    assert type(items.skip_while(lambda x: x < 3)) is ChainableList
    assert items == [1, 2, 5, 1, 2]


def test_take_while_and_skip_while_of_empty_list() -> None:
    assert ChainableList[int]().take_while(lambda x: True) == []
    assert ChainableList[int]().skip_while(lambda x: True) == []


# --- any and all ---


def test_any_and_all_with_a_predicate() -> None:
    items = ChainableList([1, 2, 3])

    assert items.any(lambda x: x > 2)
    assert not items.any(lambda x: x > 3)
    assert items.all(lambda x: x > 0)
    assert not items.all(lambda x: x > 1)


def test_any_and_all_of_empty_list() -> None:
    empty = ChainableList[int]()

    assert not empty.any(lambda x: True)
    assert empty.all(lambda x: False)


# --- sum, min, max ---


def test_sum_min_max_of_selected_values() -> None:
    items = ChainableList([("a", 3), ("b", 1), ("c", 2)])

    assert items.sum(lambda r: r[1]) == 6
    assert items.min(lambda r: r[1]) == 1
    assert items.max(lambda r: r[1]) == 3
    assert items.min(lambda r: r[0]) == "a"


def test_sum_of_floats_and_of_empty_list() -> None:
    assert ChainableList([1.5, 2.5]).sum(lambda x: x) == 4.0
    assert ChainableList[int]().sum(lambda x: x) == 0


def test_min_and_max_of_empty_list_raise() -> None:
    with pytest.raises(ValueError, match="empty"):
        ChainableList[int]().min(lambda x: x)
    with pytest.raises(ValueError, match="empty"):
        ChainableList[int]().max(lambda x: x)


def test_min_and_max_reject_a_none_value() -> None:
    items = ChainableList([1, 2])

    with pytest.raises(ValueError, match="min does not accept a None key"):
        items.min(lambda x: None if x == 2 else x)  # type: ignore[type-var]
    with pytest.raises(ValueError, match="max does not accept a None key"):
        items.max(lambda x: None if x == 2 else x)  # type: ignore[type-var]


# --- min_by and max_by ---


def test_min_by_and_max_by_return_the_item() -> None:
    items = ChainableList([("a", 3), ("b", 1), ("c", 2)])

    assert items.min_by(lambda r: r[1]) == ("b", 1)
    assert items.max_by(lambda r: r[1]) == ("a", 3)


def test_min_by_and_max_by_return_the_first_of_a_tie() -> None:
    items = ChainableList([("a", 1), ("b", 1), ("c", 2), ("d", 2)])

    assert items.min_by(lambda r: r[1]) == ("a", 1)
    assert items.max_by(lambda r: r[1]) == ("c", 2)


def test_min_by_and_max_by_of_empty_list_raise() -> None:
    with pytest.raises(ValueError, match="empty"):
        ChainableList[int]().min_by(lambda x: x)
    with pytest.raises(ValueError, match="empty"):
        ChainableList[int]().max_by(lambda x: x)


def test_min_by_and_max_by_reject_a_none_key() -> None:
    items = ChainableList([1, 2])

    with pytest.raises(ValueError, match="min_by does not accept a None key"):
        items.min_by(lambda x: None if x == 2 else x)  # type: ignore[arg-type, return-value]
    with pytest.raises(ValueError, match="max_by does not accept a None key"):
        items.max_by(lambda x: None if x == 2 else x)  # type: ignore[arg-type, return-value]


# --- mean_by and median_by ---


def test_mean_by_returns_the_item_closest_to_the_mean() -> None:
    items = ChainableList([("a", 1), ("b", 2), ("c", 9)])  # mean 4

    assert items.mean_by(lambda r: r[1]) == ("b", 2)


def test_mean_by_returns_the_first_of_a_tie() -> None:
    items = ChainableList([("a", 1), ("b", 3)])  # mean 2, both equally close

    assert items.mean_by(lambda r: r[1]) == ("a", 1)


def test_median_by_returns_the_middle_item() -> None:
    items = ChainableList([("a", 9), ("b", 1), ("c", 5)])

    assert items.median_by(lambda r: r[1]) == ("c", 5)


def test_median_by_of_an_even_count_returns_the_lower_middle_item() -> None:
    items = ChainableList([("a", 4), ("b", 1), ("c", 3), ("d", 2)])

    assert items.median_by(lambda r: r[1]) == ("d", 2)


def test_median_by_returns_the_first_of_a_tie() -> None:
    items = ChainableList([("a", 1), ("b", 2), ("c", 2), ("d", 3), ("e", 2)])

    assert items.median_by(lambda r: r[1]) == ("b", 2)


def test_mean_by_and_median_by_do_not_modify_the_list() -> None:
    items = ChainableList([3, 1, 2])

    items.mean_by(lambda x: x)
    items.median_by(lambda x: x)

    assert items == [3, 1, 2]


def test_mean_by_and_median_by_of_empty_list_raise() -> None:
    with pytest.raises(ValueError, match="empty"):
        ChainableList[int]().mean_by(lambda x: x)
    with pytest.raises(ValueError, match="empty"):
        ChainableList[int]().median_by(lambda x: x)


def test_mean_by_and_median_by_reject_a_none_key() -> None:
    items = ChainableList([1, 2])

    with pytest.raises(ValueError, match="mean_by does not accept a None key"):
        items.mean_by(lambda x: None if x == 2 else x)  # type: ignore[arg-type, return-value]
    with pytest.raises(ValueError, match="median_by does not accept a None key"):
        items.median_by(lambda x: None if x == 2 else x)  # type: ignore[arg-type, return-value]


# --- to_dictionary ---


def test_to_dictionary_maps_key_to_item() -> None:
    result = ChainableList(["apple", "banana"]).to_dictionary(lambda s: s[0])

    assert type(result) is dict
    assert result == {"a": "apple", "b": "banana"}


def test_to_dictionary_with_a_value_selector() -> None:
    assert ChainableList(["apple", "banana"]).to_dictionary(lambda s: s[0], len) == {"a": 5, "b": 6}


def test_to_dictionary_of_empty_list_is_empty() -> None:
    assert ChainableList[str]().to_dictionary(lambda s: s) == {}


def test_to_dictionary_rejects_a_duplicate_key() -> None:
    with pytest.raises(ValueError, match="duplicate key: 'a'"):
        ChainableList(["apple", "avocado"]).to_dictionary(lambda s: s[0])


# --- order_by and then_by with na_position ---

_SCORES = ChainableList([("a", 2), ("b", None), ("c", 1), ("d", None), ("e", 3)])


def test_na_position_last_ascending_and_descending() -> None:
    assert _SCORES.order_by(lambda r: r[1], na_position="last") == [
        ("c", 1),
        ("a", 2),
        ("e", 3),
        ("b", None),
        ("d", None),
    ]
    assert _SCORES.order_by(lambda r: r[1], descending=True, na_position="last") == [
        ("e", 3),
        ("a", 2),
        ("c", 1),
        ("b", None),
        ("d", None),
    ]


def test_na_position_first_ascending_and_descending() -> None:
    assert _SCORES.order_by(lambda r: r[1], na_position="first") == [
        ("b", None),
        ("d", None),
        ("c", 1),
        ("a", 2),
        ("e", 3),
    ]
    assert _SCORES.order_by(lambda r: r[1], descending=True, na_position="first") == [
        ("b", None),
        ("d", None),
        ("e", 3),
        ("a", 2),
        ("c", 1),
    ]


def test_then_by_orders_the_ties_among_none_keys() -> None:
    result = _SCORES.order_by(lambda r: r[1], na_position="last").then_by(lambda r: r[0], descending=True)

    assert result == [("c", 1), ("a", 2), ("e", 3), ("d", None), ("b", None)]


def test_then_by_accepts_na_position() -> None:
    items = ChainableList([("x", None), ("x", 2), ("y", 1)])

    result = items.order_by(lambda r: r[0]).then_by(lambda r: r[1], na_position="first")

    assert result == [("x", None), ("x", 2), ("y", 1)]


def test_none_keys_are_still_rejected_without_na_position() -> None:
    with pytest.raises(ValueError, match="None key"):
        _SCORES.order_by(lambda r: r[1])  # type: ignore[arg-type, return-value]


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


def test_chainable_list_and_multimap_do_not_import_each_other() -> None:
    """Neither module may depend on the other, so a circular import is impossible."""
    assert "multimap" not in _modules_imported_by(chainable_list)
    assert "chainable_list" not in _modules_imported_by(multimap)
