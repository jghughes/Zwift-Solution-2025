import pytest

from number_and_time_formatting import truncate


@pytest.mark.parametrize(
    ("value", "digits", "expected"),
    [
        (0.29, 2, 0.29),  # 0.29 * 100 is 28.999999999999996 in binary floating point
        (1.15, 2, 1.15),
        (4.35, 1, 4.3),
        (1.999, 2, 1.99),
        (-0.29, 2, -0.29),
        (-1.999, 2, -1.99),
        (123.456, 0, 123.0),
        (1234.0, -2, 1200.0),
    ],
)
def test_truncate_cuts_towards_zero_without_float_noise(value: float, digits: int, expected: float) -> None:
    assert truncate(value, digits) == expected
