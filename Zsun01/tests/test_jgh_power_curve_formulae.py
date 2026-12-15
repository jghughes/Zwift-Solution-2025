import numpy as np
import pytest
from numpy.typing import NDArray

from jgh_power_curve_formulae import (
    critical_power_formula,
    endurance_decay_formula,
    solve_critical_power_formula_for_duration_seconds,
    solve_endurance_decay_formula_for_duration_seconds,
    solve_sprint_fatigue_formula_for_duration_seconds,
    sprint_fatigue_formula,
)

CP_WATTS = 300.0
W_PRIME_JOULES = 15_000.0
P_MAX_WATTS = 1200.0
P_VO2MAX_WATTS = 400.0
TAU_SECONDS = 12.0


def test_critical_power_solver_is_inverse_of_model() -> None:
    durations: NDArray[np.float64] = np.array([5.0, 20.0, 60.0, 120.0, 180.0])
    power = critical_power_formula(durations, CP_WATTS, W_PRIME_JOULES)

    recovered = solve_critical_power_formula_for_duration_seconds(CP_WATTS, W_PRIME_JOULES, power)

    np.testing.assert_allclose(recovered, durations)


def test_critical_power_solver_known_value() -> None:
    # 15 kJ above CP at 100 W above CP lasts 150 s
    recovered = solve_critical_power_formula_for_duration_seconds(CP_WATTS, W_PRIME_JOULES, np.array([400.0]))

    np.testing.assert_allclose(recovered, [150.0])


def test_critical_power_solver_is_nan_at_or_below_cp() -> None:
    recovered = solve_critical_power_formula_for_duration_seconds(CP_WATTS, W_PRIME_JOULES, np.array([CP_WATTS, 250.0]))

    assert np.isnan(recovered).all()


def test_power_law_solver_is_inverse_of_model() -> None:
    durations: NDArray[np.float64] = np.array([5.0, 60.0, 600.0])
    power = endurance_decay_formula(durations, 900.0, 0.12)

    recovered = solve_endurance_decay_formula_for_duration_seconds(900.0, 0.12, power)

    np.testing.assert_allclose(recovered, durations)


def test_decay_formula_accepts_integer_durations_with_negative_integer_exponent() -> None:
    durations = np.array([1, 10, 100])

    power = endurance_decay_formula(durations, 900.0, -1)

    np.testing.assert_allclose(power, [900.0, 9000.0, 90000.0])


def test_power_law_solver_is_nan_for_non_positive_power() -> None:
    recovered = solve_endurance_decay_formula_for_duration_seconds(900.0, 0.12, np.array([0.0, -5.0]))

    assert np.isnan(recovered).all()


def test_power_law_solver_rejects_zero_exponent() -> None:
    with pytest.raises(ValueError, match="must not be zero"):
        solve_endurance_decay_formula_for_duration_seconds(900.0, 0.0, np.array([300.0]))


def test_exponential_fatigue_model_known_values() -> None:
    durations: NDArray[np.float64] = np.array([1.0, TAU_SECONDS, 1000.0])

    power = sprint_fatigue_formula(durations, P_MAX_WATTS, P_VO2MAX_WATTS, TAU_SECONDS)

    # At t = tau the fatigable part (P_max - P_vo2max) has fallen to 1/e; for large t power reaches P_vo2max
    expected = [
        P_VO2MAX_WATTS + (P_MAX_WATTS - P_VO2MAX_WATTS) * np.exp(-1.0 / TAU_SECONDS),
        P_VO2MAX_WATTS + (P_MAX_WATTS - P_VO2MAX_WATTS) / np.e,
        P_VO2MAX_WATTS,
    ]
    np.testing.assert_allclose(power, expected)


def test_exponential_fatigue_half_life_is_tau_ln2() -> None:
    half_life: NDArray[np.float64] = np.array([TAU_SECONDS * np.log(2)])

    power = sprint_fatigue_formula(half_life, P_MAX_WATTS, P_VO2MAX_WATTS, TAU_SECONDS)

    np.testing.assert_allclose(power, [P_VO2MAX_WATTS + (P_MAX_WATTS - P_VO2MAX_WATTS) / 2])


def test_exponential_fatigue_solver_is_inverse_of_model() -> None:
    durations: NDArray[np.float64] = np.array([1.0, 2.0, 5.0, 10.0, 15.0, 20.0, 30.0, 90.0])
    power = sprint_fatigue_formula(durations, P_MAX_WATTS, P_VO2MAX_WATTS, TAU_SECONDS)

    recovered = solve_sprint_fatigue_formula_for_duration_seconds(P_MAX_WATTS, P_VO2MAX_WATTS, TAU_SECONDS, power)

    np.testing.assert_allclose(recovered, durations)


def test_exponential_fatigue_solver_known_value() -> None:
    # Power halfway between P_vo2max and P_max is reached at tau * ln(2)
    recovered = solve_sprint_fatigue_formula_for_duration_seconds(
        P_MAX_WATTS, P_VO2MAX_WATTS, TAU_SECONDS, np.array([800.0])
    )

    np.testing.assert_allclose(recovered, [TAU_SECONDS * np.log(2)])


def test_exponential_fatigue_solver_is_nan_below_asymptote() -> None:
    with np.errstate(invalid="ignore"):
        recovered = solve_sprint_fatigue_formula_for_duration_seconds(
            P_MAX_WATTS, P_VO2MAX_WATTS, TAU_SECONDS, np.array([300.0])
        )

    assert np.isnan(recovered).all()


def test_exponential_fatigue_solver_is_nan_for_degenerate_model() -> None:
    recovered = solve_sprint_fatigue_formula_for_duration_seconds(400.0, 400.0, TAU_SECONDS, np.array([500.0]))

    assert np.isnan(recovered).all()


def test_exponential_fatigue_solver_is_inverse_when_p_max_below_p_vo2max() -> None:
    durations: NDArray[np.float64] = np.array([1.0, 10.0, 30.0])
    power = sprint_fatigue_formula(durations, 300.0, 400.0, TAU_SECONDS)

    recovered = solve_sprint_fatigue_formula_for_duration_seconds(300.0, 400.0, TAU_SECONDS, power)

    np.testing.assert_allclose(recovered, durations)


def test_exponential_fatigue_solver_matches_model_tau_fallback() -> None:
    durations: NDArray[np.float64] = np.array([1.0, 10.0, 30.0])
    power = sprint_fatigue_formula(durations, P_MAX_WATTS, P_VO2MAX_WATTS, 0.0)

    recovered = solve_sprint_fatigue_formula_for_duration_seconds(P_MAX_WATTS, P_VO2MAX_WATTS, 0.0, power)

    np.testing.assert_allclose(recovered, durations)


def test_exponential_fatigue_model_rejects_durations_below_one_second() -> None:
    with pytest.raises(ValueError, match="less than 1"):
        sprint_fatigue_formula(np.array([0.5, 10.0]), P_MAX_WATTS, P_VO2MAX_WATTS, TAU_SECONDS)
