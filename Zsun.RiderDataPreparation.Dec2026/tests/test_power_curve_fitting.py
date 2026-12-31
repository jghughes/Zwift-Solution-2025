import numpy as np
import pytest
from numpy.typing import NDArray

from fitted_cp_w_prime_curve_item import FittedCpWPrimeCurveItem
from fitted_endurance_curve_item import FittedEnduranceCurveItem
from fitted_sprint_curve_item import FittedSprintCurveItem
from power_curve_fitting import (
    _cp_w_prime_curve_is_ok,
    _endurance_curve_is_ok,
    _sprint_curve_is_compatible_with_cp_w_prime,
    _sprint_curve_is_ok,
    compute_bundle_of_fitted_curves,
    do_curve_fit_using_cp_w_prime_formula,
    do_curve_fit_using_endurance_formula,
    do_curve_fit_using_sprint_formula,
)
from power_curve_fitting_constants import DEFAULT_RANGE_OF_TAU_TO_EXPLORE
from zwiftpower_90_day_best_curve_fitting_formulae import cp_w_prime_formula, endurance_formula, sprint_formula
from zwiftpower_90_day_best_watts_item import ZwiftPower90DayBestWattsItem

P_MAX_WATTS = 1200.0
P_VO2MAX_WATTS = 300.0
TAU_SECONDS = 45.0
DURATIONS: list[int] = [2, 5, 10, 15, 20, 30, 45, 60, 90, 120, 180, 240]


def _model_data(noise_watts: float = 0.0, tau_seconds: float = TAU_SECONDS) -> dict[int, float]:
    durations: NDArray[np.float64] = np.array(DURATIONS, dtype=float)
    power = sprint_formula(durations, P_MAX_WATTS, P_VO2MAX_WATTS, tau_seconds)
    noise = np.random.default_rng(seed=1).normal(0.0, noise_watts, size=len(DURATIONS)) if noise_watts else 0.0
    return {d: float(p) for d, p in zip(DURATIONS, power + noise, strict=True)}


def test_exponential_fatigue_fit_recovers_parameters_from_exact_data() -> None:
    fit = do_curve_fit_using_sprint_formula(_model_data())

    assert fit.p_max_watts == pytest.approx(P_MAX_WATTS, rel=1e-3)
    assert fit.p_vo2max_watts == pytest.approx(P_VO2MAX_WATTS, rel=1e-3)
    assert fit.tau_seconds == pytest.approx(TAU_SECONDS, rel=1e-3)
    assert fit.r2 == pytest.approx(1.0, abs=1e-6)
    assert fit.rmse == pytest.approx(0.0, abs=1e-2)


def test_exponential_fatigue_fit_tolerates_noise() -> None:
    fit = do_curve_fit_using_sprint_formula(_model_data(noise_watts=3.0), [TAU_SECONDS])

    assert fit.p_max_watts == pytest.approx(P_MAX_WATTS, rel=0.05)
    assert fit.p_vo2max_watts == pytest.approx(P_VO2MAX_WATTS, rel=0.1)
    assert fit.tau_seconds == TAU_SECONDS
    assert fit.r2 > 0.999
    assert fit.rmse < 10.0


def test_exponential_fatigue_fit_result_pairs_actual_and_predicted_power() -> None:
    data = _model_data()

    result = do_curve_fit_using_sprint_formula(data).actual_and_predicted_watts

    assert sorted(result) == DURATIONS
    for duration, (actual, predicted) in result.items():
        assert actual == pytest.approx(data[duration])
        assert predicted == pytest.approx(actual, abs=0.5)


def test_exponential_fatigue_fit_ignores_zero_durations_and_zero_powers() -> None:
    data = _model_data()
    data[0] = 1500.0
    data[300] = 0.0

    fit = do_curve_fit_using_sprint_formula(data)

    assert sorted(fit.actual_and_predicted_watts) == DURATIONS
    assert fit.p_max_watts == pytest.approx(P_MAX_WATTS, rel=1e-3)


def test_exponential_fatigue_fit_requires_three_points() -> None:
    with pytest.raises(ValueError, match="at least 3"):
        do_curve_fit_using_sprint_formula({1: 1000.0, 10: 700.0})


def test_exponential_fatigue_fit_pins_tau_when_given_a_single_candidate() -> None:
    data = _model_data(tau_seconds=60.0)

    fit = do_curve_fit_using_sprint_formula(data, [60.0])

    assert fit.tau_seconds == 60.0
    assert fit.p_max_watts == pytest.approx(P_MAX_WATTS, rel=1e-3)
    assert fit.p_vo2max_watts == pytest.approx(P_VO2MAX_WATTS, rel=1e-3)


def test_exponential_fatigue_fit_finds_the_optimum_tau_within_the_range() -> None:
    data = _model_data(tau_seconds=60.0)

    fit = do_curve_fit_using_sprint_formula(data, [20.0, 40.0, 60.0, 80.0])

    assert fit.tau_seconds == 60.0
    assert fit.p_max_watts == pytest.approx(P_MAX_WATTS, rel=1e-3)
    assert fit.p_vo2max_watts == pytest.approx(P_VO2MAX_WATTS, rel=1e-3)


def test_exponential_fatigue_fit_clamps_tau_to_the_edge_of_the_range() -> None:
    data = _model_data(tau_seconds=150.0)
    explored = [20.0, 40.0, 60.0, 80.0]

    tau = do_curve_fit_using_sprint_formula(data, explored).tau_seconds

    assert tau == max(explored)


def test_exponential_fatigue_fit_defaults_to_the_standard_range_of_tau() -> None:
    tau = do_curve_fit_using_sprint_formula(_model_data()).tau_seconds

    assert min(DEFAULT_RANGE_OF_TAU_TO_EXPLORE) <= tau <= max(DEFAULT_RANGE_OF_TAU_TO_EXPLORE)


def test_exponential_fatigue_fit_requires_a_candidate_tau() -> None:
    with pytest.raises(ValueError, match="At least one"):
        do_curve_fit_using_sprint_formula(_model_data(), [])


def test_exponential_fatigue_fit_plateau_is_identified_from_data_out_to_four_minutes() -> None:
    # CP/W' hyperbola capped at a sprint peak: P_vo2max must land near the 4 minute power, not at zero or the 30 s power
    data = {d: min(1000.0, 230.0 + 13000.0 / d) for d in DURATIONS}

    p_vo2max = do_curve_fit_using_sprint_formula(data).p_vo2max_watts

    assert data[240] * 0.75 < p_vo2max < data[240] * 1.05


@pytest.mark.parametrize("tau", [0.0, -5.0])
def test_exponential_fatigue_fit_rejects_non_positive_tau(tau: float) -> None:
    with pytest.raises(ValueError, match="greater than zero"):
        do_curve_fit_using_sprint_formula(_model_data(), [tau])


def test_critical_power_fit_returns_an_item_that_recovers_parameters() -> None:
    durations = np.array([180, 300, 600, 900, 1200], dtype=float)
    power = cp_w_prime_formula(durations, 250.0, 20000.0)
    data = {int(d): float(p) for d, p in zip(durations, power, strict=True)}

    fit = do_curve_fit_using_cp_w_prime_formula(data)

    assert fit.critical_power_watts == pytest.approx(250.0, rel=1e-3)
    assert fit.w_prime_joules == pytest.approx(20000.0, rel=1e-3)
    assert fit.r2 == pytest.approx(1.0, abs=1e-6)
    assert sorted(fit.actual_and_predicted_watts) == sorted(data)


def test_endurance_fit_returns_an_item_that_recovers_parameters() -> None:
    durations = np.array([60, 120, 300, 600, 1200, 3600], dtype=float)
    power = endurance_formula(durations, 900.0, 0.2)
    data = {int(d): float(p) for d, p in zip(durations, power, strict=True)}

    fit = do_curve_fit_using_endurance_formula(data)

    assert fit.coefficient == pytest.approx(900.0, rel=1e-2)
    assert fit.exponent == pytest.approx(0.2, rel=1e-2)
    assert fit.r2 == pytest.approx(1.0, abs=1e-6)
    assert sorted(fit.actual_and_predicted_watts) == sorted(data)


def _sprint_item(rmse: float = 5.0) -> FittedSprintCurveItem:
    return FittedSprintCurveItem(
        p_max_watts=P_MAX_WATTS,
        p_vo2max_watts=P_VO2MAX_WATTS,
        tau_seconds=TAU_SECONDS,
        rmse=rmse,
    )


def _plausible_cp_w_prime_item() -> FittedCpWPrimeCurveItem:
    return FittedCpWPrimeCurveItem(critical_power_watts=250.0, w_prime_joules=15000.0, rmse=2.0)


def test_sprint_curve_rmse_is_expressed_as_a_percentage_of_the_power_at_15_seconds() -> None:
    sprint = _sprint_item(rmse=10.0)
    expected_p15 = (P_MAX_WATTS - P_VO2MAX_WATTS) * np.exp(-15.0 / TAU_SECONDS) + P_VO2MAX_WATTS

    assert sprint.get_predicted_watts(15.0) == pytest.approx(expected_p15)
    assert sprint.rmse_percent_of_p_15_seconds_watts == pytest.approx(10.0 / expected_p15 * 100.0)


def test_unfitted_sprint_curve_reports_zero_power_at_15_seconds_and_zero_rmse_percent() -> None:
    sprint = FittedSprintCurveItem()

    assert sprint.get_predicted_watts(15.0) == 0.0
    assert sprint.rmse_percent_of_p_15_seconds_watts == 0.0


def test_cp_w_prime_curve_rmse_is_expressed_as_a_percentage_of_the_power_at_5_minutes() -> None:
    cp_w_prime = _plausible_cp_w_prime_item()

    assert cp_w_prime.get_predicted_watts(300.0) == pytest.approx(250.0 + 15000.0 / 300.0)
    assert cp_w_prime.rmse_percent_of_p_5_minute_watts == pytest.approx(2.0 / 300.0 * 100.0)


def test_unfitted_cp_w_prime_curve_is_not_ok() -> None:
    cp_w_prime = FittedCpWPrimeCurveItem()

    assert cp_w_prime.get_predicted_watts(300.0) == 0.0
    assert cp_w_prime.rmse_percent_of_p_5_minute_watts == 0.0
    assert _cp_w_prime_curve_is_ok(cp_w_prime) is False


def test_endurance_curve_rmse_is_expressed_as_a_percentage_of_the_power_at_40_minutes() -> None:
    endurance = FittedEnduranceCurveItem(coefficient=900.0, exponent=0.2, rmse=4.0)
    expected_p40 = 900.0 / 2400.0**0.2

    assert endurance.get_predicted_watts(2400.0) == pytest.approx(expected_p40)
    assert endurance.rmse_percent_of_40_minute_power == pytest.approx(4.0 / expected_p40 * 100.0)


def test_unfitted_endurance_curve_is_not_ok() -> None:
    endurance = FittedEnduranceCurveItem()

    assert endurance.get_predicted_watts(2400.0) == 0.0
    assert endurance.rmse_percent_of_40_minute_power == 0.0
    assert _endurance_curve_is_ok(endurance) is False


def test_rmse_percentages_are_written_to_the_data_transfer_objects() -> None:
    sprint = _sprint_item()
    cp_w_prime = _plausible_cp_w_prime_item()
    endurance = FittedEnduranceCurveItem(coefficient=900.0, exponent=0.2, rmse=4.0)

    sprint_dto = FittedSprintCurveItem.to_data_transfer_object(sprint)
    cp_w_prime_dto = FittedCpWPrimeCurveItem.to_data_transfer_object(cp_w_prime)
    endurance_dto = FittedEnduranceCurveItem.to_data_transfer_object(endurance)

    assert sprint_dto.rmse_percent_of_p_15_seconds_watts == sprint.rmse_percent_of_p_15_seconds_watts
    assert cp_w_prime_dto.rmse_percent_of_p_5_minute_watts == cp_w_prime.rmse_percent_of_p_5_minute_watts
    assert endurance_dto.rmse_percent_of_40_minute_power == endurance.rmse_percent_of_40_minute_power


def test_sprint_curve_beneath_cp_w_prime_at_the_shortest_duration_is_compatible() -> None:
    assert _sprint_curve_is_compatible_with_cp_w_prime(_sprint_item(), _plausible_cp_w_prime_item()) is True


def test_sprint_curve_above_cp_w_prime_at_the_shortest_duration_is_not_compatible() -> None:
    sprint = _sprint_item()
    sprint.p_max_watts = 100_000.0

    assert _sprint_curve_is_compatible_with_cp_w_prime(sprint, _plausible_cp_w_prime_item()) is False


def test_sprint_curve_with_poor_fit_relative_to_power_at_10_seconds_is_not_ok() -> None:
    sprint = _sprint_item(rmse=500.0)

    assert _sprint_curve_is_ok(sprint) is False


def test_sprint_curve_with_good_fit_is_ok() -> None:
    assert _sprint_curve_is_ok(_sprint_item()) is True


def test_unfitted_sprint_curve_is_not_ok() -> None:
    assert _sprint_curve_is_ok(FittedSprintCurveItem()) is False


def test_composite_fit_of_empty_data_returns_none() -> None:
    assert compute_bundle_of_fitted_curves("1", ZwiftPower90DayBestWattsItem()) is None


def test_sprint_curve_whose_power_rises_with_duration_is_not_ok() -> None:
    sprint = _sprint_item()
    sprint.p_max_watts = P_VO2MAX_WATTS - 10.0

    assert _sprint_curve_is_ok(sprint) is False


def test_endurance_curve_whose_power_rises_with_duration_is_not_ok() -> None:
    endurance = FittedEnduranceCurveItem(coefficient=100.0, exponent=-0.1, one_hour_power_watts=150.0, rmse=1.0)

    assert _endurance_curve_is_ok(endurance) is False

    endurance.exponent = 0.2
    endurance.coefficient = 900.0
    endurance.one_hour_power_watts = 200.0

    assert _endurance_curve_is_ok(endurance) is True


def test_composite_fit_returns_none_when_no_curve_can_be_fitted() -> None:
    item = ZwiftPower90DayBestWattsItem()
    item.best_power_10s_watts = 800.0
    item.best_power_60s_watts = 500.0

    assert compute_bundle_of_fitted_curves("1", item) is None
