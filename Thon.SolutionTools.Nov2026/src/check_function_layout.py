"""Check that every module lays out its top-level functions in the repository's standard, bottom-up order.

WHY: a rookie maintainer should find modules arranged the way schools and universities teach Python, and the way
the standard library and most public projects do it. PEP 8 and Ruff say nothing about function order, so this
script is the only thing that enforces it.

The layout (imports and constants first, then functions in this order):

1. Shared helpers: private functions (leading underscore) used by two or more top-level definitions, in one block at
   the top, above the first public function.
2. Then, for each public function: its single-use private helpers directly above it, so the helper is next to the code
   that needs it, and a definition always comes before its first use (bottom-up, as in a script).
3. ``main`` is the last definition, followed by the ``if __name__ == "__main__":`` guard as the last statement.

Public functions may appear in any logical order (the rule is about private helpers only). Classes are never moved:
a class counts as one caller of every helper its methods use. Only ``*/src/**`` of each project is checked, not tests.

RATCHET: modules that existed before the rule are listed in ``function_layout_baseline.txt`` so that the check can be
switched on at once. The check fails for a new offender, and also for a listed module that has been fixed (delete its
line), so the list can only shrink. When it is empty the baseline file can be deleted.

WHERE IT RUNS: the ``function-layout`` hook in ``.pre-commit-config.yaml`` (pre-commit stage, whole repo, takes under
a second). CI runs that same hook in the "Pre-commit stage hooks" step of ``.github/workflows/python-ci.yml``. The
rules themselves are unit-tested by ``tests/test_function_layout.py``.

Usage (from anywhere): python Thon.SolutionTools.Nov2026/src/check_function_layout.py [--report | --write-baseline]
  (no flag)         fail on offenders that are not in the baseline, and on stale baseline lines
  --report          list every problem in every module, ignoring the baseline (the refactoring to-do list)
  --write-baseline  rewrite the baseline from the current offenders (use once, or after a deliberate exemption)
Exit code 0 = layout acceptable, 1 = problems found.
"""

import ast
import sys
from pathlib import Path
from typing import TypeGuard

REPO_ROOT = next(p for p in Path(__file__).resolve().parents if (p / "pyproject.toml").is_file())
BASELINE = REPO_ROOT / "Thon.SolutionTools.Nov2026" / "function_layout_baseline.txt"
BASELINE_HEADER = [
    "# Modules whose function layout predates the rule (see Thon.SolutionTools.Nov2026/src/check_function_layout.py).",
    "# Fix a module, then delete its line. The check fails on a fixed module that is still listed.",
]

_FUNCTION_TYPES = (ast.FunctionDef, ast.AsyncFunctionDef)
_DEFINITION_TYPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
_Definition = ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef


def _is_private_function(node: ast.AST) -> TypeGuard[ast.FunctionDef | ast.AsyncFunctionDef]:
    """A helper is a single-underscore function; dunder functions such as __getattr__ are part of the public surface."""
    return (
        isinstance(node, _FUNCTION_TYPES)
        and node.name.startswith("_")
        and not (node.name.startswith("__") and node.name.endswith("__"))
    )


def _reachable(uses: list[set[int]], start: int) -> set[int]:
    """Every definition that `start` uses, directly or through other definitions."""
    seen: set[int] = set()
    pending = [start]
    while pending:
        for used in uses[pending.pop()]:
            if used not in seen:
                seen.add(used)
                pending.append(used)
    return seen


def _names_used_from_module(definition: _Definition) -> set[str]:
    """Names the definition reads, less any it binds itself (parameters, assignments), which only look like calls."""
    nodes = list(ast.walk(definition))
    read = {n.id for n in nodes if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    bound = {n.id for n in nodes if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    return read - bound - {n.arg for n in nodes if isinstance(n, ast.arg)}


def _callers_of_each_definition(definitions: list[_Definition]) -> list[list[int]]:
    """For each definition, the indexes of the other top-level definitions that mention its name, in file order.

    A caller that the helper itself reaches (mutual recursion) is left out, because neither can come first.
    """
    index_of = {d.name: i for i, d in reversed(list(enumerate(definitions)))}
    uses = [{index_of[n] for n in _names_used_from_module(d) if n in index_of} - {i} for i, d in enumerate(definitions)]
    reach = [_reachable(uses, i) for i in range(len(definitions))]
    return [[u for u, used in enumerate(uses) if i in used and u not in reach[i]] for i in range(len(definitions))]


def _is_owned_by(index: int, owner: int, definitions: list[_Definition], callers: list[list[int]]) -> bool:
    """True for a private helper that only `owner` uses, directly or through another such helper.

    A helper with no callers left (unused, or the other half of a mutually recursive pair) never separates a helper from
    its caller.
    """
    if not _is_private_function(definitions[index]) or len(callers[index]) > 1:
        return False
    if not callers[index]:
        return True
    return callers[index][0] == owner or _is_owned_by(callers[index][0], owner, definitions, callers)


def _helper_problems(definitions: list[_Definition], callers: list[list[int]]) -> list[str]:
    first_public = next(
        (i for i, d in enumerate(definitions) if isinstance(d, _FUNCTION_TYPES) and not _is_private_function(d)), None
    )
    problems: list[str] = []
    for index, helper in enumerate(definitions):
        users = callers[index]
        if not _is_private_function(helper) or not users:
            continue
        first_user = users[0]
        where = f"line {helper.lineno}: {helper.name}"
        if first_user < index:
            problems.append(
                f"{where} is defined after {definitions[first_user].name}, which calls it; define helpers first"
            )
        elif len(users) > 1:
            if first_public is not None and index > first_public:
                names = ", ".join(definitions[u].name for u in users)
                above = definitions[first_public].name
                problems.append(f"{where} is shared by {names}; move it to the shared-helper block above {above}")
        else:
            intruders = [
                definitions[b].name
                for b in range(index + 1, first_user)
                if not _is_owned_by(b, first_user, definitions, callers)
            ]
            if intruders:
                user = definitions[first_user].name
                problems.append(
                    f"{where} should sit directly above {user}, its only caller; {intruders[0]} is in between"
                )
    return problems


def _is_main_guard(node: ast.stmt) -> bool:
    return (
        isinstance(node, ast.If)
        and isinstance(node.test, ast.Compare)
        and isinstance(node.test.left, ast.Name)
        and node.test.left.id == "__name__"
    )


def _entry_point_problems(tree: ast.Module, definitions: list[_Definition]) -> list[str]:
    problems: list[str] = []
    main = next((d for d in definitions if d.name == "main"), None)
    if main is not None and definitions[-1] is not main:
        problems.append(f"line {main.lineno}: main must be the last definition, but {definitions[-1].name} follows it")
    guard = next((n for n in tree.body if _is_main_guard(n)), None)
    if guard is not None and tree.body[-1] is not guard:
        problems.append(f"line {guard.lineno}: the __main__ guard must be the last statement in the module")
    return problems


def find_layout_problems(source: str) -> list[str]:
    """Every layout problem in one module's source text, as human-readable lines."""
    tree = ast.parse(source)
    definitions = [n for n in tree.body if isinstance(n, _DEFINITION_TYPES)]
    callers = _callers_of_each_definition(definitions)
    return _helper_problems(definitions, callers) + _entry_point_problems(tree, definitions)


def _source_files() -> list[Path]:
    """Every .py file under the src folder of each Visual Studio Python project (tests are exempt)."""
    src_folders = [pyproj.parent / "src" for pyproj in REPO_ROOT.glob("*/*.pyproj")]
    return sorted(path for src in src_folders for path in src.rglob("*.py"))


def _problems_by_module() -> dict[str, list[str]]:
    """Maps each offending module (repo-relative, forward slashes) to its problems; clean modules are omitted."""
    offenders: dict[str, list[str]] = {}
    for path in _source_files():
        try:
            problems = find_layout_problems(path.read_text(encoding="utf-8-sig"))
        except SyntaxError as error:
            problems = [f"line {error.lineno}: cannot be parsed ({error.msg})"]
        if problems:
            offenders[path.relative_to(REPO_ROOT).as_posix()] = problems
    return offenders


def _read_baseline() -> set[str]:
    if not BASELINE.is_file():
        return set()
    lines = (line.strip() for line in BASELINE.read_text(encoding="utf-8").splitlines())
    return {line for line in lines if line and not line.startswith("#")}


def _write_baseline(modules: list[str]) -> None:
    BASELINE.write_bytes("\r\n".join([*BASELINE_HEADER, *modules, ""]).encode("utf-8"))


def _print_problems(offenders: dict[str, list[str]]) -> None:
    for module, problems in offenders.items():
        print(f"  {module}")
        for problem in problems:
            print(f"    - {problem}")


def main(argv: list[str]) -> int:
    offenders = _problems_by_module()
    if "--report" in argv:
        _print_problems(offenders)
        print(f"{len(offenders)} module(s) need work, {sum(len(p) for p in offenders.values())} problem(s).")
        return 1 if offenders else 0
    if "--write-baseline" in argv:
        _write_baseline(sorted(offenders))
        print(f"Baseline written: {len(offenders)} module(s) listed.")
        return 0
    baseline = _read_baseline()
    new_offenders = {m: p for m, p in offenders.items() if m not in baseline}
    fixed = sorted(baseline - offenders.keys())
    if new_offenders:
        print("Function layout problems (see the rules in Thon.SolutionTools.Nov2026/src/check_function_layout.py):")
        _print_problems(new_offenders)
    if fixed:
        print("These modules now comply; delete their lines from function_layout_baseline.txt:")
        for module in fixed:
            print(f"  - {module}")
    if new_offenders or fixed:
        return 1
    print(f"Function layout OK ({len(baseline)} baselined module(s) still to refactor).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
