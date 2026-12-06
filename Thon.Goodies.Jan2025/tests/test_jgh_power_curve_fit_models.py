import numpy as np
import pytest
from numpy.typing import NDArray

from jgh_power_curve_fit_models import (
    algebraic_power_law_model,
    critical_power_model,
    solve_algebraic_power_law_model_for_duration_seconds,
    solve_critical_power_model_for_duration_seconds,
)

CP_WATTS = 300.0
W_PRIME_JOULES = 15_000.0


def test_critical_power_solver_is_inverse_of_model() -> None:
    durations: NDArray[np.float64] = np.array([5.0, 20.0, 60.0, 120.0, 180.0])
    power = critical_power_model(durations, CP_WATTS, W_PRIME_JOULES)

    recovered = solve_critical_power_model_for_duration_seconds(CP_WATTS, W_PRIME_JOULES, power)

    np.testing.assert_allclose(recovered, durations)


def test_critical_power_solver_known_value() -> None:
    # 15 kJ above CP at 100 W above CP lasts 150 s
    recovered = solve_critical_power_model_for_duration_seconds(CP_WATTS, W_PRIME_JOULES, np.array([400.0]))

    np.testing.assert_allclose(recovered, [150.0])


@pytest.mark.parametrize("power", [250.0, CP_WATTS])
def test_critical_power_solver_rejects_power_at_or_below_cp(power: float) -> None:
    with pytest.raises(ValueError, match="greater than critical_power_parameter_watts"):
        solve_critical_power_model_for_duration_seconds(CP_WATTS, W_PRIME_JOULES, np.array([power]))


@pytest.mark.parametrize("power", [301.0, 310.0, 3400.0])
def test_critical_power_solver_rejects_duration_outside_validity_range(power: float) -> None:
    with pytest.raises(ValueError, match="validity range"):
        solve_critical_power_model_for_duration_seconds(CP_WATTS, W_PRIME_JOULES, np.array([power]))


def test_power_law_solver_is_inverse_of_model() -> None:
    durations: NDArray[np.float64] = np.array([5.0, 60.0, 600.0])
    power = algebraic_power_law_model(durations, 900.0, 0.12)

    recovered = solve_algebraic_power_law_model_for_duration_seconds(900.0, 0.12, power)

    np.testing.assert_allclose(recovered, durations)
