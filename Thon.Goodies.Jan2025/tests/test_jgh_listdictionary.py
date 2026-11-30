import copy
import json
from collections.abc import Callable, Mapping, MutableMapping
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


@pytest.fixture
def populated() -> JghListDictionary[str, int]:
    d = JghListDictionary[str, int]()
    for value in (1, 2, 2, 3):
        d.append_value_to_list("a", value)
    for value in (3, 4):
        d.append_value_to_list("b", value)
    d.insert_key("empty")
    return d


@pytest.fixture
def nullable() -> JghListDictionary[str | None, int | None]:
    return JghListDictionary[str | None, int | None]()


# --- construction and isolation ---


def test_new_instance_is_empty() -> None:
    d = JghListDictionary[str, int]()

    assert d.count_of_keys == 0
    assert d.count_of_values == 0
    assert d.get_keys() == []


def test_instances_do_not_share_storage() -> None:
    first = JghListDictionary[str, int]()
    second = JghListDictionary[str, int]()

    first.append_value_to_list("a", 1)

    assert second.count_of_keys == 0


def test_instance_is_deliberately_not_a_mapping(populated: JghListDictionary[str, int]) -> None:
    assert not isinstance(populated, Mapping)
    assert not isinstance(populated, MutableMapping)


@pytest.mark.parametrize("name", ["count_of_keys", "count_of_values"])
def test_counts_are_read_only(populated: JghListDictionary[str, int], name: str) -> None:
    with pytest.raises(AttributeError):
        setattr(populated, name, 0)


# --- insert_key ---


def test_insert_key_adds_new_key_with_empty_list() -> None:
    d = JghListDictionary[str, int]()

    assert d.insert_key("a") is True
    assert d.get_keys() == ["a"]
    assert d.get_values("a") == []


def test_insert_key_returns_false_and_preserves_values_when_key_exists(
    populated: JghListDictionary[str, int],
) -> None:
    assert populated.insert_key("a") is False
    assert populated.get_values("a") == [1, 2, 2, 3]


def test_insert_key_rejects_none(nullable: JghListDictionary[str | None, int | None]) -> None:
    assert nullable.insert_key(None) is False
    assert nullable.count_of_keys == 0


# --- remove_key ---


def test_remove_key_returns_values_and_removes_key(populated: JghListDictionary[str, int]) -> None:
    assert populated.remove_key("b") == [3, 4]
    assert not populated.contains_key("b")


@pytest.mark.parametrize("key", ["missing", None])
def test_remove_key_returns_empty_list_for_missing_or_none_key(
    nullable: JghListDictionary[str | None, int | None], key: str | None
) -> None:
    nullable.append_value_to_list("a", 1)

    assert nullable.remove_key(key) == []
    assert nullable.get_keys() == ["a"]


def test_remove_key_returns_the_detached_list_itself(populated: JghListDictionary[str, int]) -> None:
    removed = populated.remove_key("a")
    populated.append_value_to_list("a", 5)
    removed.append(99)

    assert removed == [1, 2, 2, 3, 99]
    assert populated.get_values("a") == [5]


def test_remove_key_then_reinserting_puts_the_key_last(populated: JghListDictionary[str, int]) -> None:
    populated.remove_key("a")
    populated.insert_key("a")

    assert populated.get_keys() == ["b", "empty", "a"]


# --- append_value_to_list ---


def test_append_value_creates_key_and_keeps_duplicates() -> None:
    d = JghListDictionary[str, int]()

    d.append_value_to_list("a", 1)
    d.append_value_to_list("a", 1)

    assert d.get_values("a") == [1, 1]


@pytest.mark.parametrize(("key", "value"), [(None, 1), ("a", None), (None, None)])
def test_append_value_ignores_none_key_or_value(
    nullable: JghListDictionary[str | None, int | None], key: str | None, value: int | None
) -> None:
    nullable.append_value_to_list(key, value)

    assert nullable.count_of_keys == 0
    assert nullable.count_of_values == 0


def test_append_value_preserves_value_order() -> None:
    d = JghListDictionary[str, int]()

    for value in (3, 1, 2):
        d.append_value_to_list("a", value)

    assert d.get_values("a") == [3, 1, 2]


# --- remove_value_from_list ---


def test_remove_value_from_list_removes_all_occurrences(populated: JghListDictionary[str, int]) -> None:
    assert populated.remove_value_from_list("a", 2) == 2
    assert populated.get_values("a") == [1, 3]


def test_remove_value_from_list_keeps_the_key_when_list_becomes_empty() -> None:
    d = JghListDictionary[str, int]()
    d.append_value_to_list("a", 1)

    assert d.remove_value_from_list("a", 1) == 1
    assert d.contains_key("a")
    assert d.get_values("a") == []


def test_remove_value_from_list_returns_zero_for_absent_value(populated: JghListDictionary[str, int]) -> None:
    assert populated.remove_value_from_list("a", 99) == 0
    assert populated.get_values("a") == [1, 2, 2, 3]


def test_remove_value_from_list_does_not_create_missing_key(populated: JghListDictionary[str, int]) -> None:
    assert populated.remove_value_from_list("missing", 1) == 0
    assert not populated.contains_key("missing")


@pytest.mark.parametrize(("key", "value"), [(None, 1), ("a", None)])
def test_remove_value_from_list_returns_zero_for_none(
    nullable: JghListDictionary[str | None, int | None], key: str | None, value: int | None
) -> None:
    nullable.append_value_to_list("a", 1)

    assert nullable.remove_value_from_list(key, value) == 0
    assert nullable.get_values("a") == [1]


def test_remove_value_from_list_leaves_other_lists_alone(populated: JghListDictionary[str, int]) -> None:
    populated.remove_value_from_list("a", 3)

    assert populated.get_values("b") == [3, 4]


# --- remove_value_from_all_lists ---


def test_remove_value_from_all_lists_reports_count_and_keys(populated: JghListDictionary[str, int]) -> None:
    count, keys = populated.remove_value_from_all_lists(3)

    assert count == 2
    assert sorted(keys) == ["a", "b"]
    assert populated.get_values("a") == [1, 2, 2]
    assert populated.get_values("b") == [4]


def test_remove_value_from_all_lists_reports_keys_in_insertion_order(populated: JghListDictionary[str, int]) -> None:
    assert populated.remove_value_from_all_lists(3) == (2, ["a", "b"])


def test_remove_value_from_all_lists_counts_repeats_within_a_list(populated: JghListDictionary[str, int]) -> None:
    assert populated.remove_value_from_all_lists(2) == (2, ["a"])


def test_remove_value_from_all_lists_returns_nothing_for_absent_value(populated: JghListDictionary[str, int]) -> None:
    assert populated.remove_value_from_all_lists(99) == (0, [])


def test_remove_value_from_all_lists_returns_nothing_for_none(
    nullable: JghListDictionary[str | None, int | None],
) -> None:
    nullable.append_value_to_list("a", 1)

    assert nullable.remove_value_from_all_lists(None) == (0, [])


def test_remove_value_from_all_lists_on_empty_dictionary() -> None:
    assert JghListDictionary[str, int]().remove_value_from_all_lists(1) == (0, [])


def test_remove_value_from_all_lists_keeps_every_key(populated: JghListDictionary[str, int]) -> None:
    populated.remove_value_from_all_lists(4)
    populated.remove_value_from_all_lists(3)

    assert populated.get_keys() == ["a", "b", "empty"]
    assert populated.get_values("b") == []


# --- deduplicate_values_per_list ---


def test_deduplicate_keeps_first_occurrence_and_order(populated: JghListDictionary[str, int]) -> None:
    populated.deduplicate_values_per_list()

    assert populated.get_values("a") == [1, 2, 3]
    assert populated.get_values("b") == [3, 4]


def test_deduplicate_keeps_the_first_of_several_unsorted_repeats() -> None:
    d = JghListDictionary[str, int]()
    for value in (3, 1, 3, 2, 1):
        d.append_value_to_list("a", value)

    d.deduplicate_values_per_list()

    assert d.get_values("a") == [3, 1, 2]


def test_deduplicate_only_works_within_each_list(populated: JghListDictionary[str, int]) -> None:
    populated.deduplicate_values_per_list()

    assert populated.contains_value_in_list("a", 3)
    assert populated.contains_value_in_list("b", 3)


def test_deduplicate_keeps_keys_and_supports_unhashable_values() -> None:
    d = JghListDictionary[str, list[int]]()
    d.append_value_to_list("a", [1])
    d.append_value_to_list("a", [1])
    d.insert_key("empty")

    d.deduplicate_values_per_list()

    assert d.get_values("a") == [[1]]
    assert d.contains_key("empty")


def test_deduplicate_keeps_the_first_of_equal_unhashable_objects() -> None:
    first, second = Item("x"), Item("x")
    d = JghListDictionary[str, Item]()
    d.append_value_to_list("a", first)
    d.append_value_to_list("a", second)

    d.deduplicate_values_per_list()

    assert len(d["a"]) == 1
    assert d["a"][0] is first


def test_deduplicate_does_not_change_the_counts_of_keys(populated: JghListDictionary[str, int]) -> None:
    populated.deduplicate_values_per_list()

    assert populated.count_of_keys == 3
    assert populated.count_of_values == 5


# --- clear_all_values_from_list / clear_everything_everywhere ---


def test_clear_all_values_from_list_empties_list_and_keeps_key(populated: JghListDictionary[str, int]) -> None:
    assert populated.clear_all_values_from_list("a") == 4
    assert populated.contains_key("a")
    assert populated.get_value_count_for_key("a") == 0


def test_clear_all_values_from_list_returns_zero_for_missing_key(populated: JghListDictionary[str, int]) -> None:
    assert populated.clear_all_values_from_list("missing") == 0
    assert not populated.contains_key("missing")


def test_clear_all_values_from_list_returns_zero_for_none(
    nullable: JghListDictionary[str | None, int | None],
) -> None:
    assert nullable.clear_all_values_from_list(None) == 0


def test_clear_all_values_from_list_leaves_other_lists_alone(populated: JghListDictionary[str, int]) -> None:
    populated.clear_all_values_from_list("a")

    assert populated.get_values("b") == [3, 4]


def test_clear_everything_everywhere_returns_original_counts(populated: JghListDictionary[str, int]) -> None:
    assert populated.clear_everything_everywhere() == (3, 6)
    assert populated.count_of_keys == 0
    assert populated.count_of_values == 0


def test_clear_everything_everywhere_on_empty_instance() -> None:
    assert JghListDictionary[str, int]().clear_everything_everywhere() == (0, 0)


def test_instance_is_reusable_after_clear_everything_everywhere(populated: JghListDictionary[str, int]) -> None:
    populated.clear_everything_everywhere()
    populated.append_value_to_list("z", 1)

    assert populated.to_dict() == {"z": [1]}


# --- contains_* ---


def test_contains_key(populated: JghListDictionary[str, int]) -> None:
    assert populated.contains_key("a")
    assert populated.contains_key("empty")
    assert not populated.contains_key("missing")


def test_contains_key_does_not_add_the_key(populated: JghListDictionary[str, int]) -> None:
    populated.contains_key("missing")

    assert populated.count_of_keys == 3


def test_contains_key_is_false_for_none(nullable: JghListDictionary[str | None, int | None]) -> None:
    assert not nullable.contains_key(None)


def test_contains_value_in_list(populated: JghListDictionary[str, int]) -> None:
    assert populated.contains_value_in_list("a", 2)
    assert not populated.contains_value_in_list("a", 4)
    assert not populated.contains_value_in_list("missing", 1)
    assert not populated.contains_key("missing")


@pytest.mark.parametrize(("key", "value"), [(None, 1), ("a", None)])
def test_contains_value_in_list_is_false_for_none(
    nullable: JghListDictionary[str | None, int | None], key: str | None, value: int | None
) -> None:
    nullable.append_value_to_list("a", 1)

    assert not nullable.contains_value_in_list(key, value)


def test_contains_value_in_any_list(populated: JghListDictionary[str, int]) -> None:
    assert populated.contains_value_in_any_list(4)
    assert not populated.contains_value_in_any_list(99)


def test_contains_value_in_any_list_is_false_for_none(
    nullable: JghListDictionary[str | None, int | None],
) -> None:
    nullable.append_value_to_list("a", 1)

    assert not nullable.contains_value_in_any_list(None)


# --- key queries ---


def test_get_keys_preserves_insertion_order(populated: JghListDictionary[str, int]) -> None:
    assert populated.get_keys() == ["a", "b", "empty"]


def test_get_keys_returns_a_copy(populated: JghListDictionary[str, int]) -> None:
    populated.get_keys().append("x")

    assert populated.get_keys() == ["a", "b", "empty"]


def test_get_keys_containing_value_lists_each_key_once(populated: JghListDictionary[str, int]) -> None:
    assert populated.get_keys_containing_value(2) == ["a"]
    assert populated.get_keys_containing_value(3) == ["a", "b"]
    assert populated.get_keys_containing_value(99) == []


def test_get_keys_containing_value_never_matches_none(nullable: JghListDictionary[str | None, int | None]) -> None:
    nullable.append_value_to_list("a", 1)
    nullable.append_value_to_list("a", None)

    assert nullable.get_keys_containing_value(None) == []


def test_get_keys_containing_selected_values(populated: JghListDictionary[str, int]) -> None:
    assert populated.get_keys_containing_selected_values(lambda v: v >= 4) == ["b"]
    assert populated.get_keys_containing_selected_values(lambda v: v == 3) == ["a", "b"]
    assert populated.get_keys_containing_selected_values(lambda v: v > 100) == []


def test_get_keys_containing_selected_values_lists_each_key_once(populated: JghListDictionary[str, int]) -> None:
    assert populated.get_keys_containing_selected_values(lambda v: v == 2) == ["a"]


# --- value queries ---


def test_get_value_count_for_key(populated: JghListDictionary[str, int]) -> None:
    assert populated.get_value_count_for_key("a") == 4
    assert populated.get_value_count_for_key("empty") == 0
    assert populated.get_value_count_for_key("missing") == 0
    assert not populated.contains_key("missing")


def test_get_value_count_for_key_is_zero_for_none(
    nullable: JghListDictionary[str | None, int | None],
) -> None:
    assert nullable.get_value_count_for_key(None) == 0


def test_get_values_returns_a_copy(populated: JghListDictionary[str, int]) -> None:
    populated.get_values("a").append(99)

    assert populated.get_values("a") == [1, 2, 2, 3]


def test_get_values_for_missing_key_is_empty_and_does_not_add_key(populated: JghListDictionary[str, int]) -> None:
    assert populated.get_values("missing") == []
    assert not populated.contains_key("missing")


def test_get_values_raises_for_none_key(nullable: JghListDictionary[str | None, int | None]) -> None:
    with pytest.raises(ValueError, match="key cannot be None"):
        nullable.get_values(None)


def test_get_values_raises_exactly_value_error_for_none_key(
    nullable: JghListDictionary[str | None, int | None],
) -> None:
    with pytest.raises(ValueError, match=r"^key cannot be None$") as excinfo:
        nullable.get_values(None)

    assert type(excinfo.value) is ValueError
    assert nullable.count_of_keys == 0


def test_getitem_with_none_key_returns_empty_list_instead_of_raising(
    nullable: JghListDictionary[str | None, int | None],
) -> None:
    assert nullable[None] == []
    assert nullable.count_of_keys == 0


def test_get_values_for_keys_includes_repeats(populated: JghListDictionary[str, int]) -> None:
    assert populated.get_values_for_keys(lambda k: k == "a") == [1, 2, 2, 3]
    assert populated.get_values_for_keys(lambda k: k in {"a", "b"}) == [1, 2, 2, 3, 3, 4]
    assert populated.get_values_for_keys(lambda k: k == "nope") == []


def test_get_values_for_all_includes_repeats(populated: JghListDictionary[str, int]) -> None:
    assert populated.get_values_for_all() == [1, 2, 2, 3, 3, 4]


def test_get_values_for_all_returns_a_new_list_each_time(populated: JghListDictionary[str, int]) -> None:
    populated.get_values_for_all().append(99)

    assert populated.get_values_for_all() == [1, 2, 2, 3, 3, 4]


def test_get_selected_values_from_key(populated: JghListDictionary[str, int]) -> None:
    assert populated.get_selected_values_from_key("a", lambda v: v == 2) == [2, 2]
    assert populated.get_selected_values_from_key("missing", lambda _: True) == []
    assert not populated.contains_key("missing")


def test_get_selected_values_from_key_is_empty_for_none(
    nullable: JghListDictionary[str | None, int | None],
) -> None:
    assert nullable.get_selected_values_from_key(None, lambda _: True) == []


def test_get_selected_values_from_all(populated: JghListDictionary[str, int]) -> None:
    assert populated.get_selected_values_from_all(lambda v: v % 2 == 1) == [1, 3, 3]


# --- key/value pairs ---


def test_get_key_value_pairs_includes_every_occurrence(populated: JghListDictionary[str, int]) -> None:
    assert populated.get_key_value_pairs() == [("a", 1), ("a", 2), ("a", 2), ("a", 3), ("b", 3), ("b", 4)]


def test_get_key_value_pairs_containing_selected_values(populated: JghListDictionary[str, int]) -> None:
    assert populated.get_key_value_pairs_containing_selected_values(lambda v: v == 3) == [("a", 3), ("b", 3)]
    assert populated.get_key_value_pairs_containing_selected_values(lambda v: v > 100) == []


def test_get_key_value_pairs_containing_selected_values_includes_every_occurrence(
    populated: JghListDictionary[str, int],
) -> None:
    assert populated.get_key_value_pairs_containing_selected_values(lambda v: v == 2) == [("a", 2), ("a", 2)]


# --- counts ---


def test_counts_include_keys_with_empty_lists(populated: JghListDictionary[str, int]) -> None:
    assert populated.count_of_keys == 3
    assert populated.count_of_values == 6


def test_counts_follow_modification(populated: JghListDictionary[str, int]) -> None:
    populated.append_value_to_list("empty", 7)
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
        pytest.param(lambda d: d.get_keys(), id="get_keys"),
        pytest.param(lambda d: d.get_keys_containing_value(99), id="get_keys_containing_value"),
        pytest.param(
            lambda d: d.get_keys_containing_selected_values(lambda v: v > 99), id="get_keys_containing_selected_values"
        ),
        pytest.param(lambda d: d.get_value_count_for_key("missing"), id="get_value_count_for_key"),
        pytest.param(lambda d: d.get_values("missing"), id="get_values"),
        pytest.param(lambda d: d.get_values_for_keys(lambda k: k == "nope"), id="get_values_for_keys"),
        pytest.param(lambda d: d.get_values_for_all(), id="get_values_for_all"),
        pytest.param(lambda d: d.get_selected_values_from_key("missing", lambda _: True), id="selected_from_key"),
        pytest.param(lambda d: d.get_selected_values_from_all(lambda _: True), id="selected_from_all"),
        pytest.param(
            lambda d: d.get_key_value_pairs_containing_selected_values(lambda _: True), id="pairs_containing_selected"
        ),
        pytest.param(lambda d: d.get_key_value_pairs(), id="get_key_value_pairs"),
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
        pytest.param(lambda d: d.clear_all_values_from_list("missing"), id="clear_all_values_from_list_missing"),
    ],
)
def test_read_leaves_the_contents_and_key_set_unchanged(
    populated: JghListDictionary[str, int], read: Callable[[JghListDictionary[str, int]], object]
) -> None:
    before = populated.to_dict()

    read(populated)

    assert populated.to_dict() == before
    assert populated.get_keys() == list(before)


@pytest.mark.parametrize(
    "read",
    [
        pytest.param(lambda d: d[None], id="getitem"),
        pytest.param(lambda d: None in d, id="in"),
        pytest.param(lambda d: d.contains_key(None), id="contains_key"),
        pytest.param(lambda d: d.contains_value_in_list(None, 1), id="contains_value_in_list_none_key"),
        pytest.param(lambda d: d.contains_value_in_list("a", None), id="contains_value_in_list_none_value"),
        pytest.param(lambda d: d.contains_value_in_any_list(None), id="contains_value_in_any_list"),
        pytest.param(lambda d: d.get_keys_containing_value(None), id="get_keys_containing_value"),
        pytest.param(lambda d: d.get_value_count_for_key(None), id="get_value_count_for_key"),
        pytest.param(lambda d: d.get_selected_values_from_key(None, lambda _: True), id="selected_from_key"),
        pytest.param(lambda d: d.remove_key(None), id="remove_key"),
        pytest.param(lambda d: d.remove_value_from_list(None, 1), id="remove_value_from_list"),
        pytest.param(lambda d: d.remove_value_from_all_lists(None), id="remove_value_from_all_lists"),
        pytest.param(lambda d: d.clear_all_values_from_list(None), id="clear_all_values_from_list"),
    ],
)
def test_none_queries_leave_the_contents_unchanged(
    nullable: JghListDictionary[str | None, int | None],
    read: Callable[[JghListDictionary[str | None, int | None]], object],
) -> None:
    nullable.append_value_to_list("a", 1)

    read(nullable)

    assert nullable.to_dict() == {"a": [1]}


# --- indexer ---


def test_getitem_returns_a_copy_and_never_adds_a_key(populated: JghListDictionary[str, int]) -> None:
    populated["a"].append(99)

    assert populated["a"] == [1, 2, 2, 3]
    assert populated["missing"] == []
    assert not populated.contains_key("missing")


def test_getitem_of_a_missing_key_returns_a_fresh_list_each_time(populated: JghListDictionary[str, int]) -> None:
    populated["missing"].append(1)

    assert populated["missing"] == []
    assert populated["missing"] is not populated["missing"]


def test_setitem_replaces_values_with_a_copy() -> None:
    d = JghListDictionary[str, int]()
    source = [1, 2]

    d["a"] = source
    source.append(3)

    assert d.get_values("a") == [1, 2]


def test_setitem_does_not_share_a_list_between_keys() -> None:
    d = JghListDictionary[str, int]()
    shared = [1]

    d["a"] = shared
    d["b"] = shared
    d.append_value_to_list("a", 2)

    assert d.get_values("b") == [1]


def test_setitem_replaces_an_existing_list_and_keeps_the_key_position(populated: JghListDictionary[str, int]) -> None:
    populated["a"] = [7]

    assert populated.get_keys() == ["a", "b", "empty"]
    assert populated.get_values("a") == [7]


def test_setitem_with_an_empty_list_creates_the_key() -> None:
    d = JghListDictionary[str, int]()

    d["a"] = []

    assert d.get_keys() == ["a"]


def test_setitem_ignores_a_none_key(nullable: JghListDictionary[str | None, int | None]) -> None:
    nullable[None] = [1]

    assert nullable.count_of_keys == 0
    assert None not in nullable


def test_setitem_drops_none_values(nullable: JghListDictionary[str | None, int | None]) -> None:
    nullable["a"] = [None, 1, None, 2]

    assert nullable.get_values("a") == [1, 2]


# --- no aliasing ---


def test_inserted_keys_do_not_share_a_list() -> None:
    d = JghListDictionary[str, int]()
    d.insert_key("a")
    d.insert_key("b")

    d.append_value_to_list("a", 1)

    assert d.get_values("b") == []


def test_appending_to_one_key_never_affects_another(populated: JghListDictionary[str, int]) -> None:
    populated.append_value_to_list("empty", 5)

    assert populated.get_values("a") == [1, 2, 2, 3]
    assert populated.get_values("b") == [3, 4]


def test_from_dict_does_not_make_keys_share_a_list() -> None:
    shared = [1]

    d = JghListDictionary.from_dict({"a": shared, "b": shared})
    d.append_value_to_list("a", 2)
    d.remove_value_from_list("b", 1)

    assert d.to_dict() == {"a": [1, 2], "b": []}
    assert shared == [1]


# --- unhashable values and arbitrary keys ---


def test_unhashable_values_work_everywhere() -> None:
    d = JghListDictionary[str, Item]()
    d.append_value_to_list("a", Item("x"))
    d.append_value_to_list("a", Item("y"))
    d.append_value_to_list("b", Item("x"))

    assert d.contains_value_in_list("a", Item("x"))
    assert d.contains_value_in_any_list(Item("y"))
    assert d.get_keys_containing_value(Item("x")) == ["a", "b"]
    assert d.remove_value_from_all_lists(Item("x")) == (2, ["a", "b"])
    assert d.get_values_for_all() == [Item("y")]


def test_unhashable_values_are_removed_by_equality() -> None:
    d = JghListDictionary[str, dict[str, int]]()
    d.append_value_to_list("a", {"n": 1})
    d.append_value_to_list("a", {"n": 1})
    d.append_value_to_list("a", {"n": 2})

    assert d.remove_value_from_list("a", {"n": 1}) == 2
    assert d.get_values("a") == [{"n": 2}]


def test_arbitrary_hashable_objects_work_as_keys() -> None:
    d = JghListDictionary[Rider, str]()
    d.append_value_to_list(Rider("ann"), "x")
    d.append_value_to_list(Rider("bob"), "y")
    d.append_value_to_list(Rider("ann"), "z")

    assert d.get_keys() == [Rider("ann"), Rider("bob")]
    assert d[Rider("ann")] == ["x", "z"]
    assert Rider("bob") in d
    assert Rider("cat") not in d
    assert d.get_keys_containing_value("y") == [Rider("bob")]


# --- to_dict and from_dict ---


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

    assert populated.get_values("a") == [1, 2, 2, 3]
    assert populated.get_values("b") == [3, 4]
    assert not populated.contains_key("new")


def test_to_dict_object_is_independent_of_the_result(populated: JghListDictionary[str, int]) -> None:
    result = populated.to_dict()

    populated.append_value_to_list("a", 99)
    populated.remove_key("b")

    assert result == {"a": [1, 2, 2, 3], "b": [3, 4], "empty": []}


def test_to_dict_keeps_the_same_value_objects() -> None:
    d = JghListDictionary[str, list[int]]()
    inner = [1]
    d.append_value_to_list("a", inner)

    result = d.to_dict()

    assert result["a"][0] is inner


def test_to_dict_keeps_the_same_unhashable_dataclass_values() -> None:
    d = JghListDictionary[str, Item]()
    item = Item("x")
    d.append_value_to_list("a", item)

    result = d.to_dict()
    result["a"][0].name = "changed"

    assert result["a"][0] is item
    assert d["a"] == [Item("changed")]


def test_from_dict_builds_equivalent_instance() -> None:
    d = JghListDictionary.from_dict({"a": [1, 2, 2], "b": [3], "empty": []})

    assert d.get_keys() == ["a", "b", "empty"]
    assert d.get_values("a") == [1, 2, 2]
    assert d.get_values("b") == [3]
    assert d.contains_key("empty")
    assert d.get_values("empty") == []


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
    d.append_value_to_list("a", 4)

    assert source == {"a": [1, 2, 3]}
    assert d.get_values("a") == [1, 2, 4]


def test_from_dict_keeps_the_same_value_objects() -> None:
    inner = [1]

    d = JghListDictionary.from_dict({"a": [inner]})
    inner.append(2)

    assert d["a"][0] is inner
    assert d.get_values("a") == [[1, 2]]


def test_from_dict_skips_none_keys_and_none_values() -> None:
    source: dict[str | None, list[int | None]] = {None: [1], "a": [None, 2, None], "b": [None]}

    d = JghListDictionary.from_dict(source)

    assert d.to_dict() == {"a": [2], "b": []}


def test_from_dict_keeps_repeats_and_empty_lists() -> None:
    d = JghListDictionary.from_dict({"a": [1, 1, 1], "empty": []})

    assert d.get_values("a") == [1, 1, 1]
    assert d.get_keys() == ["a", "empty"]


def test_from_dict_returns_instance_of_calling_class() -> None:
    class Derived(JghListDictionary[str, int]):
        pass

    result = Derived.from_dict({"a": [1]})

    assert type(result) is Derived
    assert result.get_values("a") == [1]


def test_round_trip_to_dict_then_from_dict_preserves_contents(populated: JghListDictionary[str, int]) -> None:
    clone = JghListDictionary.from_dict(populated.to_dict())

    assert clone.to_dict() == populated.to_dict()
    assert clone.get_keys() == populated.get_keys()
    clone.append_value_to_list("a", 99)
    assert populated.get_values("a") == [1, 2, 2, 3]


def test_round_trip_preserves_key_order_that_is_not_sorted() -> None:
    d = JghListDictionary[str, int]()
    for key in ("z", "m", "a", "q"):
        d.append_value_to_list(key, 1)

    assert JghListDictionary.from_dict(d.to_dict()).get_keys() == ["z", "m", "a", "q"]


def test_json_round_trip_via_to_dict_and_from_dict(populated: JghListDictionary[str, int]) -> None:
    text = json.dumps(populated.to_dict())
    restored = JghListDictionary.from_dict(json.loads(text))

    assert text == '{"a": [1, 2, 2, 3], "b": [3, 4], "empty": []}'
    assert restored.to_dict() == populated.to_dict()
    assert restored.get_keys() == populated.get_keys()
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
    d.append_value_to_list(1, "x")

    restored = JghListDictionary.from_dict(json.loads(json.dumps(d.to_dict())))

    assert restored.to_dict() == {"1": ["x"]}


# --- copy ---


def test_copy_is_equal_but_independent(populated: JghListDictionary[str, int]) -> None:
    clone = populated.copy()

    clone.append_value_to_list("a", 99)
    clone.remove_key("b")

    assert clone is not populated
    assert populated.to_dict() == {"a": [1, 2, 2, 3], "b": [3, 4], "empty": []}


def test_copy_preserves_key_order_and_empty_keys(populated: JghListDictionary[str, int]) -> None:
    clone = populated.copy()

    assert clone.to_dict() == populated.to_dict()
    assert clone.get_keys() == ["a", "b", "empty"]


def test_copy_returns_instance_of_the_same_class() -> None:
    class Derived(JghListDictionary[str, int]):
        pass

    assert type(Derived().copy()) is Derived


def test_copy_keeps_the_same_value_objects_like_dict_copy() -> None:
    d = JghListDictionary[str, Item]()
    item = Item("x")
    d.append_value_to_list("a", item)

    assert d.copy()["a"][0] is item


def test_copy_copy_is_independent_and_shallow(populated: JghListDictionary[str, int]) -> None:
    clone = copy.copy(populated)

    clone.append_value_to_list("a", 99)
    clone.remove_key("b")

    assert type(clone) is JghListDictionary
    assert populated.to_dict() == {"a": [1, 2, 2, 3], "b": [3, 4], "empty": []}


def test_copy_copy_keeps_the_same_value_objects() -> None:
    d = JghListDictionary[str, Item]()
    item = Item("x")
    d.append_value_to_list("a", item)

    assert copy.copy(d)["a"][0] is item


def test_deepcopy_gives_independent_values() -> None:
    d = JghListDictionary[str, Item]()
    item = Item("x")
    d.append_value_to_list("a", item)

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
    other.append_value_to_list("a", 99)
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
        d.append_value_to_list(f"k{index}", index)

    assert list(d) == [f"k{index}" for index in range(12)]


def test_iter_allows_modification_while_looping(populated: JghListDictionary[str, int]) -> None:
    for key in populated:
        populated.remove_key(key)

    assert populated.count_of_keys == 0


def test_iter_is_a_snapshot_so_added_keys_are_not_visited(populated: JghListDictionary[str, int]) -> None:
    visited: list[str] = []

    for key in populated:
        visited.append(key)
        populated.insert_key(key + "2")

    assert visited == ["a", "b", "empty"]
    assert populated.get_keys() == ["a", "b", "empty", "a2", "b2", "empty2"]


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
    d.insert_key("a")

    assert d


def test_in_operator_matches_contains_key(populated: JghListDictionary[str, int]) -> None:
    assert "a" in populated
    assert "empty" in populated
    assert "missing" not in populated


def test_in_operator_terminates_for_absent_key_and_does_not_add_it(populated: JghListDictionary[str, int]) -> None:
    assert 12345 not in populated
    assert len(populated) == 3


def test_in_operator_is_false_for_none(nullable: JghListDictionary[str | None, int | None]) -> None:
    assert None not in nullable


def test_dict_comprehension_over_instance_matches_to_dict(
    populated: JghListDictionary[str, int],
) -> None:
    assert {key: populated[key] for key in populated} == populated.to_dict()
