from __future__ import annotations

# Standard library imports
from collections.abc import Callable, Iterable, Iterator, Mapping
from typing import ClassVar, Self, cast, overload


def _throw_if_key_is_none(key: object) -> None:
    """The one place the None rule is applied to keys."""
    if key is None:
        raise ValueError("key cannot be None")


def _checked_values[T](key: object, values: Iterable[T]) -> list[T]:
    """
    Returns a new list of the values, in order. The one place the None rule is applied to values.

    Raises:
        ValueError: If any value is None. Nothing has been changed by then, because the caller has not yet written.
    """
    checked = list(values)
    if any(value is None for value in checked):
        raise ValueError(f"value cannot be None (key: {key!r})")
    return checked


def _has_value[T](values: list[T], value: T) -> bool:
    """True if the value is in the list by equality. None is never a match."""
    return value is not None and value in values


def _remove_all[T](values: list[T], value: T) -> int:
    """Removes every occurrence of the value from the list, in place, and returns how many there were."""
    if value is None:
        return 0
    kept = [item for item in values if item != value]
    removed = len(values) - len(kept)
    values[:] = kept
    return removed


class JghListDictionary[TKey, TValue]:
    """
    A multi-map: each key maps to an ordered list of values, like a C# Dictionary<TKey, List<TValue>> that never
    needs the "if key not in d: d[key] = []" ritual, and like a C# Lookup in that a missing key gives an empty list.

    Rules:
    - None is never stored. Every write (try_add_key, add_value_to_list, add_values_to_list, __setitem__, from_dict,
      from_items) raises ValueError for a None key or a None value, and changes nothing when it does. Every query
      treats None as absent: it returns [], 0 or False, never raises. To group data that may contain None, filter
      the Nones out first, on purpose.
    - Reads never mutate. No read (lookup, `in`, query, counting, iteration) ever adds a key.
    - No aliasing. Lists that go in are copied and lists that come out are copies, so a caller can never reach the
      internal lists and two keys never share one list. The one exception is remove_key, which returns the removed
      list itself because it has left the dictionary. The values inside the lists are stored by reference and are
      never copied, as with list and dict (to_dict, from_dict, copy and copy.copy included). Use copy.deepcopy(x)
      when independent values are needed.
    - Because lists come out as copies, `d[key].append(x)` silently changes nothing. Use add_value_to_list(key, x),
      or `d[key] += [x]`.
    - Lenient. Querying or removing something that is not there returns [], 0, False or (0, []), never raises.
    - Repeats are first-class. A value may appear many times under a key and across keys; aggregates count every
      occurrence and removals remove every occurrence. Deduplication is a separate, explicit operation.
    - Values are compared with ==, never hashed, so unhashable values work. Only keys must be hashable.
    - Insertion order is preserved for keys and for the values in each list.
    - A key may have an empty list. Clearing a list or removing its last value keeps the key. remove_key (or clear)
      is the only way to delete a key.

    It is deliberately not a Mapping or MutableMapping: `[]` returns a copy, and a missing key gives [] where a
    Mapping must raise KeyError. It does provide __getitem__, __setitem__, __iter__, __len__ and __contains__.
    keys() and items() return lists of copies, not live views. Iterating yields the keys over a snapshot, so keys
    may be added or removed while looping. An empty instance is falsy, because of __len__. Two instances are equal
    if they have the same keys (in any order, like dict) and equal lists for each key (in order); because it is
    mutable, it is unhashable, like dict. The object is not JSON-serializable; use json.dumps(x.to_dict()). A JSON
    round trip turns non-string keys into strings, which is a JSON limitation.

    The storage (_store) is private, and each instance has its own. The methods are grouped in the same order as
    in JghList: conversion, the dictionary protocol, reading, then modifying.
    """

    def __init__(self) -> None:
        self._store: dict[TKey, list[TValue]] = {}

    # --- conversion ---

    @classmethod
    def from_dict(cls, source: Mapping[TKey, Iterable[TValue]]) -> Self:
        """
        Creates a new instance of the calling class from any mapping of keys to iterables of values (the inverse
        of to_dict). A key whose list is empty is kept, and repeats are kept. The lists are new, so nothing is shared
        with the source except the value objects themselves.

        Raises:
            ValueError: If a key is None or any value is None.
        """
        result = cls()
        for key, values in source.items():
            _throw_if_key_is_none(key)
            result._store[key] = _checked_values(key, values)
        return result

    @overload
    @classmethod
    def from_items[T](cls, items: Iterable[TValue], key_selector: Callable[[TValue], TKey]) -> Self: ...

    @overload
    @classmethod
    def from_items[T](
        cls, items: Iterable[T], key_selector: Callable[[T], TKey], value_selector: Callable[[T], TValue]
    ) -> Self: ...

    @classmethod
    def from_items[T](
        cls,
        items: Iterable[T],
        key_selector: Callable[[T], TKey],
        value_selector: Callable[[T], TValue] | None = None,
    ) -> Self:
        """
        Creates a new instance of the calling class by grouping the items by key, as C# ToLookup(keySelector,
        elementSelector) does. Keys appear in order of first use and values keep the order of the items. Each
        value is the item itself unless a value_selector is given.

        Raises:
            ValueError: If a key or a value is None.
        """
        result = cls()
        for item in items:
            value = item if value_selector is None else value_selector(item)
            result.add_value_to_list(key_selector(item), cast("TValue", value))
        return result

    def to_dict(self) -> dict[TKey, list[TValue]]:
        """
        Converts the object to a plain dict (deliberately not a defaultdict, so reading a missing key raises
        KeyError rather than inserting it) of new lists. Adding or removing keys and values in the result does not
        affect this object, and vice versa. The keys and the value objects themselves are not copied.
        """
        return {key: list(values) for key, values in self._store.items()}

    def copy(self) -> Self:
        """Returns a shallow copy of the same class: new lists holding the same value objects, like dict.copy()."""
        return type(self).from_dict(self._store)

    def __copy__(self) -> Self:
        """Makes copy.copy(x) behave like x.copy(), instead of sharing the internal storage."""
        return self.copy()

    # --- dictionary protocol ---

    def __getitem__(self, key: TKey) -> list[TValue]:
        """Returns a copy of the list for the key, or [] if the key is absent (including None). Never adds a key."""
        return list(self._store.get(key, ()))

    def __setitem__(self, key: TKey, values: list[TValue]) -> None:
        """
        Sets the list for the key to a copy of the given list. Setting an empty list creates (or keeps) the key with
        an empty list.

        Raises:
            ValueError: If the key is None or any value is None. The existing list is left as it was.
        """
        _throw_if_key_is_none(key)
        self._store[key] = _checked_values(key, values)

    def __iter__(self) -> Iterator[TKey]:
        """
        Iterates over a snapshot of the keys in insertion order. Defining this also stops Python from falling back
        to calling __getitem__(0), (1), ... which would never end because __getitem__ never raises.
        """
        return iter(list(self._store))

    def __reversed__(self) -> Iterator[TKey]:
        """Iterates over a snapshot of the keys in reverse insertion order (for the same reason as __iter__)."""
        return reversed(list(self._store))

    def __len__(self) -> int:
        """Returns the number of keys, the same as count_of_keys. An instance with no keys is falsy."""
        return len(self._store)

    def __contains__(self, key: object) -> bool:
        """Supports `key in dictionary`, the same as contains_key."""
        return key in self._store

    def __eq__(self, other: object) -> bool:
        """Equal if the keys match (in any order, like dict) and each key's list matches (in order)."""
        if not isinstance(other, JghListDictionary):
            return NotImplemented
        return self._store == other._store

    __hash__: ClassVar[None]  # type: ignore[assignment]

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._store!r})"

    # --- reading ---

    def keys(self) -> list[TKey]:
        """Returns the keys in insertion order, as a new list."""
        return list(self._store)

    def items(self) -> list[tuple[TKey, list[TValue]]]:
        """Returns a (key, list) pair for every key in insertion order. Each list is a copy, as with to_dict."""
        return [(key, list(values)) for key, values in self._store.items()]

    def all_values(self) -> list[TValue]:
        """Returns every value, flattened in key then value order, repeats included."""
        return [value for values in self._store.values() for value in values]

    def key_value_pairs(self) -> list[tuple[TKey, TValue]]:
        """Returns a (key, value) pair for every value, in key then value order, repeats included."""
        return [(key, value) for key, values in self._store.items() for value in values]

    def contains_key(self, key: TKey) -> bool:
        """True if the key is present (even with an empty list). False for None."""
        return key in self._store

    def contains_value_in_list(self, key: TKey, value: TValue) -> bool:
        """True if the key's list contains the value. False for a missing key or None."""
        return _has_value(self._store.get(key, []), value)

    def contains_value_in_any_list(self, value: TValue) -> bool:
        """True if any list contains the value. False for None."""
        return any(_has_value(values, value) for values in self._store.values())

    def keys_containing_value(self, value: TValue) -> list[TKey]:
        """Returns the keys whose list contains the value, each key once however often the value repeats."""
        return [key for key, values in self._store.items() if _has_value(values, value)]

    def keys_where_any_value(self, value_predicate: Callable[[TValue], bool]) -> list[TKey]:
        """Returns the keys that have at least one value satisfying the predicate, each key once."""
        return [key for key, values in self._store.items() if any(value_predicate(value) for value in values)]

    @property
    def count_of_keys(self) -> int:
        """The number of keys, including keys with empty lists."""
        return len(self._store)

    @property
    def count_of_values(self) -> int:
        """The total number of values across all lists, repeats included."""
        return sum(len(values) for values in self._store.values())

    def count_of_values_in_list(self, key: TKey) -> int:
        """Returns the number of values (repeats included) for the key, or 0 if the key is missing or None."""
        return len(self._store.get(key, ()))

    def values_for_keys_where(self, key_predicate: Callable[[TKey], bool]) -> list[TValue]:
        """Returns the values of every key satisfying the predicate, flattened in key then value order, repeats included."""
        return [value for key, values in self._store.items() if key_predicate(key) for value in values]

    def values_in_list_where(self, key: TKey, value_predicate: Callable[[TValue], bool]) -> list[TValue]:
        """Returns the values of the key satisfying the predicate, repeats included. [] for a missing or None key."""
        return [value for value in self._store.get(key, ()) if value_predicate(value)]

    def all_values_where(self, value_predicate: Callable[[TValue], bool]) -> list[TValue]:
        """Returns every value satisfying the predicate, flattened in key then value order, repeats included."""
        return [value for values in self._store.values() for value in values if value_predicate(value)]

    def key_value_pairs_where(self, value_predicate: Callable[[TValue], bool]) -> list[tuple[TKey, TValue]]:
        """Returns a (key, value) pair for every value satisfying the predicate, in key then value order, repeats included."""
        return [(key, value) for key, values in self._store.items() for value in values if value_predicate(value)]

    # --- modifying ---

    def try_add_key(self, key: TKey) -> bool:
        """
        Adds the key with an empty list. Returns True if a new key was added, False if it already exists.

        Raises:
            ValueError: If the key is None.
        """
        _throw_if_key_is_none(key)
        if key in self._store:
            return False
        self._store[key] = []
        return True

    def remove_key(self, key: TKey) -> list[TValue]:
        """Removes the key and returns its list itself (not a copy), or [] if the key is missing or None."""
        return self._store.pop(key, [])

    def add_value_to_list(self, key: TKey, value: TValue) -> None:
        """
        Appends the value to the key's list, creating the key if needed. Repeats are kept.

        Raises:
            ValueError: If the key or the value is None. Nothing is changed, and no key is created.
        """
        _throw_if_key_is_none(key)
        (checked,) = _checked_values(key, (value,))
        self._store.setdefault(key, []).append(checked)

    def add_values_to_list(self, key: TKey, values: Iterable[TValue]) -> None:
        """
        Appends the values, in order, to the key's list, creating the key if needed (even if there are no values).
        Repeats are kept.

        Raises:
            ValueError: If the key or any value is None. Nothing is changed, and no key is created.
        """
        _throw_if_key_is_none(key)
        checked = _checked_values(key, values)
        self._store.setdefault(key, []).extend(checked)

    def remove_value_from_list(self, key: TKey, value: TValue) -> int:
        """
        Removes every occurrence of the value from the key's list and returns how many were removed.
        Returns 0 for a missing key, an absent value or None. Never creates or deletes the key.
        """
        return _remove_all(self._store.get(key, []), value)

    def remove_value_from_all_lists(self, value: TValue) -> tuple[int, list[TKey]]:
        """
        Removes every occurrence of the value from every list. Returns (total removed with repeats counted,
        the keys it was removed from). Returns (0, []) for None, an absent value or an empty dictionary.
        """
        total_removed = 0
        keys_affected: list[TKey] = []
        for key, values in self._store.items():
            removed = _remove_all(values, value)
            if removed > 0:
                total_removed += removed
                keys_affected.append(key)
        return total_removed, keys_affected

    def deduplicate_values_per_list(self) -> None:
        """
        Removes duplicates within each list, keeping the first occurrence and the original order. Values are
        compared with ==, so they need not be hashable. Never works across lists and never adds or removes keys.
        """
        for values in self._store.values():
            unique: list[TValue] = []
            for value in values:
                if value not in unique:
                    unique.append(value)
            values[:] = unique

    def clear_list(self, key: TKey) -> int:
        """Empties the key's list, keeps the key, and returns how many values were cleared (0 if missing or None)."""
        values = self._store.get(key)
        if values is None:
            return 0
        cleared = len(values)
        values.clear()
        return cleared

    def clear(self) -> tuple[int, int]:
        """Removes all keys and values. Returns (original number of keys, original number of values)."""
        original_counts = (self.count_of_keys, self.count_of_values)
        self._store.clear()
        return original_counts
