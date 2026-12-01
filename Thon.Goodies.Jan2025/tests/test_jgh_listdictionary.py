import copy
import json
import operator
from collections.abc import Callable, Iterator, Mapping, MutableMapping
from dataclasses import dataclass

import pytest

from jgh_listdictionary import JghListDictionary


@dataclass(frozen=True)
class Rider:
    """A hashable key, like RiderComputeItem."""

    name: str


@dataclass
class Item:
    """An unhashable value (eq=True without frozen sets __hash__ to None), like a dataclass or Pydantic item."""

    name: str


Nullable = JghListDictionary[str | None, int | None]


@pytest.fixture
def populated() -> JghListDictionary[str, int]:
    d = JghListDictionary[str, int]()
    for value in (1, 2, 2, 3):
        d.add_value_to_list("a", value)
    for value in (3, 4):
        d.add_value_to_list("b", value)
    d.try_add_key("empty")
    return d


@pytest.fixture
def nullable() -> Nullable:
    """A dictionary whose type admits None, so that the None rules can be exercised. It holds {"a": [1, 2], "empty": []}."""
    return Nullable.from_dict({"a": [1, 2], "empty": []})


# --- construction and isolation ---


def test_new_instance_is_empty() -> None:
    d = JghListDictionary[str, int]()

    assert d.count_of_keys == 0
    assert d.count_of_values == 0
    assert d.keys() == []


def test_instances_do_not_share_storage() -> None:
    first = JghListDictionary[str, int]()
    second = JghListDictionary[str, int]()

    first.add_value_to_list("a", 1)

    assert second.count_of_keys == 0


def test_instance_is_deliberately_not_a_mapping(populated: JghListDictionary[str, int]) -> None:
    instance: object = populated

    assert not isinstance(instance, Mapping)
    assert not isinstance(instance, MutableMapping)


@pytest.mark.parametrize("name", ["count_of_keys", "count_of_values"])
def test_counts_are_read_only(populated: JghListDictionary[str, int], name: str) -> None:
    with pytest.raises(AttributeError):
        setattr(populated, name, 0)


# --- the None rule for writes: reject, and change nothing ---


@pytest.mark.parametrize(
    "write",
    [
        pytest.param(lambda d: d.try_add_key(None), id="try_add_key_none_key"),
        pytest.param(lambda d: d.add_value_to_list(None, 1), id="add_value_none_key"),
        pytest.param(lambda d: d.add_value_to_list(None, None), id="add_value_both_none"),
        pytest.param(lambda d: d.add_value_to_list("a", None), id="add_value_none_value_existing_key"),
        pytest.param(lambda d: d.add_value_to_list("new", None), id="add_value_none_value_new_key"),
        pytest.param(lambda d: d.add_values_to_list(None, [1]), id="add_values_none_key"),
        pytest.param(lambda d: d.add_values_to_list("a", [3, None]), id="add_values_none_value_existing_key"),
        pytest.param(lambda d: d.add_values_to_list("new", [3, None]), id="add_values_none_value_new_key"),
        pytest.param(lambda d: d.add_values_to_list("new", iter([3, None])), id="add_values_none_in_generator"),
        pytest.param(lambda d: operator.setitem(d, None, [1]), id="setitem_none_key"),
        pytest.param(lambda d: operator.setitem(d, "a", [None]), id="setitem_none_value_existing_key"),
        pytest.param(lambda d: operator.setitem(d, "new", [1, None]), id="setitem_none_value_new_key"),
        pytest.param(lambda d: Nullable.from_dict({None: [1]}), id="from_dict_none_key"),
        pytest.param(lambda d: Nullable.from_dict({"a": [1, None]}), id="from_dict_none_value"),
        pytest.param(lambda d: Nullable.from_items([1, 2], lambda _: None), id="from_items_none_key"),
        pytest.param(lambda d: Nullable.from_items([1, 2], lambda _: "a", lambda _: None), id="from_items_none_value"),
    ],
)
def test_a_write_with_none_raises_value_error_and_changes_nothing(
    nullable: Nullable, write: Callable[[Nullable], object]
) -> None:
    with pytest.raises(ValueError, match="cannot be None") as excinfo:
        write(nullable)

    assert type(excinfo.value) is ValueError
    assert nullable.to_dict() == {"a": [1, 2], "empty": []}
    assert nullable.keys() == ["a", "empty"]


def test_the_error_for_a_none_key_says_so(nullable: Nullable) -> None:
    with pytest.raises(ValueError, match=r"^key cannot be None$"):
        nullable.add_value_to_list(None, 1)


def test_the_error_for_a_none_value_names_the_key(nullable: Nullable) -> None:
    with pytest.raises(ValueError, match=r"^value cannot be None \(key: 'a'\)$"):
        nullable.add_value_to_list("a", None)


def test_a_failed_write_does_not_consume_a_none_free_prefix(nullable: Nullable) -> None:
    with pytest.raises(ValueError, match="cannot be None"):
        nullable.add_values_to_list("a", [3, 4, None])

    assert nullable["a"] == [1, 2]


def test_grouping_data_that_contains_none_works_after_filtering_it_out() -> None:
    words: list[str | None] = ["apple", None, "avocado", "banana"]

    d = JghListDictionary[str, str].from_items([w for w in words if w is not None], lambda w: w[0])

    assert d.to_dict() == {"a": ["apple", "avocado"], "b": ["banana"]}


# --- try_add_key ---


def test_try_add_key_adds_new_key_with_empty_list() -> None:
    d = JghListDictionary[str, int]()

    assert d.try_add_key("a") is True
    assert d.keys() == ["a"]
    assert d["a"] == []


def test_try_add_key_returns_false_and_preserves_values_when_key_exists(
    populated: JghListDictionary[str, int],
) -> None:
    assert populated.try_add_key("a") is False
    assert populated["a"] == [1, 2, 2, 3]


# --- remove_key ---


def test_remove_key_returns_values_and_removes_key(populated: JghListDictionary[str, int]) -> None:
    assert populated.remove_key("b") == [3, 4]
    assert not populated.contains_key("b")


@pytest.mark.parametrize("key", ["missing", None])
def test_remove_key_returns_empty_list_for_missing_or_none_key(nullable: Nullable, key: str | None) -> None:
    assert nullable.remove_key(key) == []
    assert nullable.keys() == ["a", "empty"]


def test_remove_key_returns_the_detached_list_itself(populated: JghListDictionary[str, int]) -> None:
    removed = populated.remove_key("a")
    populated.add_value_to_list("a", 5)
    removed.append(99)

    assert removed == [1, 2, 2, 3, 99]
    assert populated["a"] == [5]


def test_remove_key_then_adding_it_back_puts_the_key_last(populated: JghListDictionary[str, int]) -> None:
    populated.remove_key("a")
    populated.try_add_key("a")

    assert populated.keys() == ["b", "empty", "a"]


# --- add_value_to_list ---


def test_add_value_creates_key_and_keeps_duplicates() -> None:
    d = JghListDictionary[str, int]()

    d.add_value_to_list("a", 1)
    d.add_value_to_list("a", 1)

    assert d["a"] == [1, 1]


def test_add_value_preserves_value_order() -> None:
    d = JghListDictionary[str, int]()

    for value in (3, 1, 2):
        d.add_value_to_list("a", value)

    assert d["a"] == [3, 1, 2]


def test_adding_to_one_key_never_affects_another(populated: JghListDictionary[str, int]) -> None:
    populated.add_value_to_list("empty", 5)

    assert populated["a"] == [1, 2, 2, 3]
    assert populated["b"] == [3, 4]


def test_added_keys_do_not_share_a_list() -> None:
    d = JghListDictionary[str, int]()
    d.try_add_key("a")
    d.try_add_key("b")

    d.add_value_to_list("a", 1)

    assert d["b"] == []


# --- add_values_to_list ---


def test_add_values_appends_in_order_and_keeps_repeats(populated: JghListDictionary[str, int]) -> None:
    populated.add_values_to_list("b", [9, 3, 9])

    assert populated["b"] == [3, 4, 9, 3, 9]


def test_add_values_creates_a_missing_key() -> None:
    d = JghListDictionary[str, int]()

    d.add_values_to_list("a", (1, 2))

    assert d.to_dict() == {"a": [1, 2]}


def test_add_values_with_nothing_to_add_still_creates_the_key() -> None:
    d = JghListDictionary[str, int]()

    d.add_values_to_list("a", [])

    assert d.to_dict() == {"a": []}


def test_add_values_accepts_any_iterable_and_does_not_keep_the_source() -> None:
    d = JghListDictionary[str, int]()
    source = [1, 2]

    d.add_values_to_list("a", (n for n in source))
    source.append(3)

    assert d["a"] == [1, 2]


def test_add_values_to_a_list_from_the_same_dictionary_is_safe(populated: JghListDictionary[str, int]) -> None:
    populated.add_values_to_list("b", populated["a"])

    assert populated["b"] == [3, 4, 1, 2, 2, 3]
    assert populated["a"] == [1, 2, 2, 3]


# --- remove_value_from_list ---


def test_remove_value_from_list_removes_all_occurrences(populated: JghListDictionary[str, int]) -> None:
    assert populated.remove_value_from_list("a", 2) == 2
    assert populated["a"] == [1, 3]


def test_remove_value_from_list_keeps_the_key_when_list_becomes_empty() -> None:
    d = JghListDictionary[str, int]()
    d.add_value_to_list("a", 1)

    assert d.remove_value_from_list("a", 1) == 1
    assert d.contains_key("a")
    assert d["a"] == []


def test_remove_value_from_list_returns_zero_for_absent_value(populated: JghListDictionary[str, int]) -> None:
    assert populated.remove_value_from_list("a", 99) == 0
    assert populated["a"] == [1, 2, 2, 3]


def test_remove_value_from_list_does_not_create_missing_key(populated: JghListDictionary[str, int]) -> None:
    assert populated.remove_value_from_list("missing", 1) == 0
    assert not populated.contains_key("missing")


@pytest.mark.parametrize(("key", "value"), [(None, 1), ("a", None)])
def test_remove_value_from_list_returns_zero_for_none(nullable: Nullable, key: str | None, value: int | None) -> None:
    assert nullable.remove_value_from_list(key, value) == 0
    assert nullable["a"] == [1, 2]


def test_remove_value_from_list_leaves_other_lists_alone(populated: JghListDictionary[str, int]) -> None:
    populated.remove_value_from_list("a", 3)

    assert populated["b"] == [3, 4]


# --- remove_value_from_all_lists ---


def test_remove_value_from_all_lists_reports_count_and_keys_in_insertion_order(
    populated: JghListDictionary[str, int],
) -> None:
    assert populated.remove_value_from_all_lists(3) == (2, ["a", "b"])
    assert populated["a"] == [1, 2, 2]
    assert populated["b"] == [4]


def test_remove_value_from_all_lists_counts_repeats_within_a_list(populated: JghListDictionary[str, int]) -> None:
    assert populated.remove_value_from_all_lists(2) == (2, ["a"])


def test_remove_value_from_all_lists_returns_nothing_for_absent_value(populated: JghListDictionary[str, int]) -> None:
    assert populated.remove_value_from_all_lists(99) == (0, [])


def test_remove_value_from_all_lists_returns_nothing_for_none(nullable: Nullable) -> None:
    assert nullable.remove_value_from_all_lists(None) == (0, [])


def test_remove_value_from_all_lists_on_empty_dictionary() -> None:
    assert JghListDictionary[str, int]().remove_value_from_all_lists(1) == (0, [])


def test_remove_value_from_all_lists_keeps_every_key(populated: JghListDictionary[str, int]) -> None:
    populated.remove_value_from_all_lists(4)
    populated.remove_value_from_all_lists(3)

    assert populated.keys() == ["a", "b", "empty"]
    assert populated["b"] == []


# --- deduplicate_values_per_list ---


def test_deduplicate_keeps_first_occurrence_and_order(populated: JghListDictionary[str, int]) -> None:
    populated.deduplicate_values_per_list()

    assert populated["a"] == [1, 2, 3]
    assert populated["b"] == [3, 4]


def test_deduplicate_keeps_the_first_of_several_unsorted_repeats() -> None:
    d = JghListDictionary[str, int]()
    d.add_values_to_list("a", [3, 1, 3, 2, 1])

    d.deduplicate_values_per_list()

    assert d["a"] == [3, 1, 2]


def test_deduplicate_only_works_within_each_list(populated: JghListDictionary[str, int]) -> None:
    populated.deduplicate_values_per_list()

    assert populated.contains_value_in_list("a", 3)
    assert populated.contains_value_in_list("b", 3)


def test_deduplicate_keeps_keys_and_supports_unhashable_values() -> None:
    d = JghListDictionary[str, list[int]]()
    d.add_value_to_list("a", [1])
    d.add_value_to_list("a", [1])
    d.try_add_key("empty")

    d.deduplicate_values_per_list()

    assert d["a"] == [[1]]
    assert d.contains_key("empty")


def test_deduplicate_keeps_the_first_of_equal_unhashable_objects() -> None:
    first, second = Item("x"), Item("x")
    d = JghListDictionary[str, Item]()
    d.add_values_to_list("a", [first, second])

    d.deduplicate_values_per_list()

    assert len(d["a"]) == 1
    assert d["a"][0] is first


def test_deduplicate_does_not_change_the_counts_of_keys(populated: JghListDictionary[str, int]) -> None:
    populated.deduplicate_values_per_list()

    assert populated.count_of_keys == 3
    assert populated.count_of_values == 5


# --- clear_list and clear ---


def test_clear_list_empties_list_and_keeps_key(populated: JghListDictionary[str, int]) -> None:
    assert populated.clear_list("a") == 4
    assert populated.contains_key("a")
    assert populated.count_of_values_in_list("a") == 0


def test_clear_list_returns_zero_for_missing_key(populated: JghListDictionary[str, int]) -> None:
    assert populated.clear_list("missing") == 0
    assert not populated.contains_key("missing")


def test_clear_list_returns_zero_for_none(nullable: Nullable) -> None:
    assert nullable.clear_list(None) == 0
    assert nullable["a"] == [1, 2]


def test_clear_list_leaves_other_lists_alone(populated: JghListDictionary[str, int]) -> None:
    populated.clear_list("a")

    assert populated["b"] == [3, 4]


def test_clear_returns_original_counts(populated: JghListDictionary[str, int]) -> None:
    assert populated.clear() == (3, 6)
    assert populated.count_of_keys == 0
    assert populated.count_of_values == 0


def test_clear_on_empty_instance() -> None:
    assert JghListDictionary[str, int]().clear() == (0, 0)


def test_instance_is_reusable_after_clear(populated: JghListDictionary[str, int]) -> None:
    populated.clear()
    populated.add_value_to_list("z", 1)

    assert populated.to_dict() == {"z": [1]}


# --- contains_* ---


def test_contains_key(populated: JghListDictionary[str, int]) -> None:
    assert populated.contains_key("a")
    assert populated.contains_key("empty")
    assert not populated.contains_key("missing")


def test_contains_key_does_not_add_the_key(populated: JghListDictionary[str, int]) -> None:
    populated.contains_key("missing")

    assert populated.count_of_keys == 3


def test_contains_key_is_false_for_none(nullable: Nullable) -> None:
    assert not nullable.contains_key(None)


def test_contains_value_in_list(populated: JghListDictionary[str, int]) -> None:
    assert populated.contains_value_in_list("a", 2)
    assert not populated.contains_value_in_list("a", 4)
    assert not populated.contains_value_in_list("missing", 1)
    assert not populated.contains_key("missing")


@pytest.mark.parametrize(("key", "value"), [(None, 1), ("a", None)])
def test_contains_value_in_list_is_false_for_none(nullable: Nullable, key: str | None, value: int | None) -> None:
    assert not nullable.contains_value_in_list(key, value)


def test_contains_value_in_any_list(populated: JghListDictionary[str, int]) -> None:
    assert populated.contains_value_in_any_list(4)
    assert not populated.contains_value_in_any_list(99)


def test_contains_value_in_any_list_is_false_for_none(nullable: Nullable) -> None:
    assert not nullable.contains_value_in_any_list(None)


# --- key queries ---


def test_keys_preserves_insertion_order(populated: JghListDictionary[str, int]) -> None:
    assert populated.keys() == ["a", "b", "empty"]


def test_keys_returns_a_copy(populated: JghListDictionary[str, int]) -> None:
    populated.keys().append("x")

    assert populated.keys() == ["a", "b", "empty"]


def test_keys_containing_value_lists_each_key_once(populated: JghListDictionary[str, int]) -> None:
    assert populated.keys_containing_value(2) == ["a"]
    assert populated.keys_containing_value(3) == ["a", "b"]
    assert populated.keys_containing_value(99) == []


def test_keys_containing_value_never_matches_none(nullable: Nullable) -> None:
    assert nullable.keys_containing_value(None) == []


def test_keys_where_any_value(populated: JghListDictionary[str, int]) -> None:
    assert populated.keys_where_any_value(lambda v: v >= 4) == ["b"]
    assert populated.keys_where_any_value(lambda v: v == 3) == ["a", "b"]
    assert populated.keys_where_any_value(lambda v: v > 100) == []


def test_keys_where_any_value_lists_each_key_once(populated: JghListDictionary[str, int]) -> None:
    assert populated.keys_where_any_value(lambda v: v == 2) == ["a"]


# --- items ---


def test_items_gives_every_key_with_its_list_in_insertion_order(populated: JghListDictionary[str, int]) -> None:
    assert populated.items() == [("a", [1, 2, 2, 3]), ("b", [3, 4]), ("empty", [])]


def test_items_of_empty_instance_is_empty() -> None:
    assert JghListDictionary[str, int]().items() == []


def test_items_gives_copies_of_the_lists(populated: JghListDictionary[str, int]) -> None:
    for pair in populated.items():
        pair[1].append(99)

    assert populated.to_dict() == {"a": [1, 2, 2, 3], "b": [3, 4], "empty": []}


def test_items_supports_unpacking_in_a_loop(populated: JghListDictionary[str, int]) -> None:
    totals = {key: sum(values) for key, values in populated.items()}

    assert totals == {"a": 8, "b": 7, "empty": 0}


# --- value queries ---


def test_count_of_values_in_list(populated: JghListDictionary[str, int]) -> None:
    assert populated.count_of_values_in_list("a") == 4
    assert populated.count_of_values_in_list("empty") == 0
    assert populated.count_of_values_in_list("missing") == 0
    assert not populated.contains_key("missing")


def test_count_of_values_in_list_is_zero_for_none(nullable: Nullable) -> None:
    assert nullable.count_of_values_in_list(None) == 0


def test_values_for_missing_key_is_empty_and_does_not_add_key(populated: JghListDictionary[str, int]) -> None:
    assert populated["missing"] == []
    assert not populated.contains_key("missing")


def test_values_for_none_key_is_empty_and_does_not_raise(nullable: Nullable) -> None:
    assert nullable[None] == []
    assert nullable.count_of_keys == 2


def test_the_removed_get_values_method_is_gone(populated: JghListDictionary[str, int]) -> None:
    assert not hasattr(populated, "get_values")


def test_values_for_keys_where_includes_repeats(populated: JghListDictionary[str, int]) -> None:
    assert populated.values_for_keys_where(lambda k: k == "a") == [1, 2, 2, 3]
    assert populated.values_for_keys_where(lambda k: k in {"a", "b"}) == [1, 2, 2, 3, 3, 4]
    assert populated.values_for_keys_where(lambda k: k == "nope") == []


def test_all_values_includes_repeats(populated: JghListDictionary[str, int]) -> None:
    assert populated.all_values() == [1, 2, 2, 3, 3, 4]


def test_all_values_returns_a_new_list_each_time(populated: JghListDictionary[str, int]) -> None:
    populated.all_values().append(99)

    assert populated.all_values() == [1, 2, 2, 3, 3, 4]


def test_values_in_list_where(populated: JghListDictionary[str, int]) -> None:
    assert populated.values_in_list_where("a", lambda v: v == 2) == [2, 2]
    assert populated.values_in_list_where("missing", lambda _: True) == []
    assert not populated.contains_key("missing")


def test_values_in_list_where_is_empty_for_none(nullable: Nullable) -> None:
    assert nullable.values_in_list_where(None, lambda _: True) == []


def test_all_values_where(populated: JghListDictionary[str, int]) -> None:
    assert populated.all_values_where(lambda v: v % 2 == 1) == [1, 3, 3]


# --- key/value pairs ---


def test_key_value_pairs_includes_every_occurrence(populated: JghListDictionary[str, int]) -> None:
    assert populated.key_value_pairs() == [("a", 1), ("a", 2), ("a", 2), ("a", 3), ("b", 3), ("b", 4)]


def test_key_value_pairs_where(populated: JghListDictionary[str, int]) -> None:
    assert populated.key_value_pairs_where(lambda v: v == 3) == [("a", 3), ("b", 3)]
    assert populated.key_value_pairs_where(lambda v: v > 100) == []


def test_key_value_pairs_where_includes_every_occurrence(populated: JghListDictionary[str, int]) -> None:
    assert populated.key_value_pairs_where(lambda v: v == 2) == [("a", 2), ("a", 2)]


# --- counts ---


def test_counts_include_keys_with_empty_lists(populated: JghListDictionary[str, int]) -> None:
    assert populated.count_of_keys == 3
    assert populated.count_of_values == 6


def test_counts_follow_modification(populated: JghListDictionary[str, int]) -> None:
    populated.add_value_to_list("empty", 7)
    populated.remove_key("b")

    assert populated.count_of_keys == 2
    assert populated.count_of_values == 5


# --- reads never mutate ---


@pytest.mark.parametrize(
    "read",
    [
        pytest.param(lambda d: d["missing"], id="getitem"),
        pytest.param(lambda d: "missing" in d, id="in"),
        pytest.param(lambda d: d.contains_key("missing"), id="contains_key"),
        pytest.param(lambda d: d.contains_value_in_list("missing", 1), id="contains_value_in_list"),
        pytest.param(lambda d: d.contains_value_in_any_list(99), id="contains_value_in_any_list"),
        pytest.param(lambda d: d.keys(), id="keys"),
        pytest.param(lambda d: d.items(), id="items"),
        pytest.param(lambda d: d.keys_containing_value(99), id="keys_containing_value"),
        pytest.param(lambda d: d.keys_where_any_value(lambda v: v > 99), id="keys_where_any_value"),
        pytest.param(lambda d: d.count_of_values_in_list("missing"), id="count_of_values_in_list"),
        pytest.param(lambda d: d.values_for_keys_where(lambda k: k == "nope"), id="values_for_keys_where"),
        pytest.param(lambda d: d.all_values(), id="all_values"),
        pytest.param(lambda d: d.values_in_list_where("missing", lambda _: True), id="values_in_list_where"),
        pytest.param(lambda d: d.all_values_where(lambda _: True), id="all_values_where"),
        pytest.param(lambda d: d.key_value_pairs_where(lambda _: True), id="key_value_pairs_where"),
        pytest.param(lambda d: d.key_value_pairs(), id="key_value_pairs"),
        pytest.param(lambda d: d.count_of_keys, id="count_of_keys"),
        pytest.param(lambda d: d.count_of_values, id="count_of_values"),
        pytest.param(len, id="len"),
        pytest.param(bool, id="bool"),
        pytest.param(list, id="iter"),
        pytest.param(lambda d: list(reversed(d)), id="reversed"),
        pytest.param(lambda d: d.to_dict(), id="to_dict"),
        pytest.param(lambda d: d.copy(), id="copy"),
        pytest.param(lambda d: d.remove_key("missing"), id="remove_key_missing"),
        pytest.param(lambda d: d.remove_value_from_list("missing", 1), id="remove_value_from_list_missing"),
        pytest.param(lambda d: d.remove_value_from_all_lists(99), id="remove_value_from_all_lists_absent"),
        pytest.param(lambda d: d.clear_list("missing"), id="clear_list_missing"),
    ],
)
def test_read_leaves_the_contents_and_key_set_unchanged(
    populated: JghListDictionary[str, int], read: Callable[[JghListDictionary[str, int]], object]
) -> None:
    before = populated.to_dict()

    read(populated)

    assert populated.to_dict() == before
    assert populated.keys() == list(before)


@pytest.mark.parametrize(
    "read",
    [
        pytest.param(lambda d: d[None], id="getitem"),
        pytest.param(lambda d: None in d, id="in"),
        pytest.param(lambda d: d.contains_key(None), id="contains_key"),
        pytest.param(lambda d: d.contains_value_in_list(None, 1), id="contains_value_in_list_none_key"),
        pytest.param(lambda d: d.contains_value_in_list("a", None), id="contains_value_in_list_none_value"),
        pytest.param(lambda d: d.contains_value_in_any_list(None), id="contains_value_in_any_list"),
        pytest.param(lambda d: d.keys_containing_value(None), id="keys_containing_value"),
        pytest.param(lambda d: d.count_of_values_in_list(None), id="count_of_values_in_list"),
        pytest.param(lambda d: d.values_in_list_where(None, lambda _: True), id="values_in_list_where"),
        pytest.param(lambda d: d.remove_key(None), id="remove_key"),
        pytest.param(lambda d: d.remove_value_from_list(None, 1), id="remove_value_from_list"),
        pytest.param(lambda d: d.remove_value_from_all_lists(None), id="remove_value_from_all_lists"),
        pytest.param(lambda d: d.clear_list(None), id="clear_list"),
    ],
)
def test_none_queries_return_absent_and_leave_the_contents_unchanged(
    nullable: Nullable, read: Callable[[Nullable], object]
) -> None:
    read(nullable)

    assert nullable.to_dict() == {"a": [1, 2], "empty": []}


# --- indexer ---


def test_getitem_returns_a_copy_and_never_adds_a_key(populated: JghListDictionary[str, int]) -> None:
    populated["a"].append(99)

    assert populated["a"] == [1, 2, 2, 3]
    assert populated["missing"] == []
    assert not populated.contains_key("missing")


def test_appending_to_what_getitem_returns_changes_nothing(populated: JghListDictionary[str, int]) -> None:
    populated["empty"].append(1)

    assert populated["empty"] == []


def test_augmented_assignment_through_the_indexer_does_add_the_values(populated: JghListDictionary[str, int]) -> None:
    populated["empty"] += [1]
    populated["new"] += [2]

    assert populated["empty"] == [1]
    assert populated["new"] == [2]


def test_getitem_of_a_missing_key_returns_a_fresh_list_each_time(populated: JghListDictionary[str, int]) -> None:
    populated["missing"].append(1)

    assert populated["missing"] == []
    assert populated["missing"] is not populated["missing"]


def test_setitem_replaces_values_with_a_copy() -> None:
    d = JghListDictionary[str, int]()
    source = [1, 2]

    d["a"] = source
    source.append(3)

    assert d["a"] == [1, 2]


def test_setitem_does_not_share_a_list_between_keys() -> None:
    d = JghListDictionary[str, int]()
    shared = [1]

    d["a"] = shared
    d["b"] = shared
    d.add_value_to_list("a", 2)

    assert d["b"] == [1]


def test_setitem_replaces_an_existing_list_and_keeps_the_key_position(populated: JghListDictionary[str, int]) -> None:
    populated["a"] = [7]

    assert populated.keys() == ["a", "b", "empty"]
    assert populated["a"] == [7]


def test_setitem_with_an_empty_list_creates_the_key() -> None:
    d = JghListDictionary[str, int]()

    d["a"] = []

    assert d.keys() == ["a"]


def test_from_dict_does_not_make_keys_share_a_list() -> None:
    shared = [1]

    d = JghListDictionary.from_dict({"a": shared, "b": shared})
    d.add_value_to_list("a", 2)
    d.remove_value_from_list("b", 1)

    assert d.to_dict() == {"a": [1, 2], "b": []}
    assert shared == [1]


# --- unhashable values and arbitrary keys ---


def test_unhashable_values_work_everywhere() -> None:
    d = JghListDictionary[str, Item]()
    d.add_value_to_list("a", Item("x"))
    d.add_value_to_list("a", Item("y"))
    d.add_value_to_list("b", Item("x"))

    assert d.contains_value_in_list("a", Item("x"))
    assert d.contains_value_in_any_list(Item("y"))
    assert d.keys_containing_value(Item("x")) == ["a", "b"]
    assert d.remove_value_from_all_lists(Item("x")) == (2, ["a", "b"])
    assert d.all_values() == [Item("y")]


def test_unhashable_values_are_removed_by_equality() -> None:
    d = JghListDictionary[str, dict[str, int]]()
    d.add_values_to_list("a", [{"n": 1}, {"n": 1}, {"n": 2}])

    assert d.remove_value_from_list("a", {"n": 1}) == 2
    assert d["a"] == [{"n": 2}]


def test_arbitrary_hashable_objects_work_as_keys() -> None:
    d = JghListDictionary[Rider, str]()
    d.add_value_to_list(Rider("ann"), "x")
    d.add_value_to_list(Rider("bob"), "y")
    d.add_value_to_list(Rider("ann"), "z")

    assert d.keys() == [Rider("ann"), Rider("bob")]
    assert d[Rider("ann")] == ["x", "z"]
    assert Rider("bob") in d
    assert Rider("cat") not in d
    assert d.keys_containing_value("y") == [Rider("bob")]


# --- to_dict, from_dict and from_items ---


def test_to_dict_returns_plain_dict_with_all_keys_and_values(populated: JghListDictionary[str, int]) -> None:
    result = populated.to_dict()

    assert type(result) is dict
    assert result == {"a": [1, 2, 2, 3], "b": [3, 4], "empty": []}


def test_to_dict_of_empty_instance_is_empty_dict() -> None:
    assert JghListDictionary[str, int]().to_dict() == {}


def test_to_dict_reading_missing_key_raises_and_does_not_add_key(populated: JghListDictionary[str, int]) -> None:
    result = populated.to_dict()

    with pytest.raises(KeyError):
        _ = result["missing"]
    assert "missing" not in result


def test_to_dict_result_is_independent_of_the_object(populated: JghListDictionary[str, int]) -> None:
    result = populated.to_dict()

    result["a"].append(99)
    result["new"] = [1]
    del result["b"]

    assert populated["a"] == [1, 2, 2, 3]
    assert populated["b"] == [3, 4]
    assert not populated.contains_key("new")


def test_to_dict_object_is_independent_of_the_result(populated: JghListDictionary[str, int]) -> None:
    result = populated.to_dict()

    populated.add_value_to_list("a", 99)
    populated.remove_key("b")

    assert result == {"a": [1, 2, 2, 3], "b": [3, 4], "empty": []}


def test_to_dict_keeps_the_same_value_objects() -> None:
    d = JghListDictionary[str, list[int]]()
    inner = [1]
    d.add_value_to_list("a", inner)

    result = d.to_dict()

    assert result["a"][0] is inner


def test_to_dict_keeps_the_same_unhashable_dataclass_values() -> None:
    d = JghListDictionary[str, Item]()
    item = Item("x")
    d.add_value_to_list("a", item)

    result = d.to_dict()
    result["a"][0].name = "changed"

    assert result["a"][0] is item
    assert d["a"] == [Item("changed")]


def test_from_dict_builds_equivalent_instance() -> None:
    d = JghListDictionary.from_dict({"a": [1, 2, 2], "b": [3], "empty": []})

    assert d.keys() == ["a", "b", "empty"]
    assert d["a"] == [1, 2, 2]
    assert d["b"] == [3]
    assert d.contains_key("empty")
    assert d["empty"] == []


def test_from_dict_accepts_any_iterable_of_values() -> None:
    d = JghListDictionary.from_dict({"a": (1, 2), "b": range(3)})

    assert d.to_dict() == {"a": [1, 2], "b": [0, 1, 2]}


def test_from_dict_accepts_any_mapping() -> None:
    source: Mapping[str, list[int]] = {"a": [1]}

    assert JghListDictionary.from_dict(source).to_dict() == {"a": [1]}


def test_from_dict_of_empty_dict_is_empty() -> None:
    d = JghListDictionary[str, int].from_dict({})

    assert d.count_of_keys == 0


def test_from_dict_does_not_share_lists_with_the_source() -> None:
    source = {"a": [1, 2]}

    d = JghListDictionary.from_dict(source)
    source["a"].append(3)
    d.add_value_to_list("a", 4)

    assert source == {"a": [1, 2, 3]}
    assert d["a"] == [1, 2, 4]


def test_from_dict_keeps_the_same_value_objects() -> None:
    inner = [1]

    d = JghListDictionary.from_dict({"a": [inner]})
    inner.append(2)

    assert d["a"][0] is inner
    assert d["a"] == [[1, 2]]


def test_from_dict_keeps_repeats_and_empty_lists() -> None:
    d = JghListDictionary.from_dict({"a": [1, 1, 1], "empty": []})

    assert d["a"] == [1, 1, 1]
    assert d.keys() == ["a", "empty"]


def test_from_dict_returns_instance_of_calling_class() -> None:
    class Derived(JghListDictionary[str, int]):
        pass

    result = Derived.from_dict({"a": [1]})

    assert type(result) is Derived
    assert result["a"] == [1]


def test_from_items_groups_by_key_in_order_of_first_use() -> None:
    words = ["banana", "apple", "blueberry", "avocado", "cherry"]

    d = JghListDictionary[str, str].from_items(words, lambda w: w[0])

    assert d.to_dict() == {"b": ["banana", "blueberry"], "a": ["apple", "avocado"], "c": ["cherry"]}
    assert d.keys() == ["b", "a", "c"]


def test_from_items_with_a_value_selector_stores_the_projected_values() -> None:
    words = ["banana", "apple", "blueberry"]

    d = JghListDictionary[str, int].from_items(words, lambda w: w[0], len)

    assert d.to_dict() == {"b": [6, 9], "a": [5]}


def test_from_items_keeps_repeats() -> None:
    d = JghListDictionary[str, int].from_items([1, 1, 2], lambda n: "odd" if n % 2 else "even")

    assert d.to_dict() == {"odd": [1, 1], "even": [2]}


def test_from_items_of_nothing_is_empty() -> None:
    assert JghListDictionary[str, int].from_items([], str).count_of_keys == 0


def test_from_items_accepts_any_iterable() -> None:
    d = JghListDictionary[int, int].from_items(range(5), lambda n: n % 2)

    assert d.to_dict() == {0: [0, 2, 4], 1: [1, 3]}


def test_from_items_keeps_the_same_item_objects_and_supports_unhashable_items() -> None:
    first, second = Item("x"), Item("y")

    d = JghListDictionary[str, Item].from_items([first, second], lambda item: "all")

    assert d["all"][0] is first
    assert d["all"][1] is second


def test_from_items_returns_instance_of_calling_class() -> None:
    class Derived(JghListDictionary[int, int]):
        pass

    assert type(Derived.from_items([1], lambda n: n)) is Derived


def test_from_items_matches_the_loop_it_replaces() -> None:
    items = [("a", 1), ("b", 2), ("a", 3)]
    looped = JghListDictionary[str, tuple[str, int]]()
    for item in items:
        looped.add_value_to_list(item[0], item)

    assert JghListDictionary[str, tuple[str, int]].from_items(items, lambda item: item[0]) == looped


def test_round_trip_to_dict_then_from_dict_preserves_contents(populated: JghListDictionary[str, int]) -> None:
    clone = JghListDictionary.from_dict(populated.to_dict())

    assert clone.to_dict() == populated.to_dict()
    assert clone.keys() == populated.keys()
    clone.add_value_to_list("a", 99)
    assert populated["a"] == [1, 2, 2, 3]


def test_round_trip_preserves_key_order_that_is_not_sorted() -> None:
    d = JghListDictionary[str, int]()
    for key in ("z", "m", "a", "q"):
        d.add_value_to_list(key, 1)

    assert JghListDictionary.from_dict(d.to_dict()).keys() == ["z", "m", "a", "q"]


def test_json_round_trip_via_to_dict_and_from_dict(populated: JghListDictionary[str, int]) -> None:
    text = json.dumps(populated.to_dict())
    restored = JghListDictionary.from_dict(json.loads(text))

    assert text == '{"a": [1, 2, 2, 3], "b": [3, 4], "empty": []}'
    assert restored.to_dict() == populated.to_dict()
    assert restored.keys() == populated.keys()
    assert restored.contains_key("empty")


def test_json_round_trip_of_empty_instance() -> None:
    text = json.dumps(JghListDictionary[str, int]().to_dict())

    assert text == "{}"
    assert JghListDictionary.from_dict(json.loads(text)).count_of_keys == 0


def test_instance_is_not_directly_json_serializable(populated: JghListDictionary[str, int]) -> None:
    with pytest.raises(TypeError, match="not JSON serializable"):
        json.dumps(populated)


def test_json_round_trip_turns_non_string_keys_into_strings() -> None:
    d = JghListDictionary[int, str]()
    d.add_value_to_list(1, "x")

    restored = JghListDictionary.from_dict(json.loads(json.dumps(d.to_dict())))

    assert restored.to_dict() == {"1": ["x"]}


# --- copy ---


def test_copy_is_equal_but_independent(populated: JghListDictionary[str, int]) -> None:
    clone = populated.copy()

    clone.add_value_to_list("a", 99)
    clone.remove_key("b")

    assert clone is not populated
    assert populated.to_dict() == {"a": [1, 2, 2, 3], "b": [3, 4], "empty": []}


def test_copy_preserves_key_order_and_empty_keys(populated: JghListDictionary[str, int]) -> None:
    clone = populated.copy()

    assert clone.to_dict() == populated.to_dict()
    assert clone.keys() == ["a", "b", "empty"]


def test_copy_returns_instance_of_the_same_class() -> None:
    class Derived(JghListDictionary[str, int]):
        pass

    assert type(Derived().copy()) is Derived


def test_copy_keeps_the_same_value_objects_like_dict_copy() -> None:
    d = JghListDictionary[str, Item]()
    item = Item("x")
    d.add_value_to_list("a", item)

    assert d.copy()["a"][0] is item


def test_copy_copy_is_independent_and_shallow(populated: JghListDictionary[str, int]) -> None:
    clone = copy.copy(populated)

    clone.add_value_to_list("a", 99)
    clone.remove_key("b")

    assert type(clone) is JghListDictionary
    assert populated.to_dict() == {"a": [1, 2, 2, 3], "b": [3, 4], "empty": []}


def test_copy_copy_keeps_the_same_value_objects() -> None:
    d = JghListDictionary[str, Item]()
    item = Item("x")
    d.add_value_to_list("a", item)

    assert copy.copy(d)["a"][0] is item


def test_deepcopy_gives_independent_values() -> None:
    d = JghListDictionary[str, Item]()
    item = Item("x")
    d.add_value_to_list("a", item)

    clone = copy.deepcopy(d)
    clone["a"][0].name = "changed"

    assert clone["a"][0] is not item
    assert item.name == "x"
    assert type(clone) is JghListDictionary


# --- equality and repr ---


def test_equal_when_same_keys_and_lists(populated: JghListDictionary[str, int]) -> None:
    assert populated == populated.copy()
    assert JghListDictionary[str, int]() == JghListDictionary[str, int]()


def test_equality_ignores_key_order_but_not_value_order() -> None:
    first = JghListDictionary.from_dict({"a": [1, 2], "b": [3]})

    assert first == JghListDictionary.from_dict({"b": [3], "a": [1, 2]})
    assert first != JghListDictionary.from_dict({"a": [2, 1], "b": [3]})


def test_not_equal_when_a_key_or_value_differs(populated: JghListDictionary[str, int]) -> None:
    other = populated.copy()
    other.add_value_to_list("a", 99)
    missing_key = populated.copy()
    missing_key.remove_key("empty")

    assert populated != other
    assert populated != missing_key


def test_not_equal_to_a_plain_dict_or_other_types(populated: JghListDictionary[str, int]) -> None:
    assert populated != populated.to_dict()
    assert populated != 5
    assert populated != None  # noqa: E711 - exercises __eq__ with None


def test_is_unhashable_like_dict(populated: JghListDictionary[str, int]) -> None:
    with pytest.raises(TypeError):
        hash(populated)


def test_repr_shows_class_name_and_contents(populated: JghListDictionary[str, int]) -> None:
    class Derived(JghListDictionary[str, int]):
        pass

    assert repr(populated) == "JghListDictionary({'a': [1, 2, 2, 3], 'b': [3, 4], 'empty': []})"
    assert repr(Derived()) == "Derived({})"


# --- iteration, len and in ---


def test_iter_yields_keys_in_insertion_order(populated: JghListDictionary[str, int]) -> None:
    assert list(populated) == ["a", "b", "empty"]


def test_iter_terminates_on_empty_instance() -> None:
    assert list(JghListDictionary[str, int]()) == []


def test_iter_yields_keys_not_lists_and_terminates() -> None:
    d = JghListDictionary[str, int]()
    for index in range(12):
        d.add_value_to_list(f"k{index}", index)

    assert list(d) == [f"k{index}" for index in range(12)]


def test_iter_is_an_iterator_over_keys_so_pair_unpacking_fails(populated: JghListDictionary[str, int]) -> None:
    iterator: Iterator[str] = iter(populated)

    assert next(iterator) == "a"
    with pytest.raises(ValueError, match="not enough values to unpack"):
        for _key, _values in populated:  # type: ignore[str-unpack]
            pass


def test_iter_allows_modification_while_looping(populated: JghListDictionary[str, int]) -> None:
    for key in populated:
        populated.remove_key(key)

    assert populated.count_of_keys == 0


def test_iter_is_a_snapshot_so_added_keys_are_not_visited(populated: JghListDictionary[str, int]) -> None:
    visited: list[str] = []

    for key in populated:
        visited.append(key)
        populated.try_add_key(key + "2")

    assert visited == ["a", "b", "empty"]
    assert populated.keys() == ["a", "b", "empty", "a2", "b2", "empty2"]


def test_reversed_yields_keys_in_reverse_order_over_a_snapshot(populated: JghListDictionary[str, int]) -> None:
    visited: list[str] = []

    for key in reversed(populated):
        visited.append(key)
        populated.remove_key(key)

    assert visited == ["empty", "b", "a"]
    assert len(populated) == 0


def test_len_counts_keys_including_those_with_empty_lists(populated: JghListDictionary[str, int]) -> None:
    assert len(populated) == 3
    assert len(populated) == populated.count_of_keys


def test_empty_instance_is_falsy_and_populated_is_truthy(populated: JghListDictionary[str, int]) -> None:
    assert not JghListDictionary[str, int]()
    assert populated


def test_instance_with_only_an_empty_key_is_truthy() -> None:
    d = JghListDictionary[str, int]()
    d.try_add_key("a")

    assert d


def test_in_operator_matches_contains_key(populated: JghListDictionary[str, int]) -> None:
    assert "a" in populated
    assert "empty" in populated
    assert "missing" not in populated


def test_in_operator_terminates_for_absent_key_and_does_not_add_it(populated: JghListDictionary[str, int]) -> None:
    assert 12345 not in populated
    assert len(populated) == 3


def test_in_operator_is_false_for_none(nullable: Nullable) -> None:
    assert None not in nullable


def test_dict_comprehension_over_instance_matches_to_dict(populated: JghListDictionary[str, int]) -> None:
    assert {key: populated[key] for key in populated} == populated.to_dict()
