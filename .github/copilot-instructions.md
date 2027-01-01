# Copilot instructions

This repository is a Visual Studio solution. It is currently Python-only (`.pyproj` projects), but Copilot must also
work correctly when C# (`.csproj`) projects are added. Apply only the language section that matches the file you are
editing; apply the general and Azure sections everywhere.

## General (all languages)

- Make small, surgical changes. Do not reformat or refactor code you were not asked to touch.
- Preserve each file's existing line endings (this repo uses CRLF) and encoding.
- Keep existing naming conventions and folder structure. Do not rename files or move code between projects unprompted.
- Comment only code that genuinely needs clarification.
- Never commit secrets. Secrets belong in Azure Key Vault (see `README - how to relocate secrets to Azure KeyVault.txt`).
- Prefer the repository's existing tooling over adding new tools or dependencies.
- Shared formatting rules live in `.editorconfig`; honor them.
- Path-scoped, per-language guidance lives in `.github/instructions/*.instructions.md`; add a new file there (with an
  `applyTo` glob) for each new language or project type, such as C#, rather than growing this file.

## Solution layout and naming (all languages)

Every project is named `<Prefix>.<Purpose>.<MonthYear>`; the suffix is the month and year the project was created, so a
maintainer can see at a glance whether it is a candidate for modernisation. The prefix says which layer it belongs to.
Layers, bottom to top (a project may import only from itself and the layers below it, enforced by
`Thon.SolutionTools.Nov2026/tests/test_project_layering.py`):

1. `Thon.CommonUtilities.*`, then `Thon.AzureBlobStorage.*`: generic base libraries, reusable by any project and never
   tied to ZSUN. Anything ZSUN-specific belongs in `Zsun.*`, not here.
2. `Zsun.Foundation.*`: ZSUN constants and formulae that every ZSUN project shares.
3. `Zsun.DataTransferObjects.*`, then `Zsun.DataModels.*`: the persisted shapes and the domain models.
4. `Zsun.RiderDataPreparation.*`: reading, fitting and building rider data, shared by all apps.
5. `ZsunApp.*`: runnable applications (`ZsunApp.ProductionPipeline.*`, `ZsunApp.PowerCurveAnalysis.*`,
   `ZsunApp.TeamTimeTrialPlanning.*`). Apps may import from lower layers but never from each other.

`Thon.SolutionTools.*` holds repository tooling and is outside the layers.

Module naming: modules and classes are named for what they do, with no author prefix (no `jgh_`). A module name must
not match a Python standard library module (`check_import_roots.py` enforces this). Each app keeps its entry-point
scripts, which have a `main` function, in `src/entry_points/` and names them `run_<what_it_does>.py`.

## Python (`*.py`, `*.pyproj`, `pyproject.toml`)

- Target Python 3.12. Use modern syntax (`X | None`, `list[str]`, `match`, f-strings); do not use `typing.List`/`Optional`.
- All code is fully type-annotated and must pass `mypy --strict` (plus the extra error codes in `pyproject.toml`).
  Never add a bare `# type: ignore`; if unavoidable, use a specific code, e.g. `# type: ignore[attr-defined]`.
- Models and DTOs use Pydantic v2 (`BaseModel`, `AliasChoices`, `TypeAdapter`); the mypy `pydantic.mypy` plugin is enabled.
- Lint and format with Ruff (line length 120, rule set in `pyproject.toml`). Imports are sorted by Ruff (`I`). Naming follows PEP 8, enforced by Ruff's pep8-naming rules (`N`): `snake_case` modules, functions and variables, `PascalCase` classes, `UPPER_CASE` module-level constants, exception names ending in `Error`, and `@classmethod` on Pydantic validators that take `cls`. Only an override of a third-party API may break this, with a specific `# noqa: N802`.
  `E501` is deliberately ignored; do not hand-wrap long strings just to satisfy it.
- Use timezone-aware datetimes (`DTZ` rules). Do not shadow builtins. Do not leave unused awaitables.
- Module layout: there are no `__init__.py` packages. Every source folder is an import root, so modules are imported by
  bare name (for example `import rider_speed_power_formulae`), not by package path. The import roots are listed identically in
  `[tool.ruff] src`, `[tool.mypy] mypy_path`, `[tool.pyright] extraPaths` and each `.pyproj` `SearchPath`.
  A root is any folder that directly contains `.py` files. When adding or renaming a source folder, run
  `python Thon.SolutionTools.Nov2026\src\check_import_roots.py --fix` (it rewrites all of those lists; plain run =
  check only, also run by
  pre-commit and CI) rather than editing them by hand. New `.py` files must also be added to the `.pyproj`.
- Function layout within a module is bottom-up, as in a script and as taught in schools: imports, constants, then (1)
  the shared-helper block at the top (private `_` functions used by two or more top-level definitions), (2) each
  public function with its single-use private helpers directly above it, (3) `main` last, then the
  `if __name__ == "__main__":` guard. A class counts as one caller. Public functions may be in any logical order.
  Enforced by `Thon.SolutionTools.Nov2026/src/check_function_layout.py` (pre-commit hook `function-layout`). All
  modules comply; `Thon.SolutionTools.Nov2026/function_layout_baseline.txt` is empty and exists only for a deliberate,
  temporary exemption (the list may only shrink; delete a line when its module is fixed). When a helper moves above its
  caller, make its name or docstring say what it is for and who uses it, because the reader meets it first.
- Libraries: pandas, numpy, scipy, scikit-learn, matplotlib, httpx, Jinja2, tabulate, aiofiles, Azure SDK. scipy and
  scikit-learn are untyped (treated as `Any` by a mypy override).
- Collections: `ChainableList[T]` gives C# developers LINQ-style chaining, but it is not a blanket replacement for the
  built-ins. See `.github/instructions/python-chainable-list.instructions.md` for when to use it and when not to.
  `Multimap[TKey, TValue]` is a separate, unrelated class: a multi-map (each key maps to an ordered list of
  values) for grouping and processing values. It is not a `ChainableList` and not a general-purpose dictionary; it has its own
  guide: `.github/instructions/python-multimap.instructions.md`. `ChainableDictionary[TKey, TValue]` is the enhanced
  `dict[K, V]` (C#-style `Dictionary` and LINQ conveniences); it has its own guide:
  `.github/instructions/python-chainable-dictionary.instructions.md`. Do not use `Multimap` for a plain dictionary.
- Tests: use `pytest`. Each project keeps its tests in a `tests/` folder beside `src/` (named `test_<module>.py`), run
  from the repo root with `python -m pytest`. `[tool.pytest.ini_options]` in `pyproject.toml` holds `testpaths` (add the
  project's `tests` folder when it gets its first test) and `pythonpath` (maintained by `check_import_roots.py`).
- Environment: a single virtual environment lives at `.venv` in the repo root (git-ignored) and is shared by all
  `.pyproj` projects. Create it with `python -m venv .venv` then `.venv\Scripts\python -m pip install -r requirements-dev.txt`.
  Pin new dependencies in `requirements.txt` / `requirements-dev.txt`, the same files CI installs.
- Dependencies: the requirements files are the source of truth and the `.venv` is disposable. pip never edits them.
  - Always call `.venv\Scripts\python -m pip`; never bare `pip` or `python -m pip` from outside the `.venv`
    (that resolves to the per-user or Anaconda Python).
  - Never install a package ad hoc. Add a pinned `==` line to `requirements.txt` (runtime) or `requirements-dev.txt`
    (dev tools, type stubs), then run `pip install -r requirements-dev.txt`.
  - To remove a package, delete its line and run `.\Rebuild-Venv.ps1`. Do not delete, copy or hand-repair `.venv`.
  - Python stays on 3.12 (Anaconda supplies the interpreter). Never run `conda update python` or change the minor version.
  - Background and troubleshooting: the three `README - Python ... .md` files in the solution root.
- Before finishing, run from the repo root (the same commands CI runs), using the `.venv` interpreter so tool versions
  match the pins: `python -m ruff check .`, `python -m ruff format --check .`, `python -m mypy .`,
  `python -m pyright`, `python -m pytest`, `python Thon.SolutionTools.Nov2026\src\check_import_roots.py`
- `.pre-commit-config.yaml` is the single definition of the checks, and CI runs that same file. Fast hooks (secret and
  merge-marker guards, line-ending and whitespace checks, import roots, ruff) run on `git commit`; `mypy`, `pyright` and `pytest` run on `git push`.
  Enable all of them once per clone with `.venv\Scripts\pre-commit install`. Never bypass them with `--no-verify`.
  If ruff rewrites files during a commit, stage the changes and commit again.
- Commit messages are a one-line imperative summary starting with a verb (for example "Update rider compute item and entry point scripts"; a `commit-msg` hook rejects a first line that does not start with a capitalised word).
  Commit, then pull, then push, and confirm CI is green after the push. Full sequence: `README - Python developer
  workflow.md`, section 3.

## C# (`*.cs`, `*.csproj`, `*.sln`)

None yet. When C# is present, follow these defaults unless a project `.editorconfig` or existing code says otherwise:

- Follow the .NET and C# coding conventions: PascalCase for types and members, `_camelCase` for private fields,
  `I` prefix for interfaces, `Async` suffix for async methods.
- Use file-scoped namespaces, nullable reference types, and `var` only when the type is obvious.
- Prefer dependency injection and `TimeProvider`/`IFileSystem` over static `DateTime.Now`/`File.*` so code stays testable.
- Pass `CancellationToken` through async APIs; do not block on tasks (`.Result`, `.Wait()`).
- Verify with `dotnet build` and the project's tests (`dotnet test`) before finishing.

## Azure (all languages)

- @azure Rule - Use Azure Tools - When handling requests related to Azure, always use your tools.
- @azure Rule - Use Azure Best Practices - When handling requests related to Azure, always invoke your `azmcp_bestpractices_get` tool first.
- @azure Rule - Enable Best Practices - If you do not have an `azmcp_bestpractices_get` tool ask the user to enable it.
