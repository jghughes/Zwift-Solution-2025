from collections.abc import Sequence
from typing import Any

import numpy as np
from numpy.typing import NDArray
from scipy.optimize import brentq, curve_fit
from sklearn.metrics import mean_squared_error, r2_score

from constants import (
    CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD,
    DEFAULT_RANGE_OF_TAU_TO_EXPLORE,
    LONG_RANGE_X_ORD,
    MAX_ACCEPTABLE_RMSE_PERCENT,
    PEAK_WATTS_CLAMP_ZONE_X_ORD,
)
from cp_wprime_curve_item import CpWprimeCurveItem
from curve_fitting_result_item import CurveFittingResultItem
from datamodel_builders import build_CurveFittingResultItem
from endurance_curve_item import EnduranceCurveItem
from power_curve_formulae import (
    cp_wprime_formula,
    endurance_formula,
    sprint_formula,
)
from sprint_curve_item import SprintCurveItem
from zwiftpower_flattened_90_day_watts_item import ZwiftPowerFlattened90dayWattsItem


def _use_specific_tau_to_fit_sprint_curve(
    raw_xy_data: dict[int, float],
    tau_seconds: float,
) -> SprintCurveItem:
    """
    Fit only P_max and P_vo2max of the exponential fatigue model.
    The data must already be free of zero durations and zero powers and hold at least 3 points.
    """
    duration_seconds: NDArray[np.float64] = np.array(list(raw_xy_data.keys()), dtype=float)
    power_watts: NDArray[np.float64] = np.array(list(raw_xy_data.values()), dtype=float)

    def pinned_tau_model(t: NDArray[np.float64], p_max: float, p_vo2max: float) -> NDArray[np.float64]:
        return sprint_formula(t, p_max, p_vo2max, tau_seconds)

    # Starting guesses: P_max above the best power, P_vo2max below the weakest
    initial_guess = [float(np.max(power_watts)) * 1.1, float(np.min(power_watts)) * 0.8]

    # Bounds keep the parameters physically meaningful: powers >= 0
    popt, _ = curve_fit(
        pinned_tau_model,
        duration_seconds,
        power_watts,
        p0=initial_guess,
        bounds=([0.0, 0.0], [np.inf, np.inf]),
        maxfev=10_000,
    )

    p_max_watts: float = float(popt[0])
    p_vo2max_watts: float = float(popt[1])

    predicted_power_watts: NDArray[np.float64] = sprint_formula(
        duration_seconds,
        p_max_watts,
        p_vo2max_watts,
        tau_seconds,
    )

    r2: float = float(r2_score(power_watts, predicted_power_watts))

    rmse: float = float(np.sqrt(mean_squared_error(power_watts, predicted_power_watts)))

    # Recombine the original data and predicted values into a dictionary
    answer: dict[int, tuple[float, float]] = {
        int(duration_seconds[i]): (power_watts[i], predicted_power_watts[i]) for i in range(len(duration_seconds))
    }

    return SprintCurveItem(
        p_max_watts=p_max_watts,
        p_vo2max_watts=p_vo2max_watts,
        tau_seconds=tau_seconds,
        r2=r2,
        rmse=rmse,
        actual_and_predicted_watts=answer,
    )


def do_curve_fit_using_sprint_formula(
    raw_xy_data: dict[int, float],
    taus_to_explore: Sequence[float] = DEFAULT_RANGE_OF_TAU_TO_EXPLORE,
) -> SprintCurveItem:
    """
    Fit the exponential fatigue model P(t) = (P_max - P_vo2max) * exp(-t / tau) + P_vo2max to duration and power
    data. The x axis is time in seconds and the y axis is power in watts.
    P_max is the maximum power, P_vo2max the power at VO2max and tau the fatigue time constant.

    Tau is not identifiable from a handful of noisy best-power points by a free fit, so it is optimised by search:
    for each candidate tau in taus_to_explore, P_max and P_vo2max are fitted with tau pinned, and the candidate with
    the lowest RMSE wins. The answer is therefore always one of the candidates, so tau is inside the range explored.
    If the best tau is the smallest or largest candidate, the true optimum probably lies beyond it. Pass a single
    candidate to pin tau. P_vo2max is only identifiable when the data extends to about 4 minutes, so supply best
    powers from about 2 s out to 240 s. The model is validated in the literature for about 3 s to 15 min.

    Args:
        raw_xy_data (dict[int, float]): Dictionary where keys are durations (seconds) and values are power (watts).
        taus_to_explore (Sequence[float]): The candidate fatigue time constants in seconds. Each must be > 0.

    Returns:
        SprintCurveItem: The optimum P_max (watts), P_vo2max (watts) and tau (seconds, the optimum candidate),
        the R-squared value, the RMSE, and the original data paired with the predicted values. The zwiftID and
        rider_name are left at their defaults for the caller to fill in.

    Raises:
        ValueError: If fewer than 3 data points remain after removing zero powers and zero durations, if no
        candidate tau is given, or if any candidate tau is not positive.
        RuntimeError: If the fit does not converge for any candidate tau.
    """
    if not taus_to_explore:
        raise ValueError("At least one candidate fatigue time constant is required.")
    if any(tau <= 0.0 for tau in taus_to_explore):
        raise ValueError("The fatigue time constant must be greater than zero.")

    # Keep only elements with a non-zero duration and a non-zero power
    raw_xy_data = {k: v for k, v in raw_xy_data.items() if k != 0 and v != 0}

    # Insist on at least 3 points so the fit is never exactly determined
    if len(raw_xy_data) < 3:
        raise ValueError("The input dictionary must contain at least 3 elements.")

    best_fit: SprintCurveItem | None = None
    for tau in taus_to_explore:
        try:
            candidate_fit = _use_specific_tau_to_fit_sprint_curve(raw_xy_data, float(tau))
        except (ValueError, RuntimeError):
            continue
        if best_fit is None or candidate_fit.rmse < best_fit.rmse:
            best_fit = candidate_fit

    if best_fit is None:
        raise RuntimeError("The exponential fatigue fit did not converge for any candidate fatigue time constant.")

    return best_fit


def do_curve_fit_using_cp_wprime_formula(
    raw_xy_data: dict[int, float],
) -> CpWprimeCurveItem:
    """
    Estimate critical power parameter and corresponding work capacity parameter from duration and power data.
    Fits the nonlinear form power = cp_watts + w' / duration, which is the critical power model
    work = cp_watts * duration + w' divided through by duration. The x axis is time in seconds and the y axis is power in watts.
    cp_watts is the critical power parameter, and w' is the work capacity parameter (joules).

    Args:
        raw_xy_data_cp (dict[int, float]): Dictionary where keys are durations (seconds) and values are power (watts).

    Returns:
        CpWprimeCurveItem: The values of cp_watts and w', the R-squared value, the RMSE, and the original
        data paired with the predicted values.

    Raises:
        ValueError: If fewer than 2 data points remain after removing zero powers and zero durations.
    """
    # Keep only elements with a non-zero power
    raw_xy_data = {k: v for k, v in raw_xy_data.items() if k != 0 and v != 0}

    # Two parameters cannot be fitted to fewer than 2 points
    if len(raw_xy_data) < 2:
        raise ValueError("The input dictionary must contain at least 2 elements.")

    # Convert keys and values of raw_xy_data_cp to NumPy arrays
    duration_seconds: NDArray[np.float64] = np.array(list(raw_xy_data.keys()), dtype=float)
    power_watts: NDArray[np.float64] = np.array(list(raw_xy_data.values()), dtype=float)

    # Fit power = cp_watts + w' / duration; p0 is needed because cp_watts (~hundreds) and w' (~thousands) differ greatly in scale
    popt, _ = curve_fit(cp_wprime_formula, duration_seconds, power_watts, p0=[250.0, 10_000.0])

    critical_power_parameter_watts: float = float(popt[0])
    work_capacity_parameter_joules: float = float(popt[1])

    # Use the cp_w_prime_formula to calculate predicted y values based on the fitted parameters
    predicted_power_watts: NDArray[np.float64] = cp_wprime_formula(
        duration_seconds, critical_power_parameter_watts, work_capacity_parameter_joules
    )

    # Calculate the R-squared value
    r2: float = float(r2_score(power_watts, predicted_power_watts))

    # # Calculate the root mean square error (RMSE)
    rmse: float = float(np.sqrt(mean_squared_error(power_watts, predicted_power_watts)))

    # Recombine the original data and predicted values into a dictionary
    result: dict[int, tuple[float, float]] = {
        int(duration_seconds[i]): (power_watts[i], predicted_power_watts[i]) for i in range(len(duration_seconds))
    }

    return CpWprimeCurveItem(
        critical_power_watts=critical_power_parameter_watts,
        work_capacity_joules=work_capacity_parameter_joules,
        r2=r2,
        rmse=rmse,
        actual_and_predicted_watts=result,
    )


def do_curve_fit_using_endurance_decay_formula(
    raw_xy_data: dict[int, float],
) -> EnduranceCurveItem:
    """
    Perform modeling using the power-law decay model y = coefficient / duration_seconds^exponent, where exponent is
    typically positive so that power falls as duration increases.

    Args:
        raw_xy_data_cp (dict[int, float]): Dictionary where keys are durations (seconds) and values are power (watts).

    Returns:
        EnduranceCurveItem: The values of coefficient and exponent, the R-squared value, the RMSE, the extrapolated
        one-hour power and the RMSE as a percent of it (infinite if the one-hour power is not positive), and the
        original data paired with the predicted values.

    Raises:
        ValueError: If fewer than 2 data points remain after removing zero durations and zero powers.
    """
    # Remove all elements from the dict raw_xy_data_cp where either the key is zero or the value is zero
    raw_xy_data = {k: v for k, v in raw_xy_data.items() if k != 0 and v != 0}

    # Raise an error if the dict contains less than 2 elements
    if len(raw_xy_data) < 2:
        raise ValueError("The input dictionary must contain at least 2 elements.")

    # Convert keys and values of raw_xy_data_cp to float NumPy arrays (the keys are ints)
    duration_seconds: NDArray[np.float64] = np.array(list(raw_xy_data.keys()), dtype=float)
    power_watts: NDArray[np.float64] = np.array(list(raw_xy_data.values()), dtype=float)

    # Perform curve fitting using the decay model
    popt, _ = curve_fit(endurance_formula, duration_seconds, power_watts)

    decay_curve_coefficient: float = float(popt[0])
    decay_curve_exponent: float = float(popt[1])

    # Use the decay_formula to calculate predicted y values based on the fitted parameters
    predicted_power_watts: NDArray[np.float64] = endurance_formula(
        duration_seconds, decay_curve_coefficient, decay_curve_exponent
    )

    # Calculate the R-squared value
    r2: float = float(r2_score(power_watts, predicted_power_watts))

    # Calculate the root mean square error (RMSE)
    rmse: float = float(np.sqrt(mean_squared_error(power_watts, predicted_power_watts)))

    # The governing power for this curve is the extrapolated one-hour power, so the RMSE is expressed relative to it
    one_hour_power_watts: float = float(
        endurance_formula(np.array([3600.0]), decay_curve_coefficient, decay_curve_exponent)[0]
    )
    rmse_percent_of_one_hour_power_watts: float = (
        rmse / one_hour_power_watts * 100.0 if one_hour_power_watts > 0.0 else float("inf")
    )

    # Recombine the original duration, power and predicted power values into a dictionary
    result: dict[int, tuple[float, float]] = {
        int(duration_seconds[i]): (power_watts[i], predicted_power_watts[i]) for i in range(len(duration_seconds))
    }

    return EnduranceCurveItem(
        coefficient=decay_curve_coefficient,
        exponent=decay_curve_exponent,
        r2=r2,
        rmse=rmse,
        one_hour_power_watts=one_hour_power_watts,
        rmse_percent_of_one_hour_power_watts=rmse_percent_of_one_hour_power_watts,
        actual_and_predicted_watts=result,
    )


def do_composite_curve_fit(
    zwiftId: str,
    item: ZwiftPowerFlattened90dayWattsItem,
    taus_to_explore: Sequence[float] = DEFAULT_RANGE_OF_TAU_TO_EXPLORE,
) -> CurveFittingResultItem | None:
    """
    Perform curve fitting on the given ZwiftPowerFlattened90dayWattsItem and return the results.
    Returns None if the data is empty or none of the three curves could be fitted (too sparse or no convergence).
    A curve that could not be fitted while another could is left at its zeroed default and is not recommended.
    A sprint curve whose tau is at a limit of taus_to_explore is still recommended.
    taus_to_explore is the range of candidate fatigue time constants for the sprint fit.
    """
    min_required_coordinates = 15

    ordinates = item.export_all_x_y_ordinates()

    if not ordinates:
        return None

    xy_coords_sprint = item.export_x_y_ordinates_for_exponential_fatigue_modelling()
    xy_coords_cp_w_prime = item.export_x_y_ordinates_for_cp_w_prime_modelling()
    xy_coords_endurance = item.export_x_y_ordinates_for_decay_modelling()

    sprint_curve = SprintCurveItem()
    cp_wprime_curve = CpWprimeCurveItem()
    endurance_curve = EnduranceCurveItem()
    any_curve_fitted = False

    if len(xy_coords_sprint) >= min_required_coordinates:
        try:
            sprint_curve = do_curve_fit_using_sprint_formula(xy_coords_sprint, taus_to_explore)
            any_curve_fitted = True
        except (ValueError, RuntimeError):
            sprint_curve = SprintCurveItem()
    if len(xy_coords_cp_w_prime) >= min_required_coordinates:
        try:
            cp_wprime_curve = do_curve_fit_using_cp_wprime_formula(xy_coords_cp_w_prime)
            any_curve_fitted = True
        except (ValueError, RuntimeError):
            cp_wprime_curve = CpWprimeCurveItem()
    if len(xy_coords_endurance) >= min_required_coordinates:
        try:
            endurance_curve = do_curve_fit_using_endurance_decay_formula(xy_coords_endurance)
            any_curve_fitted = True
        except (ValueError, RuntimeError):
            endurance_curve = EnduranceCurveItem()

    if not any_curve_fitted:
        return None

    sprint_curve.zwiftID = zwiftId
    cp_wprime_curve.zwiftID = zwiftId
    endurance_curve.zwiftID = zwiftId

    cp_wprime_curve.isRecommended = _cp_wprime_curve_is_ok(cp_wprime_curve)

    if _sprint_curve_is_ok(sprint_curve) and cp_wprime_curve.isRecommended:
        sprint_curve.isRecommended = _sprint_curve_is_compatible_with_cp_wprime(sprint_curve, cp_wprime_curve)

    if _endurance_curve_is_ok(endurance_curve) and cp_wprime_curve.isRecommended:
        endurance_curve.isRecommended = _endurance_curve_is_compatible_with_cp_wprime(endurance_curve, cp_wprime_curve)

    # this calculation is for interest. not used downstream. Interesting to know where the two curves intersect.
    if sprint_curve.isRecommended and cp_wprime_curve.isRecommended:
        intersection_of_the_two_curves = _calculate_sprint_to_cp_intersection_x_ordinate(sprint_curve, cp_wprime_curve)
        sprint_curve.intersection_with_cp_wprime_curve_seconds = intersection_of_the_two_curves

    answer = build_CurveFittingResultItem(
        zwift_id=zwiftId,
        fitted_sprint_curve=sprint_curve,
        fitted_cp_w_prime_curve=cp_wprime_curve,
        fitted_endurance_curve=endurance_curve,
    )
    return answer


def _sprint_watts(sprint_curve: SprintCurveItem, seconds: float) -> float:
    return float(
        sprint_formula(
            np.array([seconds]),
            sprint_curve.p_max_watts,
            sprint_curve.p_vo2max_watts,
            sprint_curve.tau_seconds,
        )[0]
    )


def _cp_wprime_watts(cp_wprime_curve: CpWprimeCurveItem, seconds: float) -> float:
    return float(
        cp_wprime_formula(
            np.array([seconds]), cp_wprime_curve.critical_power_watts, cp_wprime_curve.work_capacity_joules
        )[0]
    )


def _endurance_watts(endurance_curve: EnduranceCurveItem, seconds: float) -> float:
    return float(endurance_formula(np.array([seconds]), endurance_curve.coefficient, endurance_curve.exponent)[0])


def _cp_wprime_curve_is_ok(cp_wprime_curve: CpWprimeCurveItem) -> bool:
    # The CP/W' fit is unbounded, so it can return a negative CP or W', which are physiologically meaningless.
    # rmse_percent_of_cp reports 0 when CP is not positive, which must not be mistaken for a perfect fit.
    cp_wprime_fit_is_acceptable_quality = cp_wprime_curve.rmse_percent_of_cp <= MAX_ACCEPTABLE_RMSE_PERCENT
    if cp_wprime_fit_is_acceptable_quality is False:
        return False

    cp_wprime_fit_is_physiologically_plausible = (
        cp_wprime_curve.critical_power_watts > 0.0 and cp_wprime_curve.work_capacity_joules > 0.0
    )

    return cp_wprime_fit_is_physiologically_plausible


def _sprint_curve_is_ok(sprint_curve: SprintCurveItem) -> bool:
    # The quality gate is relative to P(10 s), so this is where we check if the RME fit is good quality
    if sprint_curve.rmse_percent_of_p_10_seconds_watts > MAX_ACCEPTABLE_RMSE_PERCENT:
        return False
    # A default (unfitted) sprint curve is all zeros
    if (
        sprint_curve.p_max_watts <= 0.0
        or sprint_curve.p_10_seconds_watts <= 0.0
        or sprint_curve.p_vo2max_watts <= 0.0
        or sprint_curve.tau_seconds <= 0.0
    ):
        return False
    # Sprint curve must be a declining curve, it's rejected if not. highly unlikely eventuality. belt and braces
    return sprint_curve.p_max_watts > sprint_curve.p_vo2max_watts


def _endurance_curve_is_ok(endurance_curve: EnduranceCurveItem) -> bool:
    # ditch if poor quality fit relative to governing power (1 hour)
    if endurance_curve.rmse_percent_of_one_hour_power_watts > MAX_ACCEPTABLE_RMSE_PERCENT:
        return False

    # A default (unfitted) endurance curve is all zeros
    if endurance_curve.coefficient <= 0.0 or endurance_curve.one_hour_power_watts <= 0.0:
        return False

    # Must be a declining curve, so ditch if exponent <= 0
    return endurance_curve.exponent > 0.0


def _sprint_curve_is_compatible_with_cp_wprime(
    sprint_curve: SprintCurveItem, cp_wprime_curve: CpWprimeCurveItem
) -> bool:
    # the checks following this are meaningless if the CP/W' curve is not physiologically plausible
    if _cp_wprime_curve_is_ok(cp_wprime_curve) is False:
        return False

    # cp_wprime watts go through the roof, so if the sprint watts curve is above CP/W' at the shortest duration, somethig is wrong.
    if _sprint_watts(sprint_curve, PEAK_WATTS_CLAMP_ZONE_X_ORD) > _cp_wprime_watts(
        cp_wprime_curve, PEAK_WATTS_CLAMP_ZONE_X_ORD
    ):
        return False

    # ditch if VO2 max power is less than CP power, which is physiologically impossible after a few minutes.
    return _sprint_watts(sprint_curve, CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD) > _cp_wprime_watts(
        cp_wprime_curve, CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD
    )


def _endurance_curve_is_compatible_with_cp_wprime(
    endurance_curve: EnduranceCurveItem, cp_wprime_curve: CpWprimeCurveItem
) -> bool:
    # the checks following this are meaningless if the CP/W' curve is not physiologically plausible
    if _cp_wprime_curve_is_ok(cp_wprime_curve) is False:
        return False

    endurance_curve_is_beneath_cp_wprime_eventually = _endurance_watts(
        endurance_curve, LONG_RANGE_X_ORD
    ) < _cp_wprime_watts(cp_wprime_curve, LONG_RANGE_X_ORD)

    return endurance_curve_is_beneath_cp_wprime_eventually


def _calculate_sprint_to_cp_intersection_x_ordinate(
    sprint_curve: SprintCurveItem, cp_wprime_curve: CpWprimeCurveItem
) -> float:
    """
    Calculate the x ordinate of the intersection of the sprint curve and the CP/W' curve.
    Returns 0.0 if the curves do not intersect (the convention of SprintCurveItem),
    otherwise returns the x ordinate of the intersection (seconds). The search range
    is across the full spectrum from peak watts x-ordinate to a long range x-ordinate.
    The graph could conceivably intersect anywhere.
    """

    # Define a function that calculates the difference between the two curves at a given duration
    def difference(duration: float) -> float:
        return _sprint_watts(sprint_curve, duration) - _cp_wprime_watts(cp_wprime_curve, duration)

    # Use a numerical method to find the root of the difference function
    try:
        root: Any = brentq(difference, PEAK_WATTS_CLAMP_ZONE_X_ORD, LONG_RANGE_X_ORD)
        x_ordinate = float(root)
        return x_ordinate
    except ValueError:
        # If no intersection is found in the range, return 0.0, which SprintCurveItem defines as "no intersection"
        return 0.0


def _calculate_cp_to_endurance_intersection_x_ordinate(
    cp_wprime_curve: CpWprimeCurveItem, endurance_curve: EnduranceCurveItem
) -> float:
    """
    Calculate the x ordinate of the intersection of the CP/W' curve and the endurance curve.
    Returns 0.0 if the curves do not intersect (the convention of CpWprimeCurveItem),
    otherwise returns the x ordinate of the intersection (seconds). The search range
    is across the full spectrum from peak watts x-ordinate to a long range x-ordinate.
    The graph could conceivably intersect anywhere.
    """

    # Define a function that calculates the difference between the two curves at a given duration
    def difference(duration: float) -> float:
        return _cp_wprime_watts(cp_wprime_curve, duration) - _endurance_watts(endurance_curve, duration)

    # Use a numerical method to find the root of the difference function
    try:
        root: Any = brentq(difference, CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD, LONG_RANGE_X_ORD)
        x_ordinate = float(root)
        return x_ordinate
    except ValueError:
        # If no intersection is found in the range, return 0.0, which CpWprimeCurveItem defines as "no intersection"
        return 0.0
