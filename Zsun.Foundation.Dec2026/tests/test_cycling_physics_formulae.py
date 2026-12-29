import pytest

from cycling_physics_formulae import calculate_power_from_velocity, solve_for_velocity_from_power_using_binary_search


def test_zero_height_raises_clear_error_instead_of_failing_to_bracket() -> None:
    # Crr * cos(theta) cancels sin(theta) at -0.4%, and zero height removes aero drag, so no speed exists.
    with pytest.raises(ValueError, match="CdA"):
        solve_for_velocity_from_power_using_binary_search(20.0, 0.0, 8.0, -0.4)


def test_negative_height_raises() -> None:
    with pytest.raises(ValueError, match="CdA"):
        solve_for_velocity_from_power_using_binary_search(200.0, -170.0, 78.0, 0.0)


def test_non_positive_mass_raises() -> None:
    with pytest.raises(ValueError, match="total_mass_kg"):
        solve_for_velocity_from_power_using_binary_search(200.0, 175.0, 0.0, 0.0)


def test_zero_power_returns_zero_even_with_zero_height() -> None:
    assert solve_for_velocity_from_power_using_binary_search(0.0, 0.0, 8.0, 0.0) == 0.0


def test_valid_inputs_round_trip_power_to_velocity() -> None:
    speed_kph = solve_for_velocity_from_power_using_binary_search(250.0, 175.0, 88.0, 0.0)
    assert calculate_power_from_velocity(speed_kph, 175.0, 88.0, 0.0) == pytest.approx(250.0, abs=0.5)
