# Copilot instructions

This repository is a Visual Studio solution. It is currently Python-only (`.pyproj` projects), but Copilot must also
work correctly when C# (`.csproj`) projects are added.

This file holds the repository-wide rules and the process rules (environment, dependencies, checks, commits). The
language and area rules are path-scoped in `.github/instructions/*.instructions.md` and apply only to matching files:

| File | Applies to |
|---|---|
| `python.instructions.md` | all Python: language, typing, naming, module and function layout, libraries, collections |
| `python-tests.instructions.md` | tests |
| `python-dto.instructions.md` | the DTO project |
| `python-models.instructions.md` | the domain-model project |
| `python-chainable-list`, `python-chainable-dictionary`, `python-multimap` (`.instructions.md`) | when to use each collection class |

Add a new `*.instructions.md` with an `applyTo` glob for each new language or project type (for example
`csharp.instructions.md`) rather than growing this file.

## General (all languages)

- Make small, surgical changes. Do not reformat or refactor code you were not asked to touch.
- Preserve each file's existing line endings (this repo uses CRLF) and encoding.
- Keep existing naming conventions and folder structure. Do not rename files or move code between projects unprompted.
- Comment only code that genuinely needs clarification.
- Never commit secrets. Secrets belong in Azure Key Vault, with only the vault and
  secret names in environment variables (see `README - how to relocate secrets to Azure KeyVault.txt`, written for .NET
  but the principle is the same in Python).
- Prefer the repository's existing tooling over adding new tools or dependencies.
- Shared formatting rules live in `.editorconfig`; honor them.

## Solution layout and naming (all languages)

Every project is named `<Prefix>.<Purpose>.<MonthYear>`; the suffix is the month and year the project was created, so a
maintainer can see at a glance whether it is a candidate for modernisation. The prefix says which layer it belongs to.
Layers, bottom to top:

1. `Thon.CommonUtilities.*`, then `Thon.AzureBlobStorage.*`: generic base libraries, reusable by any project and never
   tied to ZSUN. Anything ZSUN-specific belongs in `Zsun.*`, not here.
2. `Zsun.Foundation.*`: ZSUN constants and formulae that every ZSUN project shares.
3. `Zsun.DataTransferObjects.*`, then `Zsun.DataModels.*`: the persisted shapes and the domain models.
4. `Zsun.RiderDataPreparation.*`: reading, fitting and building rider data, shared by all apps.
5. `ZsunApp.*`: runnable applications (`ZsunApp.ProductionPipeline.*`, `ZsunApp.PowerCurveAnalysis.*`,
   `ZsunApp.TeamTimeTrialPlanning.*`). Apps may import from lower layers but never from each other.

A project imports only from lower layers, and not necessarily from all of them. The exact allowed dependencies are the
`_ALLOWED_PROJECT_DEPENDENCIES` table in `Thon.SolutionTools.Nov2026/tests/test_project_layering.py`, which is
authoritative and fails the build on a breach or a cycle. Change that table deliberately, not to make a failure go away.
For example DTOs do not import `Zsun.Foundation.*`, and `Zsun.Foundation.*` does not import `Thon.AzureBlobStorage.*`.

`Thon.SolutionTools.*` holds repository tooling (the checks run by pre-commit and CI) and is outside the layers.

Modules and classes are named for what they do, with no author prefix. Python naming rules are in
`python.instructions.md`.

## Python process (environment, dependencies, checks, commits)

Coding rules are in `.github/instructions/python.instructions.md`.

- Environment: a single virtual environment lives at `.venv` in the repo root (git-ignored) and is shared by all
  `.pyproj` projects. Create it with `python -m venv .venv` then
  `.venv\Scripts\python -m pip install -r requirements-dev.txt`, or rebuild it with `.\Rebuild-Venv.ps1`. The Copilot
  coding agent builds the same environment in `.github/workflows/copilot-setup-steps.yml`.
- Dependencies: `requirements.txt` (runtime) and `requirements-dev.txt` (dev tools, type stubs) are the source of truth,
  the same files CI installs. The `.venv` is disposable; pip never edits the requirements files.
  - Always call `.venv\Scripts\python -m pip`; never bare `pip` or `python -m pip` from outside the `.venv`
    (that resolves to the per-user or Anaconda Python).
  - Never install a package ad hoc. Add a pinned `==` line to the right requirements file, then run
    `.venv\Scripts\python -m pip install -r requirements-dev.txt`.
  - To remove a package, delete its line and run `.\Rebuild-Venv.ps1`. Do not delete, copy or hand-repair `.venv`.
  - Python stays on 3.12 (Anaconda supplies the interpreter). Never run `conda update python` or change the minor
    version.
- Before finishing, run from the repo root, using the `.venv` interpreter so tool versions match the pins (these are
  the checks CI runs): `python -m ruff check .`, `python -m ruff format --check .`, `python -m mypy .`,
  `python -m pyright`, `python -m pytest`, `python Thon.SolutionTools.Nov2026\src\check_import_roots.py`,
  `python Thon.SolutionTools.Nov2026\src\check_function_layout.py`.
- `.pre-commit-config.yaml` is the single definition of the checks, and CI runs that same file. Fast hooks (secret and
  merge-marker guards, line-ending and whitespace checks, import roots, function layout, ruff) run on `git commit`;
  `mypy`, `pyright` and `pytest` run on `git push`. Enable them once per clone with `.venv\Scripts\pre-commit install`.
  Never bypass them with `--no-verify`. If ruff rewrites files during a commit, stage the changes and commit again.
- Commit messages are a one-line imperative summary starting with a capitalised verb (for example "Update rider compute
  item and entry point scripts"); a `commit-msg` hook rejects a first line that does not start with a capitalised word. Commit, then pull, then push, and confirm
  CI is green after the push.
- Background, troubleshooting and the full sequence: the three `README - Python ... .md` files in the solution root
  (`README - Python developer workflow.md`, section 3, for commit, pull and push).

## C# (`*.cs`, `*.csproj`, `*.sln`)

None yet. When C# is present, move this section to `.github/instructions/csharp.instructions.md` with an `applyTo`
glob, and follow these defaults unless a project `.editorconfig` or existing code says otherwise:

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
