import numpy as np
import pytest
from numpy.typing import NDArray

from jgh_power_curve_fitting import (
    PINNED_TAU_SECONDS,
    RANGE_OF_TAU_TO_EXPLORE,
    do_curve_fit_with_critical_power_formula,
    do_curve_fit_with_decay_model,
    do_curve_fit_with_exponential_fatigue_formula,
)
from jgh_power_curve_formulae import critical_power_formula, decay_formula, exponential_fatigue_formula

P_MAX_WATTS = 1200.0
P_VO2MAX_WATTS = 300.0
TAU_SECONDS = PINNED_TAU_SECONDS
DURATIONS: list[int] = [2, 5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 240]


def _model_data(noise_watts: float = 0.0, tau_seconds: float = TAU_SECONDS) -> dict[int, float]:
    durations: NDArray[np.float64] = np.array(DURATIONS, dtype=float)
    power = exponential_fatigue_formula(durations, P_MAX_WATTS, P_VO2MAX_WATTS, tau_seconds)
    noise = np.random.default_rng(seed=1).normal(0.0, noise_watts, size=len(DURATIONS)) if noise_watts else 0.0
    return {d: float(p) for d, p in zip(DURATIONS, power + noise, strict=True)}


def test_exponential_fatigue_fit_recovers_parameters_from_exact_data() -> None:
    fit = do_curve_fit_with_exponential_fatigue_formula(_model_data())

    assert fit.p_max_watts == pytest.approx(P_MAX_WATTS, rel=1e-3)
    assert fit.p_vo2max_watts == pytest.approx(P_VO2MAX_WATTS, rel=1e-3)
    assert fit.tau_seconds == pytest.approx(TAU_SECONDS, rel=1e-3)
    assert fit.r2 == pytest.approx(1.0, abs=1e-6)
    assert fit.rmse_exponential == pytest.approx(0.0, abs=1e-2)


def test_exponential_fatigue_fit_tolerates_noise() -> None:
    fit = do_curve_fit_with_exponential_fatigue_formula(_model_data(noise_watts=3.0), [TAU_SECONDS])

    assert fit.p_max_watts == pytest.approx(P_MAX_WATTS, rel=0.05)
    assert fit.p_vo2max_watts == pytest.approx(P_VO2MAX_WATTS, rel=0.1)
    assert fit.tau_seconds == TAU_SECONDS
    assert fit.r2 > 0.999
    assert fit.rmse_exponential < 10.0


def test_exponential_fatigue_fit_result_pairs_actual_and_predicted_power() -> None:
    data = _model_data()

    result = do_curve_fit_with_exponential_fatigue_formula(data).actual_and_predicted_watts

    assert sorted(result) == DURATIONS
    for duration, (actual, predicted) in result.items():
        assert actual == pytest.approx(data[duration])
        assert predicted == pytest.approx(actual, abs=0.5)


def test_exponential_fatigue_fit_ignores_zero_durations_and_zero_powers() -> None:
    data = _model_data()
    data[0] = 1500.0
    data[300] = 0.0

    fit = do_curve_fit_with_exponential_fatigue_formula(data)

    assert sorted(fit.actual_and_predicted_watts) == DURATIONS
    assert fit.p_max_watts == pytest.approx(P_MAX_WATTS, rel=1e-3)


def test_exponential_fatigue_fit_requires_three_points() -> None:
    with pytest.raises(ValueError, match="at least 3"):
        do_curve_fit_with_exponential_fatigue_formula({1: 1000.0, 10: 700.0})


def test_exponential_fatigue_fit_pins_tau_when_given_a_single_candidate() -> None:
    data = _model_data(tau_seconds=60.0)

    fit = do_curve_fit_with_exponential_fatigue_formula(data, [60.0])

    assert fit.tau_seconds == 60.0
    assert fit.p_max_watts == pytest.approx(P_MAX_WATTS, rel=1e-3)
    assert fit.p_vo2max_watts == pytest.approx(P_VO2MAX_WATTS, rel=1e-3)


def test_exponential_fatigue_fit_finds_the_optimum_tau_within_the_range() -> None:
    data = _model_data(tau_seconds=60.0)

    fit = do_curve_fit_with_exponential_fatigue_formula(data, [20.0, 40.0, 60.0, 80.0])

    assert fit.tau_seconds == 60.0
    assert fit.p_max_watts == pytest.approx(P_MAX_WATTS, rel=1e-3)
    assert fit.p_vo2max_watts == pytest.approx(P_VO2MAX_WATTS, rel=1e-3)


def test_exponential_fatigue_fit_clamps_tau_to_the_edge_of_the_range() -> None:
    data = _model_data(tau_seconds=150.0)
    explored = [20.0, 40.0, 60.0, 80.0]

    tau = do_curve_fit_with_exponential_fatigue_formula(data, explored).tau_seconds

    assert tau == max(explored)


def test_exponential_fatigue_fit_defaults_to_the_standard_range_of_tau() -> None:
    tau = do_curve_fit_with_exponential_fatigue_formula(_model_data()).tau_seconds

    assert min(RANGE_OF_TAU_TO_EXPLORE) <= tau <= max(RANGE_OF_TAU_TO_EXPLORE)


def test_exponential_fatigue_fit_requires_a_candidate_tau() -> None:
    with pytest.raises(ValueError, match="At least one"):
        do_curve_fit_with_exponential_fatigue_formula(_model_data(), [])


def test_exponential_fatigue_fit_plateau_is_identified_from_data_out_to_four_minutes() -> None:
    # CP/W' hyperbola capped at a sprint peak: P_vo2max must land near the 4 minute power, not at zero or the 30 s power
    data = {d: min(1000.0, 230.0 + 13000.0 / d) for d in DURATIONS}

    p_vo2max = do_curve_fit_with_exponential_fatigue_formula(data).p_vo2max_watts

    assert data[240] * 0.75 < p_vo2max < data[240] * 1.05


@pytest.mark.parametrize("tau", [0.0, -5.0])
def test_exponential_fatigue_fit_rejects_non_positive_tau(tau: float) -> None:
    with pytest.raises(ValueError, match="greater than zero"):
        do_curve_fit_with_exponential_fatigue_formula(_model_data(), [tau])


def test_critical_power_fit_returns_an_item_that_recovers_parameters() -> None:
    durations = np.array([180, 300, 600, 900, 1200], dtype=float)
    power = critical_power_formula(durations, 250.0, 20000.0)
    data = {int(d): float(p) for d, p in zip(durations, power, strict=True)}

    fit = do_curve_fit_with_critical_power_formula(data)

    assert fit.critical_power_watts == pytest.approx(250.0, rel=1e-3)
    assert fit.work_capacity_joules == pytest.approx(20000.0, rel=1e-3)
    assert fit.r2 == pytest.approx(1.0, abs=1e-6)
    assert sorted(fit.actual_and_predicted_watts) == sorted(data)


def test_decay_fit_returns_an_item_that_recovers_parameters() -> None:
    durations = np.array([60, 120, 300, 600, 1200, 3600], dtype=float)
    power = decay_formula(durations, 900.0, 0.2)
    data = {int(d): float(p) for d, p in zip(durations, power, strict=True)}

    fit = do_curve_fit_with_decay_model(data)

    assert fit.coefficient == pytest.approx(900.0, rel=1e-2)
    assert fit.exponent == pytest.approx(0.2, rel=1e-2)
    assert fit.r2 == pytest.approx(1.0, abs=1e-6)
    assert sorted(fit.actual_and_predicted_watts) == sorted(data)
