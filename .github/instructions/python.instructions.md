---
applyTo: "**/*.py,**/*.pyproj,**/pyproject.toml"
---

# Python coding rules

How to write Python in this repository. Process rules (environment, dependencies, the checks to run before finishing,
commits) are in `.github/copilot-instructions.md`. Area guides add to this file: `python-dto`, `python-models`,
`python-tests`, and the three collection guides (`python-chainable-list`, `python-chainable-dictionary`,
`python-multimap`).

## Language and typing

- Target Python 3.12. Use modern syntax (`X | None`, `list[str]`, `match`, f-strings); do not use `typing.List`,
  `Dict` or `Optional`.
- All code is fully type-annotated and must pass `mypy --strict` (plus the extra error codes in `pyproject.toml`) and
  pyright. Never add a bare `# type: ignore`; if unavoidable, use a specific code, e.g. `# type: ignore[attr-defined]`.
- DTOs are Pydantic v2 models (`BaseModel`, `AliasChoices`, `TypeAdapter`); the mypy `pydantic.mypy` plugin is enabled.
  Domain models are plain `@dataclass` classes, not Pydantic. See `python-dto` and `python-models`.
- Use timezone-aware datetimes (`DTZ` rules). Do not shadow builtins. Do not leave unused awaitables.

## Naming, lint and format

- Format and lint with Ruff (line length 120; the rule set is in `pyproject.toml`). Imports are sorted by Ruff (`I`).
  `E501` is deliberately ignored; do not hand-wrap long strings just to satisfy it.
- Naming follows PEP 8, enforced by Ruff's pep8-naming rules (`N`): `snake_case` modules, functions and variables,
  `PascalCase` classes, `UPPER_CASE` module-level constants, exception names ending in `Error`, and `@classmethod` on
  Pydantic validators that take `cls`. Only an override of a third-party API may break this, with a specific
  `# noqa: N802`.
- Name modules and classes for what they do, with no author prefix (no `jgh_`). The only `jgh_` strings left are legacy
  incoming JSON field names inside `AliasChoices` in `rider_compute_dto.py`; they keep old files readable. Do not add
  more, and do not use the prefix in any new name.
- A module name must not match a Python standard library module (`check_import_roots.py` enforces this).
- Entry-point scripts, the only modules with a `main` function, live in each app's `src/entry_points/` and are named
  `run_<what_it_does>.py`.

## Module layout and imports

- There are no `__init__.py` packages. Every source folder is an import root, so modules are imported by bare name
  (for example `import rider_speed_power_formulae`), not by package path. A root is any folder that directly contains
  `.py` files.
- The import roots are listed identically in `[tool.ruff] src`, `[tool.mypy] mypy_path`, `[tool.pyright] extraPaths`,
  `[tool.pytest.ini_options] pythonpath` and each `.pyproj` `SearchPath`. When adding or renaming a source folder, run
  `python Thon.SolutionTools.Nov2026\src\check_import_roots.py --fix` rather than editing those lists by hand. The same
  script without `--fix` only checks; pre-commit and CI run it that way.
- New `.py` files, including tests, must also be added to the owning `.pyproj`.

## Function layout within a module

Bottom-up, like a script and as taught in schools: a helper is defined before the code that uses it. Order: imports,
constants, then

1. the shared-helper block at the top (private `_` functions used by two or more top-level definitions),
2. each public function with its single-use private helpers directly above it,
3. `main` last, then the `if __name__ == "__main__":` guard.

A class counts as one caller. Public functions may be in any logical order. Only single-underscore functions count as
helpers; dunder methods count as public.

- Enforced by `Thon.SolutionTools.Nov2026/src/check_function_layout.py` (pre-commit hook `function-layout`, also run by
  CI). Every module currently complies, so `Thon.SolutionTools.Nov2026/function_layout_baseline.txt` is empty. It exists
  only for a deliberate, temporary exemption: the list may only shrink.
- When a helper sits above its caller, the reader meets it first. Make its name or docstring say what it is for and who
  uses it.

## Libraries

`requirements.txt` is the authoritative list. In use: pandas, numpy, scipy, scikit-learn, matplotlib, httpx, Jinja2,
tabulate, aiofiles, pydantic and the Azure SDK (`azure-identity`, `azure-keyvault-secrets`, `azure-storage-blob`).
`openpyxl` is the Excel engine passed to pandas (`engine="openpyxl"`), and `aiohttp` is installed for the Azure SDK's
async transport and is never imported directly. scipy and scikit-learn are untyped (treated as `Any` by a mypy
override).

## Collections

`ChainableList[T]`, `ChainableDictionary[TKey, TValue]` and `Multimap[TKey, TValue]` live in
`Thon.CommonUtilities.Jan2025/src`. They give C# developers LINQ-style chaining, but none is a blanket replacement for
the built-ins; each guide says when to use it and when not to.

- `ChainableList`: an enhanced `list`. Guide: `python-chainable-list.instructions.md`.
- `ChainableDictionary`: an enhanced `dict`. Guide: `python-chainable-dictionary.instructions.md`.
- `Multimap`: a multi-map (each key maps to an ordered list of values), not a `Mapping` and not a general-purpose
  dictionary. Do not use it for a plain dictionary. Guide: `python-multimap.instructions.md`.
- The three modules are independent and must never import one another (tests in `test_chainable_list.py` and
  `test_chainable_dictionary.py` enforce this). Application code may use all three together.
- Any new method needs tests in the matching file under `Thon.CommonUtilities.Jan2025/tests/` and must pass
  `mypy --strict` and pyright.
