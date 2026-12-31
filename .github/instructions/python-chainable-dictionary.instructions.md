---
applyTo: "**/*.py"
---

# When to use `ChainableDictionary` (Python)

`ChainableDictionary[TKey, TValue]` (`Thon.CommonUtilities.Jan2025/src/chainable_dictionary.py`) is a `dict` with C# `Dictionary` and
LINQ-style methods, so developers who know C# can chain familiar operations. It is an enhanced `dict` only: it is not a
`ChainableList` and not a `Multimap` (one key to many values; see `python-multimap.instructions.md`). It is a
convenience, not a replacement for the built-ins. The repository-wide rules in `copilot-instructions.md` still apply.

## Prefer `ChainableDictionary` when

- **A chain of operations on entries** reads better left to right: `d.filter(...).map_values(...).order_by(...)`.
- **Sorting a dictionary by value (or by a computed key)**: `order_by(lambda k, v: v, descending=True)` instead of
  `dict(sorted(d.items(), key=..., reverse=True))`. Use `na_position` when the sort key can be `None`.
- **Building a lookup from a collection, where duplicate keys are an error**: `ChainableDictionary.from_items(items, key[, value])`.
- **Transforming only keys or only values**: `map_keys` (raises on collisions) and `map_values`.
- **Filtering or splitting entries**: `filter`, `filter_keys`, `filter_values`, `partition`, `except_keys`, `intersect_keys`.
- **Combining dictionaries with a conflict rule**: `merge(other, resolve)`; plain `|` still means "the right side wins".
- **Get-or-create and upsert**: `get_or_add(key, factory)` and `add_or_update(key, add_value, update)` replace
  `if key not in d: d[key] = ...` and `d[key] = d.get(key, 0) + 1` style code.
- **C#-style guarded writes**: `add` (raises on a duplicate), `try_add`, `remove` (returns a bool), `remove_where`.
- **Returning or exposing a dictionary** that callers will chain on: annotate the return type
  `ChainableDictionary[K, V]`. It is still a `dict`, so existing callers keep working.

## Keep the built-ins when

- **A single `get`, `pop`, `setdefault`, `update`, `in` or `|`** does the job. No wrapper or alias exists for these;
  `key in d` is the key test (`contains_key` exists only as a C#-style synonym).
- **A dict comprehension does a simple transform or filter**: `{k: f(v) for k, v in d.items()}`. Use `map_values` or
  `filter` only as part of a longer chain.
- **A single `any`, `all`, `sum`, `min` or `max` over `d.values()`** is clearer than `d.any(lambda k, v: ...)`.
- **The values are lists that must be grouped, deduplicated by `==`, or kept as empty buckets.** Use `Multimap`.
- **The data is a pandas object or a NumPy array.** Use their own operations.
- **The code is hot** (inner loops, large collections). Transforms are eager and copy, like any dict comprehension.

## Rules for writing `ChainableDictionary` code

- Construct it like a dict: `ChainableDictionary(source)`, `ChainableDictionary({"a": 1})`. Annotate empty ones:
  `ChainableDictionary[str, int]()`.
- Entry predicates and selectors take the key and the value as two arguments: `lambda key, value: ...`.
  `filter_keys`, `filter_values`, `map_keys` and `map_values` take one.
- Use the C# names (snake_case) that exist; do not invent aliases. Where Python has a built-in of the same meaning
  (`map`, `filter`, `any`, `all`), the method uses the same name.
- Query and transform methods never modify the dictionary and return a new `ChainableDictionary`, a new `list` (`map`) or a
  plain value. The only mutators are `add`, `try_add`, `remove`, `remove_where`, `get_or_add` and `add_or_update`; they
  return a value (never the dictionary). Never add a method that mutates and returns `self`.
- `first`, `last` and `any`/`all` never raise; `min_by` and `max_by` raise `ValueError` on an empty dictionary or a
  `None` selection. `order_by` rejects `None` keys unless `na_position` is given. There is no `then_by`; for several
  sort keys, build the dictionary from a sorted list of items.
- `None` keys and values are accepted, as in a plain dict.
- Independence: `chainable_dictionary`, `chainable_list` and `multimap` must never import one another. The test
  `test_modules_are_independent` enforces this. Application code may of course use all three together.
- Any new method needs tests in `Thon.CommonUtilities.Jan2025/tests/test_chainable_dictionary.py` and must pass `mypy --strict` and
  pyright.
