---
applyTo: "**/*.py"
---

# When to use `Multimap` (Python)

`Multimap[TKey, TValue]` (`Thon.CommonUtilities.Jan2025/src/multimap.py`) is a multi-map: each key maps to an
ordered list of values. It is a standalone class for a niche job (grouping lists of values and processing them). It is
not a `ChainableList`, does not subclass or wrap one, and is not an enhanced `dict`; use `ChainableDictionary`
(`python-chainable-dictionary.instructions.md`) for that. It is the Python counterpart of a C# `Dictionary<TKey, List<TValue>>` that never needs the
"if the key is missing, create the list" step, and like a C# `Lookup` it gives an empty list for a missing key. It is a
convenience, not a replacement for the built-ins. The repository-wide rules in `copilot-instructions.md` and the
`ChainableList` rules in `python-chainable-list.instructions.md` still apply.

Evidence for these rules comes from the two production consumers:
`Zsun.RiderDataPreparation.Dec2026/src/rider_data_file_io/rider_data_file_reading_and_writing.py` (`read_universe_of_riders_from_multiple_events_by_zwift_id` and
`..._by_rider_name`) and `ZsunApp.ProductionPipeline.Dec2026/src/entry_points/run_make_team_member_lookup_lists.py`
(`match_team_member_items_to_rider_compute_items`, the `build_*` functions and `main01`/`main02`).

## Prefer `Multimap` when

- **The values are unhashable objects that must be deduplicated by `==`.** `TeamMemberItem` is a regular dataclass,
  so it cannot go in a `set` and `ChainableList.distinct()` cannot be used. `deduplicate_values_per_list()` compares by `==`
  and keeps order (`read_universe_of_riders_*`).
- **A key must exist even when it has no values.** `try_add_key(key)` creates an empty list explicitly, and the key
  stays after `clear_list` or after the last value is removed. A `defaultdict(list)` creates keys as a side effect of
  reading them; here reads never add a key (`match_team_member_items_to_rider_compute_items`).
- **The code needs the counts or the flattened values.** `count_of_keys`, `count_of_values` and `all_values()` replace
  `len(d)`, `sum(len(v) for v in d.values())` and a nested comprehension (`main01`, `main02`,
  `build_lookup_rows_*`).
- **A multi-map is built in one function and consumed in others.** The annotated type
  `Multimap[str, TeamMemberItem]` documents the shape and keeps callers from depending on a `defaultdict`.
  Lists go in and come out as copies, so no caller can corrupt another's data.
- **The data is built incrementally from a loop**: `add_value_to_list(key, value)` instead of `setdefault(...).append`.
  When the data is already in a collection, `from_items(items, key_selector[, value_selector])` builds it in one step.

## Keep the built-ins when

- **A `defaultdict(list)` is used only as a plain dict whose lists are assigned or replaced whole.** That is the
  case in `paceline_work_assignment_formulae` and `paceline_rider_exertion_formulae`; there is no multi-map behaviour to gain.
- **The grouping is a single step whose groups are then chained on.** Use `ChainableList.group_by(key)`; it already returns
  `dict[K, ChainableList[T]]` and keeps `None` keys.
- **The data is static or hand-written**, such as `repository_of_team_rosters`. A literal `dict[str, list[...]]` is
  clearer than building a multi-map.
- **The code is hot** (inner loops, large collections, parallel workers). Getters copy the lists, and `defaultdict(list)`
  does not.
- **The values are hashable and uniqueness is all that matters.** Use `dict[K, set[V]]` or `ChainableList.distinct()`.
- **The consumer needs a `Mapping`.** `Multimap` is deliberately not a `Mapping`; convert with `to_dict()`.

## Rules for writing `Multimap` code

- Use the C#-style names that exist; do not invent aliases. Reads are `keys()`, `items()`, `all_values()`,
  `key_value_pairs()`, `count_of_keys`, `count_of_values`, `count_of_values_in_list`, `contains_*`, and the `*_where`
  methods that take a `predicate`. Writes are `try_add_key`, `add_value_to_list`, `add_values_to_list`,
  `remove_key`, `remove_value_from_list`, `remove_value_from_all_lists`, `deduplicate_values_per_list`, `clear_list` and
  `clear`. There is no `get_*` prefix and no `get_values`; use `d[key]`.
- **`None` is never stored.** Every write (`try_add_key`, `add_value_to_list`, `add_values_to_list`, `d[key] = ...`,
  `from_dict`, `from_items`) raises `ValueError` for a `None` key or `None` value, and changes nothing. Filter the
  `None`s out on purpose before writing. Reads and removals treat `None` as absent and return `[]`, `0` or `False`.
- **Do not write `d[key].append(x)`.** `d[key]` returns a copy, so this silently does nothing. Use
  `d.add_value_to_list(key, x)` or `d[key] += [x]`.
- **Wrap a getter in `ChainableList(...)` at the start of a chain**, because getters return plain `list`s:
  `ChainableList(d.keys()).filter(...)`, `ChainableList(d.all_values()).order_by(...)`. `chainable_list` cannot be imported by
  `multimap` (see below), so this is by design.
- A missing key reads as `[]`; do not guard with `if key in d` before reading. Test `d.contains_key(key)` only when
  "absent" and "present but empty" must be told apart.
- Values are compared with `==`, never hashed; only keys must be hashable.
- Type-annotate every instance, for example `Multimap[str, TeamMemberItem]()`; mypy `--strict` and pyright
  both reject `None` for a plain `TKey` or `TValue`.
- Do not import `chainable_list` from `multimap`, or `multimap` from `chainable_list`. The test
  `test_chainable_list_and_multimap_do_not_import_each_other` enforces this. Discuss a third shared module before
  adding one.
- Any new method needs tests in `Thon.CommonUtilities.Jan2025/tests/test_multimap.py` and must pass `mypy --strict`
  and pyright.

## `Multimap` versus `ChainableList.group_by`

| | `ChainableList.group_by(key)` | `Multimap` |
|---|---|---|
| Returns | plain `dict[K, ChainableList[T]]` | a multi-map object |
| `None` keys / items | kept | raise `ValueError` on write |
| Missing key | `KeyError` (plain dict) | `[]` |
| Groups chain directly | yes (`ChainableList`) | no, getters give plain lists |
| Add or remove after creation | manual `setdefault` | `add_value_to_list`, `remove_*`, `deduplicate_values_per_list` |
| Counts, flatten, empty keys | manual | built in |

Use `group_by` for a one-shot grouping that is consumed straight away. Use `Multimap` when the multi-map is
built up over time, shared between functions, or needs the operations above. To get one from the other, use
`Multimap.from_items(items, key)` or `Multimap.from_dict(items.group_by(key))`, after filtering out
`None` keys and items.
