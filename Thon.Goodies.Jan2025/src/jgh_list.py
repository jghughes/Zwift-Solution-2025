from __future__ import annotations

# Standard library imports
import copy
from collections.abc import Callable, Iterable
from typing import Self, SupportsIndex, overload

from jgh_listdictionary import JghListDictionary


class JghList[T](list[T]):
    """
    A regular list with a few conveniences added. Every JghList is a list: all inherited behaviour is
    unchanged, mutators still return None, and None items are accepted like any other item.

    The methods added here never modify the list and never return the list itself. They return a
    new JghList (or a plain value), so the result never shares state with the original list.
    Slices, +, * and copy() also return a JghList, where a plain list would return a list.
    """

    # --- conversion ---

    @classmethod
    def from_list(cls, source: Iterable[T]) -> Self:
        """
        Creates a new JghList from any iterable (the inverse of to_list). The items are deep copies,
        so the new list shares nothing with the source.
        """
        return cls(copy.deepcopy(list(source)))

    def to_list(self) -> list[T]:
        """
        Converts the object back to a regular list. The result is a plain list (not a JghList)
        of deep copies of the items, so modifying it does not affect this list, and vice versa.
        """
        return copy.deepcopy(list(self))

    # --- operations that keep the JghList type ---

    @overload
    def __getitem__(self, index: SupportsIndex, /) -> T: ...

    @overload
    def __getitem__(self, index: slice, /) -> Self: ...

    def __getitem__(self, index: SupportsIndex | slice, /) -> T | Self:
        if isinstance(index, slice):
            return type(self)(super().__getitem__(index))
        return super().__getitem__(index)

    def __add__(self, other: list[T], /) -> Self:  # type: ignore[override]
        return type(self)(super().__add__(other))

    def __mul__(self, value: SupportsIndex, /) -> Self:
        return type(self)(super().__mul__(value))

    def __rmul__(self, value: SupportsIndex, /) -> Self:
        return type(self)(super().__mul__(value))

    def copy(self) -> Self:
        """Returns a shallow copy, as a JghList."""
        return type(self)(self)

    # --- reading ---

    @overload
    def first(self) -> T | None: ...

    @overload
    def first[D](self, default: D) -> T | D: ...

    def first[D](self, default: D | None = None) -> T | D | None:
        """Returns the first item, or the default if the list is empty. Never raises."""
        return self[0] if len(self) > 0 else default

    @overload
    def last(self) -> T | None: ...

    @overload
    def last[D](self, default: D) -> T | D: ...

    def last[D](self, default: D | None = None) -> T | D | None:
        """Returns the last item, or the default if the list is empty. Never raises."""
        return self[-1] if len(self) > 0 else default

    def take(self, count: int) -> JghList[T]:
        """
        Returns a new list of the first `count` items (fewer if the list is shorter).

        Raises:
            ValueError: If count is negative.
        """
        if count < 0:
            raise ValueError("count must not be negative")
        return self[:count]

    def drop(self, count: int) -> JghList[T]:
        """
        Returns a new list without the first `count` items (empty if the list is shorter).

        Raises:
            ValueError: If count is negative.
        """
        if count < 0:
            raise ValueError("count must not be negative")
        return self[count:]

    # --- transforming ---

    def map[U](self, function: Callable[[T], U]) -> JghList[U]:
        """Returns a new list of the results of applying the function to each item."""
        return JghList(function(item) for item in self)

    def filter(self, predicate: Callable[[T], bool]) -> JghList[T]:
        """Returns a new list of the items for which the predicate is true, in order."""
        return JghList(item for item in self if predicate(item))

    def partition(self, predicate: Callable[[T], bool]) -> tuple[JghList[T], JghList[T]]:
        """Returns (items for which the predicate is true, the remaining items), each in original order."""
        matching: JghList[T] = JghList()
        remaining: JghList[T] = JghList()
        for item in self:
            (matching if predicate(item) else remaining).append(item)
        return matching, remaining

    def distinct(self, key: Callable[[T], object] | None = None) -> JghList[T]:
        """
        Returns a new list keeping only the first item for each distinct value, in original order.

        Parameters:
        -----------
        key : Callable[[T], object] | None
            Optional function giving the value that decides whether items are duplicates.
            The values (the items themselves if no key) must be hashable.
        """
        seen: set[object] = set()
        result: JghList[T] = JghList()
        for item in self:
            identity = item if key is None else key(item)
            if identity not in seen:
                seen.add(identity)
                result.append(item)
        return result

    def compact[U](self: Iterable[U | None]) -> JghList[U]:
        """Returns a new list without the None items. This is the explicit way to remove Nones."""
        return JghList(item for item in self if item is not None)

    def flatten[U](self: Iterable[Iterable[U]]) -> JghList[U]:
        """
        Returns a new list with the items of each item, one level deep. A string item is flattened
        into its characters, as with itertools.chain.from_iterable.
        """
        return JghList(inner for outer in self for inner in outer)

    def chunked(self, size: int) -> JghList[JghList[T]]:
        """
        Returns a new list of consecutive sublists of the given size. The last one may be shorter.

        Raises:
            ValueError: If size is less than 1.
        """
        if size < 1:
            raise ValueError("size must be at least 1")
        return JghList(self[start : start + size] for start in range(0, len(self), size))

    def group_by[K](self, key: Callable[[T], K]) -> JghListDictionary[K, T]:
        """
        Returns a JghListDictionary mapping each key to the items that have it, in original order.

        Raises:
            ValueError: If an item or the key of an item is None, because JghListDictionary does not
                store None. Call compact() first to remove None items.
        """
        result: JghListDictionary[K, T] = JghListDictionary()
        for item in self:
            item_key = key(item)
            if item is None or item_key is None:
                raise ValueError("group_by cannot store a None item or a None key")
            result.append_value_to_list(item_key, item)
        return result
