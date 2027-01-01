---
applyTo: "**/test_*.py,**/*_test.py,**/tests/**/*.py"
---

# Python tests

- Use `pytest` (the `.pyproj` `TestFramework` is `Pytest`); write plain functions and `assert`, not `unittest.TestCase`.
  Ruff's `S101` (assert) rule is off for tests.
- Tests are fully type-annotated and must pass `mypy --strict` and pyright like production code.
- Each project keeps its tests in a `tests/` folder beside `src/`, in files named `test_<module>.py`. Add the file to
  the owning `.pyproj`, and add the project's `tests` folder to `testpaths` in `[tool.pytest.ini_options]` of
  `pyproject.toml` when it gets its first test. Run from the repo root with `python -m pytest`.
- Source folders are import roots without packages, so import modules by bare name (the import-root rule is in
  `python.instructions.md`).
- Test through the public functions; do not import `_` helpers.
- No real network, Azure or clock access. Use pytest fixtures such as `tmp_path` and `monkeypatch`, fakes, and fixed
  timezone-aware datetimes.
