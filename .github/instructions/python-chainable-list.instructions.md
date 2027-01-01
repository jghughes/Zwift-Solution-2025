---
applyTo: "**/*.py"
---

# When to use `ChainableList` (Python)

`ChainableList[T]` (`Thon.CommonUtilities.Jan2025/src/chainable_list.py`) is a `list` with LINQ-style methods, so developers who know C#
can chain familiar operations. It is an enhanced `list` only; it has no relationship to `Multimap` (a separate
multi-map class) or to `ChainableDictionary` (the enhanced `dict`). It is a convenience, not a replacement for the
built-ins. `python.instructions.md` applies.

## Prefer `ChainableList` when

- **A chain of two or more operations** reads better left to right than inside out:
  `ChainableList(x).filter(...).map(...).order_by(...).then_by(...)`.
- **Sorting by more than one key, or mixing ascending and descending keys.** Use `order_by(...).then_by(...)`, with
  `descending=True` per key, instead of `sorted()` with tuple keys and a single `reverse`. Use `na_position` when a key
  can legitimately be `None`.
- **Removing duplicates while keeping order**: `distinct()` or `distinct(key=...)`, not a hand-written `seen` set loop.
- **First or last item matching a condition, with a default**: `first(predicate, default=...)` / `last(...)`, not
  `next((x for x in xs if ...), None)`.
- **Splitting, batching, or prefix/suffix operations**: `partition`, `batched`, `take`, `skip`, `take_while`,
  `skip_while`, `flatten`.
- **Grouping**: `group_by(key)` returns a plain `dict[K, ChainableList[T]]`, so each group can be chained on.
- **Returning or exposing a list** that callers will chain on: annotate the return type `ChainableList[T]`. It is still a
  `list`, so existing callers keep working.
- **Converting a list of DTOs to items, or the reverse, as the last step of a chain**: the item classes already have
  plural converters, `Item.from_data_transfer_objects(dtos)` and `Item.to_data_transfer_objects(items)`. Use those for a
  plain conversion; use `.map(Item.from_data_transfer_object)` only in the middle of a longer chain.

## Keep the built-ins when

- **The operation is a single `any`, `all`, `sum`, `min` or `max` over a generator expression.**
  `any(c.reason for c in d.values())` is shorter and more idiomatic than `ChainableList(...).any(lambda c: c.reason)`, and
  wrapping a non-`ChainableList` source only to call one method adds noise.
- **A list comprehension does a simple transform or filter**: `[f(x) for x in xs]`, `[x for x in xs if ...]`. Use
  `.map` or `.filter` only as part of a longer chain.
- **A dict comprehension builds a lookup where later duplicates win.** `to_dictionary` raises `ValueError` on a
  duplicate key, so it is not a drop-in replacement. Use it only when duplicates are an error.
- **A loop builds a dict or does side effects** (printing, mutating, appending to several collections).
- **A single early-return search that needs more than a default**: when a missing item must raise a specific error,
  a plain `for` loop is as short as `first(...)` plus a `None` check.
- **The data is a NumPy array or pandas object.** Use their own vectorised operations; never wrap them in `ChainableList`.
- **The code is hot** (inner loops, large collections). `ChainableList` methods are eager and copy, like any list operation.

## Rules for writing `ChainableList` code

- Wrap only at the start of a chain: `ChainableList(source).filter(...)`. Do not wrap just to call one method that a
  built-in already provides.
- Use the C# names (snake_case) that exist; do not invent aliases. Where Python has a built-in of the same meaning
  (`map`, `filter`, `any`, `all`, `sum`, `min`, `max`), the method uses the same name.
- `ChainableList` has no `count`, `concat` or `zip`. `list.count(value)` keeps its normal meaning, `+` concatenates and
  returns a `ChainableList`, and the built-in `zip` works on it.
- `first`, `last` and the predicate/`default` form never raise; `min`, `max`, `min_by` and `max_by` raise
  `ValueError` on an empty list. `default` is keyword-only.
- `order_by` rejects `None` keys unless `na_position` is given.
- Never add a method that mutates the list or returns the list itself. Added methods return a new `ChainableList` or a
  plain value.
- Do not import `multimap` from `chainable_list` (see `python.instructions.md`). To get the multi-map,
  use `Multimap.from_items(items, key)` (or `from_dict(items.group_by(key))`), remembering that it raises
  `ValueError` on `None` keys and values, so filter them out first. See `python-multimap.instructions.md`.
- Any new method needs tests in `Thon.CommonUtilities.Jan2025/tests/test_chainable_list.py`.
