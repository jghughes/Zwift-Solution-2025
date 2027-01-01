from __future__ import annotations

# Standard library imports
from collections.abc import Callable, Iterable
from itertools import dropwhile, takewhile
from math import fsum
from typing import TYPE_CHECKING, Literal, Self, SupportsIndex, cast, overload

if TYPE_CHECKING:
    from _typeshed import SupportsRichComparison

type _NaPosition = Literal["first", "last"]
type _Ordering[T] = tuple[Callable[[T], SupportsRichComparison | None], bool, _NaPosition | None]


def _sorted_by_orderings[T](items: Iterable[T], orderings: tuple[_Ordering[T], ...]) -> list[T]:
    """
    Stable multi-key sort: sorting by the last key first lets each earlier key take precedence.
    Used by ChainableList.order_by and ChainableOrderedList.then_by.
    """
    result = list(items)
    for key, descending, na_position in reversed(orderings):

        def sort_key(
            item: T,
            key: Callable[[T], SupportsRichComparison | None] = key,
            descending: bool = descending,
            na_position: _NaPosition | None = na_position,
        ) -> tuple[int, SupportsRichComparison]:
            value = key(item)
            if na_position is None:
                if value is None:
                    raise ValueError("order_by and then_by do not accept a None key unless na_position is given")
                return 0, value
            # A reversed sort flips the rank, so the Nones still land where na_position says.
            nones_rank_high = (na_position == "last") != descending
            if value is None:
                return (1 if nones_rank_high else 0), 0
            return (0 if nones_rank_high else 1), value

        result.sort(key=sort_key, reverse=descending)
    return result


def _checked_key[T](
    key: Callable[[T], SupportsRichComparison], operation: str
) -> Callable[[T], SupportsRichComparison]:
    """Wraps a key selector so that a None result raises ValueError. Used by the min/max and numeric aggregates."""

    def checked(item: T) -> SupportsRichComparison:
        value = key(item)
        if value is None:
            raise ValueError(f"{operation} does not accept a None key")
        return value

    return checked


class ChainableList[T](list[T]):
    """
    A regular list with LINQ-style conveniences added. Every ChainableList is a list: all inherited
    behavior is unchanged, mutators still return None, and None items are accepted like any other item.

    The methods added here never modify the list and never return the list itself. They return a
    new ChainableList (or a plain value), so the result never shares state with the original list.
    Slices, +, * and copy() also return a ChainableList, where a plain list would return a list.

    Names follow C# LINQ (snake_case) except where Python already has a built-in of the same meaning
    (map, filter, any, all, sum, min, max). Where a built-in already does the job on a plain list
    (zip, concatenation with +), no method is added. list.count(value) is deliberately left as it is.
    """

    # --- operations that keep the ChainableList type ---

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
        """Returns a shallow copy, as a ChainableList."""
        return type(self)(self)

    # --- reading ---

    @overload
    def first(self, predicate: Callable[[T], bool] | None = None) -> T | None: ...

    @overload
    def first[D](self, predicate: Callable[[T], bool] | None = None, *, default: D) -> T | D: ...

    def first[D](self, predicate: Callable[[T], bool] | None = None, *, default: D | None = None) -> T | D | None:
        """
        Returns the first item (the first one for which the predicate is true, if given), or the default
        if there is none. Never raises.
        """
        return next((item for item in self if predicate is None or predicate(item)), default)

    @overload
    def last(self, predicate: Callable[[T], bool] | None = None) -> T | None: ...

    @overload
    def last[D](self, predicate: Callable[[T], bool] | None = None, *, default: D) -> T | D: ...

    def last[D](self, predicate: Callable[[T], bool] | None = None, *, default: D | None = None) -> T | D | None:
        """
        Returns the last item (the last one for which the predicate is true, if given), or the default
        if there is none. Never raises.
        """
        return next((item for item in reversed(self) if predicate is None or predicate(item)), default)

    def take(self, count: int) -> ChainableList[T]:
        """
        Returns a new list of the first `count` items (fewer if the list is shorter).

        Raises:
            ValueError: If count is negative.
        """
        if count < 0:
            raise ValueError("count must not be negative")
        return self[:count]

    def skip(self, count: int) -> ChainableList[T]:
        """
        Returns a new list without the first `count` items (empty if the list is shorter).

        Raises:
            ValueError: If count is negative.
        """
        if count < 0:
            raise ValueError("count must not be negative")
        return self[count:]

    def take_while(self, predicate: Callable[[T], bool]) -> ChainableList[T]:
        """Returns a new list of the leading items for which the predicate is true."""
        return ChainableList(takewhile(predicate, self))

    def skip_while(self, predicate: Callable[[T], bool]) -> ChainableList[T]:
        """Returns a new list without the leading items for which the predicate is true."""
        return ChainableList(dropwhile(predicate, self))

    def any(self, predicate: Callable[[T], bool]) -> bool:
        """Returns True if the predicate is true for at least one item. False for an empty list."""
        return any(predicate(item) for item in self)

    def all(self, predicate: Callable[[T], bool]) -> bool:
        """Returns True if the predicate is true for every item. True for an empty list."""
        return all(predicate(item) for item in self)

    # --- aggregating ---

    def sum[N: (int, float)](self, selector: Callable[[T], N]) -> N:
        """Returns the sum of the selected values. 0 for an empty list. For plain numbers use the built-in sum()."""
        return cast(N, sum(selector(item) for item in self))

    def min[K: SupportsRichComparison](self, selector: Callable[[T], K]) -> K:
        """
        Returns the smallest selected value.

        Raises:
            ValueError: If the list is empty, or the selected value of an item is None.
        """
        return cast(K, min(map(_checked_key(selector, "min"), self)))

    def max[K: SupportsRichComparison](self, selector: Callable[[T], K]) -> K:
        """
        Returns the largest selected value.

        Raises:
            ValueError: If the list is empty, or the selected value of an item is None.
        """
        return cast(K, max(map(_checked_key(selector, "max"), self)))

    def min_by(self, key: Callable[[T], SupportsRichComparison]) -> T:
        """
        Returns the item with the smallest key (the first, if several tie).

        Raises:
            ValueError: If the list is empty, or the key of an item is None.
        """
        return min(self, key=_checked_key(key, "min_by"))

    def max_by(self, key: Callable[[T], SupportsRichComparison]) -> T:
        """
        Returns the item with the largest key (the first, if several tie).

        Raises:
            ValueError: If the list is empty, or the key of an item is None.
        """
        return max(self, key=_checked_key(key, "max_by"))

    def mean_by(self, key: Callable[[T], float]) -> T:
        """
        Returns the item whose numeric key is closest to the mean of all the keys (the first, if several tie).
        The mean itself is rarely the key of any item, so this is the representative item, not an average.

        Raises:
            ValueError: If the list is empty, or the key of an item is None.
        """
        keys = self._numeric_keys(key, "mean_by")
        mean = fsum(keys) / len(keys)
        return self[min(range(len(keys)), key=lambda i: abs(keys[i] - mean))]

    def median_by(self, key: Callable[[T], float]) -> T:
        """
        Returns the item with the median key (the first, if several tie). With an even number of items
        there is no single middle item, so the lower of the two middle items is returned.

        Raises:
            ValueError: If the list is empty, or the key of an item is None.
        """
        keys = self._numeric_keys(key, "median_by")
        median_key = sorted(keys)[(len(keys) - 1) // 2]
        return self[keys.index(median_key)]

    def _numeric_keys(self, key: Callable[[T], float], operation: str) -> list[float]:
        if not self:
            raise ValueError(f"{operation} does not accept an empty list")
        checked = cast(Callable[[T], float], _checked_key(key, operation))
        return [checked(item) for item in self]

    # --- transforming ---

    def map[U](self, function: Callable[[T], U]) -> ChainableList[U]:
        """Returns a new list of the results of applying the function to each item."""
        return ChainableList(function(item) for item in self)

    def filter(self, predicate: Callable[[T], bool]) -> ChainableList[T]:
        """Returns a new list of the items for which the predicate is true, in order."""
        return ChainableList(item for item in self if predicate(item))

    def partition(self, predicate: Callable[[T], bool]) -> tuple[ChainableList[T], ChainableList[T]]:
        """Returns (items for which the predicate is true, the remaining items), each in original order."""
        matching: ChainableList[T] = ChainableList()
        remaining: ChainableList[T] = ChainableList()
        for item in self:
            (matching if predicate(item) else remaining).append(item)
        return matching, remaining

    def distinct(self, key: Callable[[T], object] | None = None) -> ChainableList[T]:
        """
        Returns a new list keeping only the first item for each distinct value, in original order.

        Parameters:
        -----------
        key : Callable[[T], object] | None
            Optional function giving the value that decides whether items are duplicates.
            The values (the items themselves if no key) must be hashable.
        """
        seen: set[object] = set()
        result: ChainableList[T] = ChainableList()
        for item in self:
            identity = item if key is None else key(item)
            if identity not in seen:
                seen.add(identity)
                result.append(item)
        return result

    def flatten[U](self: Iterable[Iterable[U]]) -> ChainableList[U]:
        """
        Returns a new list with the items of each item, one level deep. A string item is flattened
        into its characters, as with itertools.chain.from_iterable.
        """
        return ChainableList(inner for outer in self for inner in outer)

    def batched(self, size: int) -> ChainableList[ChainableList[T]]:
        """
        Returns a new list of consecutive sublists of the given size. The last one may be shorter.

        Raises:
            ValueError: If size is less than 1.
        """
        if size < 1:
            raise ValueError("size must be at least 1")
        return ChainableList(self[start : start + size] for start in range(0, len(self), size))

    @overload
    def order_by(
        self, key: Callable[[T], SupportsRichComparison], *, descending: bool = False
    ) -> ChainableOrderedList[T]: ...

    @overload
    def order_by(
        self, key: Callable[[T], SupportsRichComparison | None], *, descending: bool = False, na_position: _NaPosition
    ) -> ChainableOrderedList[T]: ...

    def order_by(
        self,
        key: Callable[[T], SupportsRichComparison | None],
        *,
        descending: bool = False,
        na_position: _NaPosition | None = None,
    ) -> ChainableOrderedList[T]:
        """
        Returns a new list sorted by the key, ascending unless descending is true. The sort is stable.
        Chain then_by() on the result to break ties, as in LINQ's OrderBy().ThenBy().

        Parameters:
        -----------
        na_position : "first" | "last" | None
            Where to put items whose key is None, as in pandas sort_values(). If None (the default),
            a None key is an error.

        Raises:
            ValueError: If the key of an item is None and na_position is not given.
            TypeError: If two keys cannot be compared with each other.
        """
        orderings: tuple[_Ordering[T], ...] = ((key, descending, na_position),)
        return ChainableOrderedList(_sorted_by_orderings(self, orderings), orderings)

    def group_by[K](self, key: Callable[[T], K]) -> dict[K, ChainableList[T]]:
        """
        Returns a dict mapping each key to a ChainableList of the items that have it. Keys appear in order of first
        use and items keep their original order. None keys and None items are kept like any other.
        Pass the result to Multimap.from_dict() for the multi-map API (which raises ValueError on None).
        """
        result: dict[K, ChainableList[T]] = {}
        for item in self:
            result.setdefault(key(item), ChainableList()).append(item)
        return result

    @overload
    def to_dictionary[K](self, key: Callable[[T], K]) -> dict[K, T]: ...

    @overload
    def to_dictionary[K, V](self, key: Callable[[T], K], value: Callable[[T], V]) -> dict[K, V]: ...

    def to_dictionary[K, V](
        self, key: Callable[[T], K], value: Callable[[T], V] | None = None
    ) -> dict[K, V] | dict[K, T]:
        """
        Returns a dict mapping each item's key to the item (or to the selected value, if given).

        Raises:
            ValueError: If two items have the same key, as in LINQ's ToDictionary(). Use group_by() for that.
        """
        result: dict[K, object] = {}
        for item in self:
            item_key = key(item)
            if item_key in result:
                raise ValueError(f"to_dictionary found a duplicate key: {item_key!r}")
            result[item_key] = item if value is None else value(item)
        return cast("dict[K, V] | dict[K, T]", result)


class ChainableOrderedList[T](ChainableList[T]):
    """
    The result of ChainableList.order_by(). It is a ChainableList that remembers how it was ordered so that
    then_by() can add tie-breaking keys.

    Only a list returned directly by order_by() or then_by() can be extended with then_by(). A list
    derived from it (a slice, a copy, + or *, which keep this type) has no ordering, and then_by()
    raises ValueError on it, as LINQ has no ThenBy after Take. Copying and pickling an ordered list
    yield a plain ChainableList.
    """

    def __init__(self, items: Iterable[T] = (), orderings: tuple[_Ordering[T], ...] = ()) -> None:
        super().__init__(items)
        self._orderings = orderings

    def __reduce__(self) -> tuple[object, ...]:
        return (ChainableList, (list(self),))

    @overload
    def then_by(
        self, key: Callable[[T], SupportsRichComparison], *, descending: bool = False
    ) -> ChainableOrderedList[T]: ...

    @overload
    def then_by(
        self, key: Callable[[T], SupportsRichComparison | None], *, descending: bool = False, na_position: _NaPosition
    ) -> ChainableOrderedList[T]: ...

    def then_by(
        self,
        key: Callable[[T], SupportsRichComparison | None],
        *,
        descending: bool = False,
        na_position: _NaPosition | None = None,
    ) -> ChainableOrderedList[T]:
        """
        Returns a new list sorted by the earlier keys and then, for items that tie, by this key.
        The parameters are as for order_by().

        Raises:
            ValueError: If the key of an item is None and na_position is not given, or if this list
                was not returned directly by order_by() or then_by().
            TypeError: If two keys cannot be compared with each other.
        """
        if not self._orderings:
            raise ValueError("then_by must follow order_by or then_by directly")
        orderings: tuple[_Ordering[T], ...] = (*self._orderings, (key, descending, na_position))
        return ChainableOrderedList(_sorted_by_orderings(self, orderings), orderings)
