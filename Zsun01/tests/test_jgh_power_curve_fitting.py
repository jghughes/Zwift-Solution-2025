import numpy as np
import pytest
from numpy.typing import NDArray

from jgh_power_curve_fit_models import exponential_fatigue_model
from jgh_power_curve_fitting import (
    PINNED_FATIGUE_TIME_CONSTANT_SECONDS,
    do_curve_fit_with_exponential_fatigue_model,
)

P_MAX_WATTS = 1200.0
P_VO2MAX_WATTS = 300.0
TAU_SECONDS = PINNED_FATIGUE_TIME_CONSTANT_SECONDS
DURATIONS: list[int] = [2, 5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 240]


def _model_data(noise_watts: float = 0.0, tau_seconds: float = TAU_SECONDS) -> dict[int, float]:
    durations: NDArray[np.float64] = np.array(DURATIONS, dtype=float)
    power = exponential_fatigue_model(durations, P_MAX_WATTS, P_VO2MAX_WATTS, tau_seconds)
    noise = np.random.default_rng(seed=1).normal(0.0, noise_watts, size=len(DURATIONS)) if noise_watts else 0.0
    return {d: float(p) for d, p in zip(DURATIONS, power + noise, strict=True)}


def test_exponential_fatigue_fit_recovers_parameters_from_exact_data() -> None:
    p_max, p_vo2max, tau, r2, rmse, _ = do_curve_fit_with_exponential_fatigue_model(_model_data())

    assert p_max == pytest.approx(P_MAX_WATTS, rel=1e-3)
    assert p_vo2max == pytest.approx(P_VO2MAX_WATTS, rel=1e-3)
    assert tau == pytest.approx(TAU_SECONDS, rel=1e-3)
    assert r2 == pytest.approx(1.0, abs=1e-6)
    assert rmse == pytest.approx(0.0, abs=1e-2)


def test_exponential_fatigue_fit_tolerates_noise() -> None:
    p_max, p_vo2max, tau, r2, rmse, _ = do_curve_fit_with_exponential_fatigue_model(_model_data(noise_watts=3.0))

    assert p_max == pytest.approx(P_MAX_WATTS, rel=0.05)
    assert p_vo2max == pytest.approx(P_VO2MAX_WATTS, rel=0.1)
    assert tau == TAU_SECONDS
    assert r2 > 0.999
    assert rmse < 10.0


def test_exponential_fatigue_fit_result_pairs_actual_and_predicted_power() -> None:
    data = _model_data()

    *_, result = do_curve_fit_with_exponential_fatigue_model(data)

    assert sorted(result) == DURATIONS
    for duration, (actual, predicted) in result.items():
        assert actual == pytest.approx(data[duration])
        assert predicted == pytest.approx(actual, abs=0.5)


def test_exponential_fatigue_fit_ignores_zero_durations_and_zero_powers() -> None:
    data = _model_data()
    data[0] = 1500.0
    data[300] = 0.0

    p_max, _, _, _, _, result = do_curve_fit_with_exponential_fatigue_model(data)

    assert sorted(result) == DURATIONS
    assert p_max == pytest.approx(P_MAX_WATTS, rel=1e-3)


def test_exponential_fatigue_fit_requires_three_points() -> None:
    with pytest.raises(ValueError, match="at least 3"):
        do_curve_fit_with_exponential_fatigue_model({1: 1000.0, 10: 700.0})


def test_exponential_fatigue_fit_pins_tau_to_the_given_value() -> None:
    data = _model_data(tau_seconds=60.0)

    p_max, p_vo2max, tau, *_ = do_curve_fit_with_exponential_fatigue_model(data, fatigue_time_constant_seconds=60.0)

    assert tau == 60.0
    assert p_max == pytest.approx(P_MAX_WATTS, rel=1e-3)
    assert p_vo2max == pytest.approx(P_VO2MAX_WATTS, rel=1e-3)


def test_exponential_fatigue_fit_plateau_is_identified_from_data_out_to_four_minutes() -> None:
    # CP/W' hyperbola capped at a sprint peak: P_vo2max must land near the 4 minute power, not at zero or the 30 s power
    data = {d: min(1000.0, 230.0 + 13000.0 / d) for d in DURATIONS}

    _, p_vo2max, *_ = do_curve_fit_with_exponential_fatigue_model(data)

    assert data[240] * 0.75 < p_vo2max < data[240]


@pytest.mark.parametrize("tau", [0.0, -5.0])
def test_exponential_fatigue_fit_rejects_non_positive_tau(tau: float) -> None:
    with pytest.raises(ValueError, match="greater than zero"):
        do_curve_fit_with_exponential_fatigue_model(_model_data(), fatigue_time_constant_seconds=tau)
