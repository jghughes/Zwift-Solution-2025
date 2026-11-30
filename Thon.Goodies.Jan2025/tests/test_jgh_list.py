import copy
import json
import pickle

import pytest

from jgh_list import JghList
from jgh_listdictionary import JghListDictionary

# --- it is a list ---


def test_is_a_list_and_equals_a_plain_list() -> None:
    items = JghList([1, 2, 3])

    assert isinstance(items, list)
    assert items == [1, 2, 3]
    assert [1, 2, 3] == items  # noqa: SIM300 - exercises the reflected comparison


def test_inherited_mutators_are_unchanged() -> None:
    items = JghList([3, 1])

    items.append(2)
    items.extend([5])
    items.sort()

    assert items == [1, 2, 3, 5]


def test_none_items_are_accepted_like_any_other_item() -> None:
    items = JghList[int | None]()

    items.append(None)
    items.extend([None, 1])
    items += [None]

    assert items == [None, None, 1, None]
    assert JghList([None, 2]) == [None, 2]


def test_is_unhashable_like_a_list() -> None:
    with pytest.raises(TypeError):
        hash(JghList([1]))


def test_json_deepcopy_and_pickle_round_trip() -> None:
    items = JghList([1, 2])

    assert json.dumps(items) == "[1, 2]"
    assert type(copy.deepcopy(items)) is JghList
    assert type(pickle.loads(pickle.dumps(items))) is JghList  # noqa: S301 - our own data


# --- to_list and from_list ---


def test_json_round_trip_preserves_mixed_json_types() -> None:
    items = JghList([1, "a", None, [2, 3], {"k": 1.5}, True])

    text = json.dumps(items)
    restored = JghList.from_list(json.loads(text))

    assert text == '[1, "a", null, [2, 3], {"k": 1.5}, true]'
    assert type(restored) is JghList
    assert restored == items
    assert restored is not items


def test_json_round_trip_of_empty_list() -> None:
    text = json.dumps(JghList[int]())

    assert text == "[]"
    assert JghList.from_list(json.loads(text)) == []


def test_json_round_trip_via_to_list_matches_direct_dumps() -> None:
    items = JghList([1, 2, 3])

    assert json.dumps(items.to_list()) == json.dumps(items)


def test_to_list_returns_plain_list_of_equal_items() -> None:
    result = JghList([1, 2, 2]).to_list()

    assert type(result) is list
    assert result == [1, 2, 2]


def test_to_list_of_empty_is_empty_list() -> None:
    assert JghList[int]().to_list() == []


def test_to_list_is_independent_of_the_object() -> None:
    items = JghList([1, 2])

    result = items.to_list()
    result.append(3)
    items.append(4)

    assert result == [1, 2, 3]
    assert items == [1, 2, 4]


def test_to_list_deep_copies_mutable_items() -> None:
    items = JghList([[1]])

    items.to_list()[0].append(2)

    assert items == [[1]]


def test_from_list_builds_equal_jghlist() -> None:
    result = JghList.from_list([1, 2, 2])

    assert type(result) is JghList
    assert result == [1, 2, 2]


def test_from_list_accepts_any_iterable() -> None:
    assert JghList.from_list(range(3)) == [0, 1, 2]
    assert JghList.from_list(x * 2 for x in (1, 2)) == [2, 4]
    assert JghList.from_list(()) == []


def test_from_list_does_not_share_state_with_the_source() -> None:
    source = [[1], [2]]

    result = JghList.from_list(source)
    source[0].append(9)
    source.append([3])

    assert result == [[1], [2]]


def test_from_list_keeps_none_items() -> None:
    assert JghList.from_list([None, 1]) == [None, 1]


def test_from_list_returns_instance_of_calling_class() -> None:
    class Derived(JghList[int]):
        pass

    assert type(Derived.from_list([1])) is Derived


def test_round_trip_preserves_contents() -> None:
    original = JghList([[1], [2, 2]])

    clone = JghList.from_list(original.to_list())
    clone[0].append(9)

    assert clone == [[1, 9], [2, 2]]
    assert original == [[1], [2, 2]]


# --- operations keep the JghList type ---


def test_slice_returns_jghlist_and_index_returns_item() -> None:
    items = JghList([1, 2, 3])

    assert type(items[:2]) is JghList
    assert items[:2] == [1, 2]
    assert items[-1] == 3
    assert type(items[::-1]) is JghList
    assert items[::-1] == [3, 2, 1]


def test_index_out_of_range_still_raises() -> None:
    with pytest.raises(IndexError):
        _ = JghList([1])[5]


def test_add_returns_jghlist_and_does_not_modify_operands() -> None:
    left = JghList([1])
    right = [2]

    result = left + right

    assert type(result) is JghList
    assert result == [1, 2]
    assert left == [1]
    assert right == [2]


def test_inplace_add_modifies_and_keeps_type() -> None:
    items = JghList([1])

    items += [2]

    assert type(items) is JghList
    assert items == [1, 2]


def test_mul_and_rmul_return_jghlist() -> None:
    items = JghList([1, 2])

    assert type(items * 2) is JghList
    assert items * 2 == [1, 2, 1, 2]
    assert type(2 * items) is JghList
    assert 2 * items == [1, 2, 1, 2]


def test_copy_returns_independent_jghlist() -> None:
    items = JghList([1, 2])

    clone = items.copy()
    clone.append(3)

    assert type(clone) is JghList
    assert items == [1, 2]


def test_derived_class_is_preserved_by_slice_add_and_copy() -> None:
    class Derived(JghList[int]):
        pass

    items = Derived([1, 2, 3])

    assert type(items[:2]) is Derived
    assert type(items + [4]) is Derived  # noqa: RUF005 - exercises __add__
    assert type(items.copy()) is Derived


# --- first and last ---


def test_first_and_last_return_items() -> None:
    items = JghList([1, 2, 3])

    assert items.first() == 1
    assert items.last() == 3


def test_first_and_last_of_empty_return_none_or_default() -> None:
    empty = JghList[int]()

    assert empty.first() is None
    assert empty.last() is None
    assert empty.first(0) == 0
    assert empty.last(-1) == -1


def test_first_returns_a_none_item_rather_than_the_default() -> None:
    assert JghList([None, 1]).first("default") is None


# --- take and drop ---


def test_take_and_drop() -> None:
    items = JghList([1, 2, 3, 4])

    assert items.take(2) == [1, 2]
    assert items.drop(2) == [3, 4]
    assert type(items.take(2)) is JghList
    assert type(items.drop(2)) is JghList


def test_take_and_drop_beyond_length() -> None:
    items = JghList([1, 2])

    assert items.take(10) == [1, 2]
    assert items.drop(10) == []
    assert items.take(0) == []
    assert items.drop(0) == [1, 2]


def test_take_and_drop_reject_negative_count() -> None:
    items = JghList([1, 2])

    with pytest.raises(ValueError, match="count must not be negative"):
        items.take(-1)
    with pytest.raises(ValueError, match="count must not be negative"):
        items.drop(-1)


def test_take_and_drop_do_not_modify_the_list() -> None:
    items = JghList([1, 2, 3])

    items.take(1)
    items.drop(1)

    assert items == [1, 2, 3]


# --- map, filter, partition ---


def test_map_returns_new_jghlist_of_results() -> None:
    items = JghList([1, 2, 3])

    result = items.map(str)

    assert type(result) is JghList
    assert result == ["1", "2", "3"]
    assert items == [1, 2, 3]


def test_filter_keeps_matching_items_in_order() -> None:
    items = JghList([1, 2, 3, 4])

    result = items.filter(lambda x: x % 2 == 0)

    assert type(result) is JghList
    assert result == [2, 4]
    assert items == [1, 2, 3, 4]


def test_partition_splits_in_order_and_keeps_every_item() -> None:
    items = JghList([1, 2, 3, 4, 5])

    matching, remaining = items.partition(lambda x: x % 2 == 1)

    assert matching == [1, 3, 5]
    assert remaining == [2, 4]
    assert type(matching) is JghList
    assert type(remaining) is JghList
    assert items == [1, 2, 3, 4, 5]


# --- distinct ---


def test_distinct_keeps_first_occurrence_and_order() -> None:
    items = JghList([3, 1, 3, 2, 1])

    result = items.distinct()

    assert type(result) is JghList
    assert result == [3, 1, 2]
    assert items == [3, 1, 3, 2, 1]


def test_distinct_with_key() -> None:
    items = JghList(["apple", "avocado", "banana", "blueberry", "cherry"])

    assert items.distinct(key=lambda s: s[0]) == ["apple", "banana", "cherry"]


def test_distinct_keeps_a_single_none() -> None:
    assert JghList([None, 1, None]).distinct() == [None, 1]


def test_distinct_of_unhashable_items_without_key_raises() -> None:
    with pytest.raises(TypeError):
        JghList([[1], [1]]).distinct()


def test_distinct_of_unhashable_items_with_key() -> None:
    assert JghList([[1], [1], [2]]).distinct(key=tuple) == [[1], [2]]


# --- compact and flatten ---


def test_compact_removes_only_none() -> None:
    items = JghList([0, None, "", None, False, 1])

    result = items.compact()

    assert type(result) is JghList
    assert result == [0, "", False, 1]
    assert items == [0, None, "", None, False, 1]


def test_flatten_one_level_only() -> None:
    items: JghList[list[object]] = JghList([[1, 2], [], [3, [4]]])

    result = items.flatten()

    assert type(result) is JghList
    assert result == [1, 2, 3, [4]]


def test_flatten_accepts_any_iterables() -> None:
    assert JghList([(1, 2), range(3)]).flatten() == [1, 2, 0, 1, 2]


# --- chunked ---


def test_chunked_last_chunk_may_be_shorter() -> None:
    result = JghList([1, 2, 3, 4, 5]).chunked(2)

    assert result == [[1, 2], [3, 4], [5]]
    assert type(result) is JghList
    assert all(type(chunk) is JghList for chunk in result)


def test_chunked_exact_multiple_and_oversize_and_empty() -> None:
    assert JghList([1, 2, 3, 4]).chunked(2) == [[1, 2], [3, 4]]
    assert JghList([1, 2]).chunked(10) == [[1, 2]]
    assert JghList[int]().chunked(3) == []


def test_chunked_rejects_size_below_one() -> None:
    with pytest.raises(ValueError, match="size must be at least 1"):
        JghList([1]).chunked(0)
    with pytest.raises(ValueError, match="size must be at least 1"):
        JghList([1]).chunked(-1)


# --- group_by ---


def test_group_by_returns_jghlistdictionary_with_items_in_order() -> None:
    items = JghList(["apple", "banana", "avocado", "blueberry", "cherry"])

    result = items.group_by(lambda s: s[0])

    assert isinstance(result, JghListDictionary)
    assert result.to_dict() == {"a": ["apple", "avocado"], "b": ["banana", "blueberry"], "c": ["cherry"]}
    assert result.get_keys() == ["a", "b", "c"]


def test_group_by_of_empty_list_is_empty() -> None:
    assert JghList[int]().group_by(lambda x: x).count_of_keys == 0


def test_group_by_keeps_repeated_items() -> None:
    assert JghList([1, 1, 2]).group_by(lambda x: x % 2).to_dict() == {1: [1, 1], 0: [2]}


def test_group_by_rejects_a_none_key_rather_than_dropping_the_item() -> None:
    with pytest.raises(ValueError, match="None item or a None key"):
        JghList([1, 2]).group_by(lambda x: None if x == 2 else x)


def test_group_by_rejects_a_none_item_rather_than_dropping_it() -> None:
    with pytest.raises(ValueError, match="None item or a None key"):
        JghList([1, None]).group_by(lambda x: "k")


def test_group_by_after_compact_works_with_none_items() -> None:
    result = JghList([1, None, 2]).compact().group_by(lambda x: "k")

    assert result.to_dict() == {"k": [1, 2]}


# --- order_by and then_by ---

_RIDERS = JghList([("bob", 2), ("amy", 3), ("cat", 2), ("dan", 1), ("eve", 3)])


def test_order_by_sorts_ascending_and_does_not_modify_the_source() -> None:
    items = JghList([3, 1, 2])

    result = items.order_by(lambda x: x)

    assert result == [1, 2, 3]
    assert items == [3, 1, 2]
    assert result is not items


def test_order_by_descending() -> None:
    assert JghList([3, 1, 2]).order_by(lambda x: x, descending=True) == [3, 2, 1]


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
    assert JghList[int]().order_by(lambda x: x) == []


def test_order_by_returns_a_jghlist() -> None:
    assert isinstance(JghList([1]).order_by(lambda x: x), JghList)


def test_then_by_breaks_ties() -> None:
    result = _RIDERS.order_by(lambda r: r[1]).then_by(lambda r: r[0])

    assert result == [("dan", 1), ("bob", 2), ("cat", 2), ("amy", 3), ("eve", 3)]


def test_then_by_mixes_ascending_and_descending() -> None:
    result = _RIDERS.order_by(lambda r: r[1], descending=True).then_by(lambda r: r[0], descending=True)

    assert result == [("eve", 3), ("amy", 3), ("cat", 2), ("bob", 2), ("dan", 1)]


def test_then_by_can_be_chained_more_than_once() -> None:
    items = JghList(["bb", "a", "ab", "b", "ba"])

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
        JghList([1, 2]).order_by(lambda x: None if x == 2 else x)  # type: ignore[arg-type, return-value]


def test_order_by_rejects_a_none_key_in_a_single_item_list() -> None:
    with pytest.raises(ValueError, match="None key"):
        JghList([1]).order_by(lambda x: None)  # type: ignore[arg-type, return-value]


def test_then_by_rejects_a_none_key() -> None:
    ordered = JghList([1, 2]).order_by(lambda x: 0)

    with pytest.raises(ValueError, match="None key"):
        ordered.then_by(lambda x: None if x == 2 else x)  # type: ignore[arg-type, return-value]


def test_order_by_rejects_keys_that_cannot_be_compared() -> None:
    with pytest.raises(TypeError):
        JghList([1, "a"]).order_by(lambda x: x)  # type: ignore[arg-type, return-value]


def test_then_by_on_a_derived_list_raises() -> None:
    ordered = JghList([2, 1]).order_by(lambda x: x)

    with pytest.raises(ValueError, match="must follow order_by"):
        ordered.take(1).then_by(lambda x: x)  # type: ignore[attr-defined]
    with pytest.raises(ValueError, match="must follow order_by"):
        ordered.copy().then_by(lambda x: x)


def test_ordered_list_copy_and_pickle_yield_a_plain_jghlist() -> None:
    ordered = JghList([2, 1]).order_by(lambda x: x)

    assert type(copy.deepcopy(ordered)) is JghList
    assert type(copy.copy(ordered)) is JghList
    assert type(pickle.loads(pickle.dumps(ordered))) is JghList  # noqa: S301 - our own data
    assert copy.deepcopy(ordered) == [1, 2]
