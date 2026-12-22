import numpy as np
import pytest
from numpy.typing import NDArray

import power_curve_fitting
from constants import (
    CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD,
    DEFAULT_RANGE_OF_TAU_TO_EXPLORE,
    PEAK_WATTS_CLAMP_ZONE_X_ORD,
)
from cp_wprime_curve_item import CpWprimeCurveItem
from endurance_curve_item import EnduranceCurveItem
from power_curve_fitting import (
    _calculate_intersection_x_ordinate,
    _cp_wprime_watts,
    _endurance_curve_is_compatible_with_cp_wprime,
    _endurance_curve_is_ok,
    _sprint_curve_is_compatible_with_cp_wprime,
    _sprint_curve_is_ok,
    _sprint_watts,
    do_composite_curve_fit,
    do_curve_fit_using_cp_wprime_formula,
    do_curve_fit_using_endurance_decay_formula,
    do_curve_fit_using_sprint_formula,
)
from power_curve_formulae import cp_wprime_formula, endurance_formula, sprint_formula
from sprint_curve_item import SprintCurveItem
from zwiftpower_flattened_90_day_watts_item import ZwiftPowerFlattened90dayWattsItem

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
    power = cp_wprime_formula(durations, 250.0, 20000.0)
    data = {int(d): float(p) for d, p in zip(durations, power, strict=True)}

    fit = do_curve_fit_using_cp_wprime_formula(data)

    assert fit.critical_power_watts == pytest.approx(250.0, rel=1e-3)
    assert fit.work_capacity_joules == pytest.approx(20000.0, rel=1e-3)
    assert fit.r2 == pytest.approx(1.0, abs=1e-6)
    assert sorted(fit.actual_and_predicted_watts) == sorted(data)


def test_decay_fit_returns_an_item_that_recovers_parameters() -> None:
    durations = np.array([60, 120, 300, 600, 1200, 3600], dtype=float)
    power = endurance_formula(durations, 900.0, 0.2)
    data = {int(d): float(p) for d, p in zip(durations, power, strict=True)}

    fit = do_curve_fit_using_endurance_decay_formula(data)

    assert fit.coefficient == pytest.approx(900.0, rel=1e-2)
    assert fit.exponent == pytest.approx(0.2, rel=1e-2)
    assert fit.r2 == pytest.approx(1.0, abs=1e-6)
    assert sorted(fit.actual_and_predicted_watts) == sorted(data)


def _sprint_item(intersection_seconds: float, rmse: float = 5.0) -> SprintCurveItem:
    return SprintCurveItem(
        p_max_watts=P_MAX_WATTS,
        p_vo2max_watts=P_VO2MAX_WATTS,
        tau_seconds=TAU_SECONDS,
        rmse=rmse,
        intersection_with_cp_wprime_curve_seconds=intersection_seconds,
    )


def _plausible_cp_wprime_item() -> CpWprimeCurveItem:
    return CpWprimeCurveItem(critical_power_watts=250.0, work_capacity_joules=15000.0, rmse=2.0)


def test_sprint_curve_rmse_is_expressed_as_a_percentage_of_the_power_at_10_seconds() -> None:
    sprint = _sprint_item(intersection_seconds=30.0, rmse=10.0)
    expected_p10 = (P_MAX_WATTS - P_VO2MAX_WATTS) * np.exp(-10.0 / TAU_SECONDS) + P_VO2MAX_WATTS

    assert sprint.p_10_seconds_watts == pytest.approx(expected_p10)
    assert sprint.rmse_percent_of_p_10_seconds_watts == pytest.approx(10.0 / expected_p10 * 100.0)


def test_unfitted_sprint_curve_reports_zero_power_at_10_seconds_and_zero_rmse_percent() -> None:
    sprint = SprintCurveItem()

    assert sprint.p_10_seconds_watts == 0.0
    assert sprint.rmse_percent_of_p_10_seconds_watts == 0.0


def test_sprint_curve_intersection_survives_the_data_transfer_object_round_trip() -> None:
    dto = SprintCurveItem.to_dataTransferObject(_sprint_item(intersection_seconds=27.5))

    assert dto.intersection_with_cp_wprime_curve_seconds == 27.5
    assert SprintCurveItem.from_dataTransferObject(dto).intersection_with_cp_wprime_curve_seconds == 27.5


@pytest.mark.parametrize("intersection_seconds", [0.0, 30.0, 120.0])
def test_sprint_curve_compatibility_does_not_depend_on_the_intersection(intersection_seconds: float) -> None:
    sprint = _sprint_item(intersection_seconds)

    assert _sprint_curve_is_compatible_with_cp_wprime(sprint, _plausible_cp_wprime_item()) is True


def test_sprint_curve_beneath_cp_wprime_at_the_handover_is_not_compatible() -> None:
    sprint = _sprint_item(intersection_seconds=30.0)
    sprint.p_vo2max_watts = 200.0

    assert _sprint_curve_is_compatible_with_cp_wprime(sprint, _plausible_cp_wprime_item()) is False


def test_sprint_curve_with_poor_fit_relative_to_power_at_10_seconds_is_not_ok() -> None:
    sprint = _sprint_item(intersection_seconds=30.0, rmse=500.0)

    assert _sprint_curve_is_ok(sprint) is False


def test_sprint_curve_with_good_fit_is_ok() -> None:
    assert _sprint_curve_is_ok(_sprint_item(intersection_seconds=30.0)) is True


def test_unfitted_sprint_curve_is_not_ok() -> None:
    assert _sprint_curve_is_ok(SprintCurveItem()) is False


def test_composite_fit_of_empty_data_returns_none() -> None:
    assert do_composite_curve_fit("1", ZwiftPowerFlattened90dayWattsItem()) is None


def _rider_with_hyperbolic_best_powers() -> ZwiftPowerFlattened90dayWattsItem:
    item = ZwiftPowerFlattened90dayWattsItem()
    for duration in range(1, 7201):
        if hasattr(item, f"bp_{duration}"):
            setattr(item, f"bp_{duration}", min(1000.0, 230.0 + 13000.0 / duration))
    return item


@pytest.mark.parametrize("intersection_seconds", [30.0, 60.0])
def test_composite_fit_assigns_the_intersection_to_the_sprint_curve(
    monkeypatch: pytest.MonkeyPatch, intersection_seconds: float
) -> None:
    monkeypatch.setattr(
        power_curve_fitting, "_calculate_intersection_x_ordinate", lambda _sprint, _cp: intersection_seconds
    )

    result = do_composite_curve_fit("1", _rider_with_hyperbolic_best_powers())

    assert result is not None
    assert result.fitted_cp_w_prime_curve.isRecommended is True
    assert result.fitted_sprint_curve.intersection_with_cp_wprime_curve_seconds == intersection_seconds
    assert result.fitted_sprint_curve.isRecommended is True


def test_composite_fit_finds_the_intersection_within_the_compatibility_range() -> None:
    # Idealised hyperbolic data fits a sprint plateau that crosses CP + W'/t beyond 360 s but before the handover
    result = do_composite_curve_fit("1", _rider_with_hyperbolic_best_powers())

    assert result is not None
    sprint = result.fitted_sprint_curve
    cp_wprime = result.fitted_cp_w_prime_curve
    intersection = sprint.intersection_with_cp_wprime_curve_seconds
    assert sprint.isRecommended is True
    assert PEAK_WATTS_CLAMP_ZONE_X_ORD <= intersection <= CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD
    assert _sprint_watts(sprint, intersection) == pytest.approx(_cp_wprime_watts(cp_wprime, intersection), abs=1e-3)


def test_intersection_is_found_between_the_clamp_zone_and_the_endurance_handover() -> None:
    sprint = _sprint_item(intersection_seconds=0.0)
    cp_wprime = _plausible_cp_wprime_item()

    intersection = _calculate_intersection_x_ordinate(sprint, cp_wprime)

    assert PEAK_WATTS_CLAMP_ZONE_X_ORD < intersection < CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD
    assert _sprint_watts(sprint, intersection) == pytest.approx(_cp_wprime_watts(cp_wprime, intersection), abs=1e-3)


def test_intersection_is_zero_when_the_curves_do_not_intersect() -> None:
    sprint = _sprint_item(intersection_seconds=0.0)
    sprint.p_vo2max_watts = 200.0

    assert _calculate_intersection_x_ordinate(sprint, _plausible_cp_wprime_item()) == 0.0


def test_sprint_curve_whose_power_rises_with_duration_is_not_ok() -> None:
    sprint = _sprint_item(intersection_seconds=30.0)
    sprint.p_max_watts = P_VO2MAX_WATTS - 10.0

    assert _sprint_curve_is_ok(sprint) is False


def test_endurance_curve_whose_power_rises_with_duration_is_not_ok() -> None:
    endurance = EnduranceCurveItem(coefficient=100.0, exponent=-0.1, one_hour_power_watts=150.0, rmse=1.0)

    assert _endurance_curve_is_ok(endurance) is False

    endurance.exponent = 0.2
    endurance.coefficient = 900.0
    endurance.one_hour_power_watts = 200.0

    assert _endurance_curve_is_ok(endurance) is True


def test_endurance_curve_is_compatible_only_when_beneath_cp_wprime_at_the_handover() -> None:
    cp_wprime = _plausible_cp_wprime_item()
    beneath = EnduranceCurveItem(coefficient=900.0, exponent=0.2, one_hour_power_watts=200.0)
    above = EnduranceCurveItem(coefficient=1200.0, exponent=0.2, one_hour_power_watts=270.0)

    assert _endurance_curve_is_compatible_with_cp_wprime(beneath, cp_wprime) is True
    assert _endurance_curve_is_compatible_with_cp_wprime(above, cp_wprime) is False


def test_composite_fit_returns_none_when_no_curve_can_be_fitted() -> None:
    item = ZwiftPowerFlattened90dayWattsItem()
    item.bp_10 = 800.0
    item.bp_60 = 500.0

    assert do_composite_curve_fit("1", item) is None
