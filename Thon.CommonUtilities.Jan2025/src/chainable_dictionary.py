from __future__ import annotations

# Standard library imports
from collections.abc import Callable, Iterable, Mapping
from typing import TYPE_CHECKING, Literal, Self, cast, overload

if TYPE_CHECKING:
    from _typeshed import SupportsRichComparison

type _NaPosition = Literal["first", "last"]


def _sorted_entries[K, V](
    entries: Iterable[tuple[K, V]],
    key: Callable[[K, V], SupportsRichComparison | None],
    descending: bool,
    na_position: _NaPosition | None,
) -> list[tuple[K, V]]:
    """Sorts (key, value) entries by the key selector, placing None sort keys per na_position. Used by order_by."""

    def sort_key(entry: tuple[K, V]) -> tuple[int, SupportsRichComparison]:
        value = key(entry[0], entry[1])
        if na_position is None:
            if value is None:
                raise ValueError("order_by does not accept a None key unless na_position is given")
            return 0, value
        # A reversed sort flips the rank, so the Nones still land where na_position says.
        nones_rank_high = (na_position == "last") != descending
        if value is None:
            return (1 if nones_rank_high else 0), 0
        return (0 if nones_rank_high else 1), value

    return sorted(entries, key=sort_key, reverse=descending)


def _checked_selector[K, V](
    selector: Callable[[K, V], SupportsRichComparison], operation: str
) -> Callable[[tuple[K, V]], SupportsRichComparison]:
    """Wraps an entry selector so that a None result raises ValueError. Used by min_by and max_by."""

    def checked(entry: tuple[K, V]) -> SupportsRichComparison:
        selected = selector(entry[0], entry[1])
        if selected is None:
            raise ValueError(f"{operation} does not accept a None key")
        return selected

    return checked


class ChainableDictionary[TKey, TValue](dict[TKey, TValue]):
    """
    A regular dict with LINQ-style and C# Dictionary-style conveniences added. Every ChainableDictionary is a dict: all
    inherited behavior is unchanged, a missing key still raises KeyError, insertion order is kept, and None keys
    and None values are accepted like any other.

    Predicates and selectors that work on entries take the key and the value as two arguments, so write
    `d.filter(lambda key, value: ...)`. Methods that name only one of them (filter_keys, filter_values, map_values,
    map_keys) take just that one.

    Query and transform methods never modify the dictionary and never return it: they return a new ChainableDictionary,
    a new list or a plain value, so a result never shares state with the original (the keys and value objects
    themselves are not copied). The only methods that modify it are the C#-style mutators add, try_add, remove,
    remove_where, get_or_add and add_or_update, which return a value (a bool, a count or the stored value) and
    never the dictionary itself. Copies, and the | operator, return a ChainableDictionary where a plain dict would return
    a dict.

    Names follow C# (snake_case) and LINQ except where Python already has a built-in of the same meaning
    (map, filter, any, all). Where dict already does the job (get, pop, setdefault, update, `in`, `|`), no method
    is added; `key in d` is the test for a key and contains_key is provided only for readers who expect it.

    ChainableDictionary, ChainableList and Multimap are independent of one another: this module imports neither of the others.
    """

    # --- construction and operations that keep the ChainableDictionary type ---

    @overload
    @classmethod
    def from_items(cls, items: Iterable[TValue], key: Callable[[TValue], TKey]) -> Self: ...

    @overload
    @classmethod
    def from_items[T](cls, items: Iterable[T], key: Callable[[T], TKey], value: Callable[[T], TValue]) -> Self: ...

    @classmethod
    def from_items[T](
        cls,
        items: Iterable[T],
        key: Callable[[T], TKey],
        value: Callable[[T], TValue] | None = None,
    ) -> Self:
        """
        Creates a new instance of the calling class mapping each item's key to the item (or to the selected value,
        if given), like ChainableList.to_dictionary and C# ToDictionary().

        Raises:
            ValueError: If two items have the same key. Use ChainableList.group_by() or Multimap for that.
        """
        result: Self = cls()
        for item in items:
            item_key = key(item)
            if item_key in result:
                raise ValueError(f"from_items found a duplicate key: {item_key!r}")
            result[item_key] = cast("TValue", item if value is None else value(item))
        return result

    def copy(self) -> Self:
        """Returns a shallow copy, as a ChainableDictionary."""
        return type(self)(self)

    def __or__(self, other: dict[TKey, TValue], /) -> Self:  # type: ignore[override]
        result = self.copy()
        result.update(other)
        return result

    def __ror__(self, other: dict[TKey, TValue], /) -> Self:  # type: ignore[override]
        result = type(self)(other)
        result.update(self)
        return result

    # --- reading ---

    def contains_key(self, key: TKey) -> bool:
        """Returns True if the key is present, like C# ContainsKey. The same as `key in d`."""
        return key in self

    def contains_value(self, value: TValue) -> bool:
        """Returns True if any entry has the value, compared with ==, like C# ContainsValue. Values need not be hashable."""
        return value in self.values()

    @overload
    def first(self, predicate: Callable[[TKey, TValue], bool] | None = None) -> tuple[TKey, TValue] | None: ...

    @overload
    def first[D](
        self, predicate: Callable[[TKey, TValue], bool] | None = None, *, default: D
    ) -> tuple[TKey, TValue] | D: ...

    def first[D](
        self, predicate: Callable[[TKey, TValue], bool] | None = None, *, default: D | None = None
    ) -> tuple[TKey, TValue] | D | None:
        """
        Returns the first (key, value) entry (the first one for which the predicate is true, if given), or the
        default if there is none. Never raises.
        """
        return next((entry for entry in self.items() if predicate is None or predicate(*entry)), default)

    @overload
    def last(self, predicate: Callable[[TKey, TValue], bool] | None = None) -> tuple[TKey, TValue] | None: ...

    @overload
    def last[D](
        self, predicate: Callable[[TKey, TValue], bool] | None = None, *, default: D
    ) -> tuple[TKey, TValue] | D: ...

    def last[D](
        self, predicate: Callable[[TKey, TValue], bool] | None = None, *, default: D | None = None
    ) -> tuple[TKey, TValue] | D | None:
        """
        Returns the last (key, value) entry (the last one for which the predicate is true, if given), or the
        default if there is none. Never raises.
        """
        return next((entry for entry in reversed(self.items()) if predicate is None or predicate(*entry)), default)

    def any(self, predicate: Callable[[TKey, TValue], bool]) -> bool:
        """Returns True if the predicate is true for at least one entry. False for an empty dictionary."""
        return any(predicate(key, value) for key, value in self.items())

    def all(self, predicate: Callable[[TKey, TValue], bool]) -> bool:
        """Returns True if the predicate is true for every entry. True for an empty dictionary."""
        return all(predicate(key, value) for key, value in self.items())

    def min_by(self, selector: Callable[[TKey, TValue], SupportsRichComparison]) -> tuple[TKey, TValue]:
        """
        Returns the (key, value) entry with the smallest selected value (the first, if several tie).

        Raises:
            ValueError: If the dictionary is empty, or the selected value of an entry is None.
        """
        return min(self.items(), key=_checked_selector(selector, "min_by"))

    def max_by(self, selector: Callable[[TKey, TValue], SupportsRichComparison]) -> tuple[TKey, TValue]:
        """
        Returns the (key, value) entry with the largest selected value (the first, if several tie).

        Raises:
            ValueError: If the dictionary is empty, or the selected value of an entry is None.
        """
        return max(self.items(), key=_checked_selector(selector, "max_by"))

    # --- transforming ---

    def filter(self, predicate: Callable[[TKey, TValue], bool]) -> ChainableDictionary[TKey, TValue]:
        """Returns a new dictionary of the entries for which the predicate is true, in order."""
        return ChainableDictionary({key: value for key, value in self.items() if predicate(key, value)})

    def filter_keys(self, predicate: Callable[[TKey], bool]) -> ChainableDictionary[TKey, TValue]:
        """Returns a new dictionary of the entries whose key satisfies the predicate, in order."""
        return ChainableDictionary({key: value for key, value in self.items() if predicate(key)})

    def filter_values(self, predicate: Callable[[TValue], bool]) -> ChainableDictionary[TKey, TValue]:
        """Returns a new dictionary of the entries whose value satisfies the predicate, in order."""
        return ChainableDictionary({key: value for key, value in self.items() if predicate(value)})

    def partition(
        self, predicate: Callable[[TKey, TValue], bool]
    ) -> tuple[ChainableDictionary[TKey, TValue], ChainableDictionary[TKey, TValue]]:
        """Returns (entries for which the predicate is true, the remaining entries), each in original order."""
        matching: ChainableDictionary[TKey, TValue] = ChainableDictionary()
        remaining: ChainableDictionary[TKey, TValue] = ChainableDictionary()
        for key, value in self.items():
            (matching if predicate(key, value) else remaining)[key] = value
        return matching, remaining

    def map[U](self, function: Callable[[TKey, TValue], U]) -> list[U]:
        """Returns a new list of the results of applying the function to each entry, in order."""
        return [function(key, value) for key, value in self.items()]

    def map_values[U](self, function: Callable[[TValue], U]) -> ChainableDictionary[TKey, U]:
        """Returns a new dictionary with the same keys and each value replaced by the function's result."""
        return ChainableDictionary({key: function(value) for key, value in self.items()})

    def map_keys[U](self, function: Callable[[TKey], U]) -> ChainableDictionary[U, TValue]:
        """
        Returns a new dictionary with the same values and each key replaced by the function's result.

        Raises:
            ValueError: If two keys map to the same new key, as in LINQ's ToDictionary().
        """
        result: ChainableDictionary[U, TValue] = ChainableDictionary()
        for key, value in self.items():
            new_key = function(key)
            if new_key in result:
                raise ValueError(f"map_keys found a duplicate key: {new_key!r}")
            result[new_key] = value
        return result

    @overload
    def order_by(
        self, key: Callable[[TKey, TValue], SupportsRichComparison], *, descending: bool = False
    ) -> ChainableDictionary[TKey, TValue]: ...

    @overload
    def order_by(
        self,
        key: Callable[[TKey, TValue], SupportsRichComparison | None],
        *,
        descending: bool = False,
        na_position: _NaPosition,
    ) -> ChainableDictionary[TKey, TValue]: ...

    def order_by(
        self,
        key: Callable[[TKey, TValue], SupportsRichComparison | None],
        *,
        descending: bool = False,
        na_position: _NaPosition | None = None,
    ) -> ChainableDictionary[TKey, TValue]:
        """
        Returns a new dictionary whose entries are sorted by the selected key, ascending unless descending is true.
        The sort is stable. There is no then_by.

        Parameters:
        -----------
        na_position : "first" | "last" | None
            Where to put entries whose key is None, as in pandas sort_values(). If None (the default),
            a None key is an error.

        Raises:
            ValueError: If the key of an entry is None and na_position is not given.
            TypeError: If two keys cannot be compared with each other.
        """

        return ChainableDictionary(_sorted_entries(self.items(), key, descending, na_position))

    def merge(
        self,
        other: Mapping[TKey, TValue],
        resolve: Callable[[TKey, TValue, TValue], TValue] | None = None,
    ) -> ChainableDictionary[TKey, TValue]:
        """
        Returns a new dictionary of this one combined with the other. A key found in both keeps its position
        from this dictionary. Its value is the other's value, as with `|`, unless a resolve function is given;
        then it is resolve(key, this_value, other_value).
        """
        result: ChainableDictionary[TKey, TValue] = ChainableDictionary(self)
        for key, value in other.items():
            result[key] = value if resolve is None or key not in result else resolve(key, result[key], value)
        return result

    def except_keys(self, keys: Iterable[TKey]) -> ChainableDictionary[TKey, TValue]:
        """Returns a new dictionary without the entries whose key is in keys, like LINQ's Except. Order is kept."""
        excluded = set(keys)
        return ChainableDictionary({key: value for key, value in self.items() if key not in excluded})

    def intersect_keys(self, keys: Iterable[TKey]) -> ChainableDictionary[TKey, TValue]:
        """Returns a new dictionary of only the entries whose key is in keys, like LINQ's Intersect. Order is kept."""
        wanted = set(keys)
        return ChainableDictionary({key: value for key, value in self.items() if key in wanted})

    # --- modifying ---

    def add(self, key: TKey, value: TValue) -> None:
        """
        Adds a new entry, like C# Add.

        Raises:
            ValueError: If the key is already present. Nothing is changed.
        """
        if key in self:
            raise ValueError(f"an entry with the key {key!r} already exists")
        self[key] = value

    def try_add(self, key: TKey, value: TValue) -> bool:
        """Adds a new entry and returns True, or returns False and changes nothing if the key is present, like C# TryAdd."""
        if key in self:
            return False
        self[key] = value
        return True

    def remove(self, key: TKey) -> bool:
        """Removes the entry and returns True, or returns False if the key is absent, like C# Remove. Never raises."""
        if key not in self:
            return False
        del self[key]
        return True

    def remove_where(self, predicate: Callable[[TKey, TValue], bool]) -> int:
        """Removes every entry for which the predicate is true, like C# RemoveAll, and returns how many were removed."""
        doomed = [key for key, value in self.items() if predicate(key, value)]
        for key in doomed:
            del self[key]
        return len(doomed)

    def get_or_add(self, key: TKey, value_factory: Callable[[TKey], TValue]) -> TValue:
        """
        Returns the value for the key. If the key is absent, stores and returns value_factory(key); the factory
        is not called when the key is present. If the factory raises, nothing is added.
        """
        if key in self:
            return self[key]
        value = value_factory(key)
        self[key] = value
        return value

    def add_or_update(self, key: TKey, add_value: TValue, update: Callable[[TKey, TValue], TValue]) -> TValue:
        """
        Stores add_value if the key is absent; otherwise stores update(key, existing_value). Returns the stored
        value, as C# ConcurrentDictionary.AddOrUpdate does.
        """
        value = add_value if key not in self else update(key, self[key])
        self[key] = value
        return value
