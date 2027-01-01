"""Unit tests for the rules in check_function_layout.py, using small in-memory modules.

The check itself runs over the whole repository as the ``function-layout`` pre-commit hook; these tests pin down what
each rule does and does not flag, so changing a rule is a deliberate act.
"""

import pytest

from check_function_layout import find_layout_problems


def test_helper_directly_above_its_single_caller_is_clean() -> None:
    source = "def _helper() -> int:\n    return 1\n\n\ndef public() -> int:\n    return _helper()\n"
    assert find_layout_problems(source) == []


def test_helper_defined_after_its_caller_is_flagged() -> None:
    source = "def public() -> int:\n    return _helper()\n\n\ndef _helper() -> int:\n    return 1\n"
    problems = find_layout_problems(source)
    assert len(problems) == 1
    assert "_helper is defined after public" in problems[0]


def test_single_use_helper_separated_from_its_caller_is_flagged() -> None:
    source = (
        "def _helper() -> int:\n    return 1\n\n\n"
        "def other() -> int:\n    return 2\n\n\n"
        "def public() -> int:\n    return _helper()\n"
    )
    problems = find_layout_problems(source)
    assert len(problems) == 1
    assert "_helper should sit directly above public" in problems[0]
    assert "other is in between" in problems[0]


def test_chain_of_single_use_helpers_is_clean() -> None:
    source = (
        "def _inner() -> int:\n    return 1\n\n\n"
        "def _outer() -> int:\n    return _inner()\n\n\n"
        "def public() -> int:\n    return _outer()\n"
    )
    assert find_layout_problems(source) == []


def test_two_helpers_of_the_same_caller_are_clean() -> None:
    source = (
        "def _first() -> int:\n    return 1\n\n\n"
        "def _second() -> int:\n    return 2\n\n\n"
        "def public() -> int:\n    return _first() + _second()\n"
    )
    assert find_layout_problems(source) == []


def test_shared_helper_in_the_top_block_is_clean() -> None:
    source = (
        "def _shared() -> int:\n    return 1\n\n\n"
        "def first() -> int:\n    return _shared()\n\n\n"
        "def second() -> int:\n    return _shared()\n"
    )
    assert find_layout_problems(source) == []


def test_shared_helper_below_a_public_function_is_flagged() -> None:
    source = (
        "def first() -> int:\n    return 0\n\n\n"
        "def _shared() -> int:\n    return 1\n\n\n"
        "def second() -> int:\n    return _shared()\n\n\n"
        "def third() -> int:\n    return _shared()\n"
    )
    problems = find_layout_problems(source)
    assert len(problems) == 1
    assert "_shared is shared by second, third" in problems[0]
    assert "above first" in problems[0]


def test_class_counts_as_one_caller_of_a_helper_used_by_several_methods() -> None:
    source = (
        "def _helper() -> int:\n    return 1\n\n\n"
        "class Box:\n"
        "    def one(self) -> int:\n        return _helper()\n\n"
        "    def two(self) -> int:\n        return _helper()\n"
    )
    assert find_layout_problems(source) == []


def test_mutually_recursive_helpers_are_not_flagged() -> None:
    source = (
        "def _even(n: int) -> bool:\n    return n == 0 or _odd(n - 1)\n\n\n"
        "def _odd(n: int) -> bool:\n    return n != 0 and _even(n - 1)\n\n\n"
        "def public(n: int) -> bool:\n    return _even(n)\n"
    )
    assert find_layout_problems(source) == []


def test_a_local_variable_named_like_a_later_function_is_not_a_call() -> None:
    source = "def public() -> int:\n    main = 1\n    return main\n\n\ndef main() -> None:\n    public()\n"
    assert find_layout_problems(source) == []


def test_public_functions_may_call_each_other_in_any_order() -> None:
    source = "def first() -> int:\n    return second()\n\n\ndef second() -> int:\n    return 1\n"
    assert find_layout_problems(source) == []


def test_main_followed_by_another_definition_is_flagged() -> None:
    source = "def main() -> None:\n    pass\n\n\ndef later() -> None:\n    pass\n"
    problems = find_layout_problems(source)
    assert len(problems) == 1
    assert "main must be the last definition" in problems[0]


def test_statement_after_the_main_guard_is_flagged() -> None:
    source = 'def main() -> None:\n    pass\n\n\nif __name__ == "__main__":\n    main()\nCONSTANT = 1\n'
    problems = find_layout_problems(source)
    assert len(problems) == 1
    assert "__main__ guard must be the last statement" in problems[0]


@pytest.mark.parametrize("name", ["__getattr__", "__dir__"])
def test_module_dunder_functions_are_public_not_helpers(name: str) -> None:
    source = f"def {name}(key: str) -> int:\n    return 1\n\n\ndef public() -> int:\n    return {name}('x')\n"
    assert find_layout_problems(source) == []
