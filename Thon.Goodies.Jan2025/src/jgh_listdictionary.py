from __future__ import annotations

# Standard library imports
from collections.abc import Callable, Iterable, Iterator, Mapping
from typing import ClassVar, Self


def _present[T](items: Iterable[T]) -> list[T]:
    """Returns a new list of the items that are not None, in order. The one place the None rule is applied to values."""
    return [item for item in items if item is not None]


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
    needs the "if key not in d: d[key] = []" ritual.

    Rules:
    - Reads never mutate. No read (lookup, `in`, get_*, contains_*, counting, iteration) ever adds a key.
    - No aliasing. Lists that go in are copied and lists that come out are copies, so a caller can never reach the
      internal lists and two keys never share one list. The one exception is remove_key, which returns the removed
      list itself because it has left the dictionary. The values inside the lists are stored by reference and are
      never copied, as with list and dict (to_dict, from_dict, copy and copy.copy included). Use copy.deepcopy(x)
      when independent values are needed.
    - None is never stored. A None key or None value is silently ignored by every write (insert_key,
      append_value_to_list, __setitem__, from_dict) and is treated as absent by every query.
    - Lenient. Querying or removing something that is not there returns [], 0, False or (0, []), never raises.
      The one exception is get_values, which raises ValueError for a None key.
    - Repeats are first-class. A value may appear many times under a key and across keys; aggregates count every
      occurrence and removals remove every occurrence. Deduplication is a separate, explicit operation.
    - Values are compared with ==, never hashed, so unhashable values work. Only keys must be hashable.
    - Insertion order is preserved for keys and for the values in each list.
    - A key may have an empty list. Clearing a list or removing its last value keeps the key. remove_key (or
      clear_everything_everywhere) is the only way to delete a key.

    It is deliberately not a Mapping or MutableMapping: `[]` returns a copy, and a missing key gives [] where a
    Mapping must raise KeyError. It does provide __getitem__, __setitem__, __iter__, __len__ and __contains__.
    Iterating yields the keys over a snapshot, so keys may be added or removed while looping. An empty instance
    is falsy, because of __len__. Two instances are equal if they have the same keys (in any order, like dict) and
    equal lists for each key (in order); because it is mutable, it is unhashable, like dict. The object is not
    JSON-serializable; use json.dumps(x.to_dict()). A JSON round
    trip turns non-string keys into strings, which is a JSON limitation.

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
        of to_dict). The None rules are applied item by item: None keys and None values are skipped, a key whose
        list is empty is kept, and repeats are kept. The lists are new, so nothing is shared with the source except
        the value objects themselves.
        """
        result = cls()
        for key, values in source.items():
            if key is not None:
                result._store[key] = _present(values)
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
        Sets the list for the key to a copy of the given list without its None values. A None key is ignored.
        Setting an empty list creates (or keeps) the key with an empty list.
        """
        if key is not None:
            self._store[key] = _present(values)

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

    def contains_key(self, key: TKey) -> bool:
        """True if the key is present (even with an empty list). False for None."""
        return key in self._store

    def contains_value_in_list(self, key: TKey, value: TValue) -> bool:
        """True if the key's list contains the value. False for a missing key or None."""
        return _has_value(self._store.get(key, []), value)

    def contains_value_in_any_list(self, value: TValue) -> bool:
        """True if any list contains the value. False for None."""
        return any(_has_value(values, value) for values in self._store.values())

    def get_keys(self) -> list[TKey]:
        """Returns the keys in insertion order."""
        return list(self._store)

    def get_keys_containing_value(self, value: TValue) -> list[TKey]:
        """Returns the keys whose list contains the value, each key once however often the value repeats."""
        return [key for key, values in self._store.items() if _has_value(values, value)]

    def get_keys_containing_selected_values(self, value_selector: Callable[[TValue], bool]) -> list[TKey]:
        """Returns the keys that have at least one value satisfying the selector, each key once."""
        return [key for key, values in self._store.items() if any(value_selector(value) for value in values)]

    def get_value_count_for_key(self, key: TKey) -> int:
        """Returns the number of values (repeats included) for the key, or 0 if the key is missing or None."""
        return len(self._store.get(key, ()))

    def get_values(self, key: TKey) -> list[TValue]:
        """
        Returns a copy of the list for the key, or [] if the key is absent.

        Raises:
            ValueError: If the key is None. This differs from __getitem__, which returns [] for None.
        """
        if key is None:
            raise ValueError("key cannot be None")
        return self[key]

    def get_values_for_keys(self, key_selector: Callable[[TKey], bool]) -> list[TValue]:
        """Returns the values of every key satisfying the selector, flattened in key then value order, repeats included."""
        return [value for key, values in self._store.items() if key_selector(key) for value in values]

    def get_values_for_all(self) -> list[TValue]:
        """Returns every value, flattened in key then value order, repeats included."""
        return [value for values in self._store.values() for value in values]

    def get_selected_values_from_key(self, key: TKey, value_selector: Callable[[TValue], bool]) -> list[TValue]:
        """Returns the values of the key satisfying the selector, repeats included. [] for a missing or None key."""
        return [value for value in self._store.get(key, ()) if value_selector(value)]

    def get_selected_values_from_all(self, value_selector: Callable[[TValue], bool]) -> list[TValue]:
        """Returns every value satisfying the selector, flattened in key then value order, repeats included."""
        return [value for values in self._store.values() for value in values if value_selector(value)]

    def get_key_value_pairs_containing_selected_values(
        self, value_selector: Callable[[TValue], bool]
    ) -> list[tuple[TKey, TValue]]:
        """Returns a (key, value) pair for every value satisfying the selector, in key then value order, repeats included."""
        return [(key, value) for key, values in self._store.items() for value in values if value_selector(value)]

    def get_key_value_pairs(self) -> list[tuple[TKey, TValue]]:
        """Returns a (key, value) pair for every value, in key then value order, repeats included."""
        return [(key, value) for key, values in self._store.items() for value in values]

    @property
    def count_of_keys(self) -> int:
        """The number of keys, including keys with empty lists."""
        return len(self._store)

    @property
    def count_of_values(self) -> int:
        """The total number of values across all lists, repeats included."""
        return sum(len(values) for values in self._store.values())

    # --- modifying ---

    def insert_key(self, key: TKey) -> bool:
        """Adds the key with an empty list. Returns True only if a new key was added; False if it exists or is None."""
        if key is None or key in self._store:
            return False
        self._store[key] = []
        return True

    def remove_key(self, key: TKey) -> list[TValue]:
        """Removes the key and returns its list itself (not a copy), or [] if the key is missing or None."""
        return self._store.pop(key, [])

    def append_value_to_list(self, key: TKey, value: TValue) -> None:
        """Appends the value to the key's list, creating the key if needed. Ignored if either is None. Repeats are kept."""
        if key is None or value is None:
            return
        self._store.setdefault(key, []).append(value)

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

    def clear_all_values_from_list(self, key: TKey) -> int:
        """Empties the key's list, keeps the key, and returns how many values were cleared (0 if missing or None)."""
        values = self._store.get(key)
        if values is None:
            return 0
        cleared = len(values)
        values.clear()
        return cleared

    def clear_everything_everywhere(self) -> tuple[int, int]:
        """Removes all keys and values. Returns (original number of keys, original number of values)."""
        original_counts = (self.count_of_keys, self.count_of_values)
        self._store.clear()
        return original_counts
