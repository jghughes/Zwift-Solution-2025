"""Enforce the solution's layering: a project may import only from itself and the layers below it.

WHY: the layers (see "Solution layout and naming" in .github/copilot-instructions.md) keep generic libraries free of
ZSUN code and stop the apps depending on each other. Because every source folder is a bare-name import root, nothing in
Python itself stops an upward import, so this test reads the imports with ``ast`` and fails on one. It also rejects
circular imports between modules, which bare-name imports would otherwise turn into confusing runtime errors.

WHERE IT RUNS: as an ordinary pytest test. Locally in the ``pytest`` pre-push hook, and in CI in the "Pre-push stage
hooks" step of .github/workflows/python-ci.yml. A new project must be added to the table below or the layering
is not checked for it.
"""

import ast
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]

# Each project may import only from the projects listed against it, so the dependency graph stays acyclic.
_ALLOWED_PROJECT_DEPENDENCIES: dict[str, set[str]] = {
    "Thon.CommonUtilities.Jan2025": set(),
    "Thon.AzureBlobStorage.Oct2026": {"Thon.CommonUtilities.Jan2025"},
    "Zsun.Foundation.Dec2026": {"Thon.CommonUtilities.Jan2025"},
    "Zsun.DataTransferObjects.Jan2024": {"Thon.CommonUtilities.Jan2025"},
    "Zsun.DataModels.Jan2024": {
        "Thon.CommonUtilities.Jan2025",
        "Zsun.DataTransferObjects.Jan2024",
        "Zsun.Foundation.Dec2026",
    },
    "Zsun.RiderDataPreparation.Dec2026": {
        "Thon.CommonUtilities.Jan2025",
        "Thon.AzureBlobStorage.Oct2026",
        "Zsun.Foundation.Dec2026",
        "Zsun.DataTransferObjects.Jan2024",
        "Zsun.DataModels.Jan2024",
    },
    "ZsunApp.TeamTimeTrialPlanning.Dec2026": {
        "Thon.CommonUtilities.Jan2025",
        "Thon.AzureBlobStorage.Oct2026",
        "Zsun.Foundation.Dec2026",
        "Zsun.DataTransferObjects.Jan2024",
        "Zsun.DataModels.Jan2024",
        "Zsun.RiderDataPreparation.Dec2026",
    },
    "ZsunApp.ProductionPipeline.Dec2026": {
        "Thon.CommonUtilities.Jan2025",
        "Thon.AzureBlobStorage.Oct2026",
        "Zsun.Foundation.Dec2026",
        "Zsun.DataTransferObjects.Jan2024",
        "Zsun.DataModels.Jan2024",
        "Zsun.RiderDataPreparation.Dec2026",
    },
    "ZsunApp.PowerCurveAnalysis.Dec2026": {
        "Thon.CommonUtilities.Jan2025",
        "Thon.AzureBlobStorage.Oct2026",
        "Zsun.Foundation.Dec2026",
        "Zsun.DataTransferObjects.Jan2024",
        "Zsun.DataModels.Jan2024",
        "Zsun.RiderDataPreparation.Dec2026",
    },
}


def _source_files_by_module() -> dict[str, tuple[str, Path]]:
    """Maps each bare module name to its owning project and file, ignoring tests."""
    answer: dict[str, tuple[str, Path]] = {}
    for project in _ALLOWED_PROJECT_DEPENDENCIES:
        for path in (_REPO_ROOT / project / "src").rglob("*.py"):
            answer[path.stem] = (project, path)
    return answer


def _imports_of(path: Path) -> set[str]:
    """Every module imported anywhere in the file, including function-level and TYPE_CHECKING imports."""
    imported: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported.add(node.module)
    return imported


def _internal_import_graph() -> dict[str, set[str]]:
    modules = _source_files_by_module()
    return {name: {m for m in _imports_of(path) if m in modules and m != name} for name, (_, path) in modules.items()}


@pytest.mark.parametrize("project", sorted(_ALLOWED_PROJECT_DEPENDENCIES))
def test_project_imports_only_from_projects_below_it(project: str) -> None:
    modules = _source_files_by_module()
    graph = _internal_import_graph()
    offences = sorted(
        f"{name} -> {target} ({modules[target][0]})"
        for name, targets in graph.items()
        if modules[name][0] == project
        for target in targets
        if modules[target][0] != project and modules[target][0] not in _ALLOWED_PROJECT_DEPENDENCIES[project]
    )
    assert offences == []


def test_no_circular_imports_between_modules() -> None:
    """Counts function-level and TYPE_CHECKING imports too, so a workaround cannot hide a cycle."""
    graph = _internal_import_graph()
    finished: set[str] = set()

    def visit(name: str, path: list[str]) -> list[str] | None:
        if name in path:
            return [*path[path.index(name) :], name]
        if name in finished:
            return None
        for target in sorted(graph[name]):
            cycle = visit(target, [*path, name])
            if cycle is not None:
                return cycle
        finished.add(name)
        return None

    for module in sorted(graph):
        assert visit(module, []) is None
