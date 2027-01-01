from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray
from scipy.optimize import curve_fit
from sklearn.metrics import mean_squared_error, r2_score

from bundle_of_fitted_curves_item import BundleOfFittedCurvesItem, build_bundle_of_fitted_curves_item
from fitted_cp_w_prime_curve_item import FittedCpWPrimeCurveItem
from fitted_endurance_curve_item import FittedEnduranceCurveItem
from fitted_sprint_curve_item import FittedSprintCurveItem
from power_curve_fitting_constants import (
    DEFAULT_RANGE_OF_TAU_TO_EXPLORE,
    LONG_RANGE_X_ORD,
    MAX_ACCEPTABLE_RMSE_PERCENT,
    MIN_REQUIRED_COORDINATES,
    PEAK_WATTS_CLAMP_ZONE_X_ORD,
)
from zwiftpower_90_day_best_curve_fitting_formulae import (
    cp_w_prime_formula,
    endurance_formula,
    sprint_formula,
)
from zwiftpower_90_day_best_watts_item import ZwiftPower90DayBestWattsItem


def _cp_w_prime_curve_is_ok(cp_w_prime_curve: FittedCpWPrimeCurveItem) -> bool:
    """Is this CP/W' fit good quality and physiologically plausible? Also the gate for the sprint and endurance checks."""
    # The CP/W' fit is unbounded, so it can return a negative CP or W', which are physiologically meaningless.
    # rmse_percent_of_p_5_minute_watts reports 0 when P(5 min) is not positive, which must not be mistaken for a perfect fit.
    cp_w_prime_fit_is_acceptable_quality = (
        cp_w_prime_curve.rmse_percent_of_p_5_minute_watts <= MAX_ACCEPTABLE_RMSE_PERCENT
    )
    if cp_w_prime_fit_is_acceptable_quality is False:
        return False

    cp_w_prime_fit_is_physiologically_plausible = (
        cp_w_prime_curve.critical_power_watts > 0.0 and cp_w_prime_curve.w_prime_joules > 0.0
    )

    return cp_w_prime_fit_is_physiologically_plausible


def _use_specific_tau_to_fit_sprint_curve(
    raw_xy_data: dict[int, float],
    tau_seconds: float,
) -> FittedSprintCurveItem:
    """
    Fit only P_max and P_vo2max of the exponential fatigue model.
    Used by do_curve_fit_using_sprint_formula once for each candidate tau.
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

    # fmt: off
    return FittedSprintCurveItem(
        p_max_watts                = p_max_watts,
        p_vo2max_watts             = p_vo2max_watts,
        tau_seconds                = tau_seconds,
        r2                         = r2,
        rmse                       = rmse,
        actual_and_predicted_watts = answer,
    )
    # fmt: on


def do_curve_fit_using_sprint_formula(
    raw_xy_data: dict[int, float],
    taus_to_explore: Sequence[float] = DEFAULT_RANGE_OF_TAU_TO_EXPLORE,
) -> FittedSprintCurveItem:
    """
    Fit the exponential fatigue model P(t) = (P_max - P_vo2max) * exp(-t / tau) + P_vo2max to duration and power
    data. The x axis is time in seconds and the y axis is power in watts.
    P_max is the maximum power, P_vo2max the power at VO2max and tau the fatigue time constant.

    Tau is not identifiable from a handful of noisy best-power points by a free fit, so it is optimized by search:
    for each candidate tau in taus_to_explore, P_max and P_vo2max are fitted with tau pinned, and the candidate with
    the lowest RMSE wins. The answer is therefore always one of the candidates, so tau is inside the range explored.
    If the best tau is the smallest or largest candidate, the true optimum probably lies beyond it. Pass a single
    candidate to pin tau. P_vo2max is only identifiable when the data extends to about 4 minutes, so supply best
    powers from about 2 s out to 240 s. The model is validated in the literature for about 3 s to 15 min.

    Args:
        raw_xy_data (dict[int, float]): Dictionary where keys are durations (seconds) and values are power (watts).
        taus_to_explore (Sequence[float]): The candidate fatigue time constants in seconds. Each must be > 0.

    Returns:
        FittedSprintCurveItem: The optimum P_max (watts), P_vo2max (watts) and tau (seconds, the optimum candidate),
        the R-squared value, the RMSE, and the original data paired with the predicted values. The zwift_id and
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

    # Three parameters cannot be fitted to fewer than 3 points
    if len(raw_xy_data) < 3:
        raise ValueError("The input dictionary must contain at least 3 elements.")

    best_fit: FittedSprintCurveItem | None = None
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


def do_curve_fit_using_cp_w_prime_formula(
    raw_xy_data: dict[int, float],
) -> FittedCpWPrimeCurveItem:
    """
    Estimate critical power parameter and corresponding w' parameter from duration and power data.
    Fits the nonlinear form power = cp_watts + w' / duration, which is the critical power model
    work = cp_watts * duration + w' divided through by duration. The x axis is time in seconds and the y axis is power in watts.
    cp_watts is the critical power parameter, and w' is the w' parameter (joules).

    Args:
        raw_xy_data (dict[int, float]): Dictionary where keys are durations (seconds) and values are power (watts).

    Returns:
        FittedCpWPrimeCurveItem: The values of cp_watts and w', the R-squared value, the RMSE, and the original
        data paired with the predicted values.

    Raises:
        ValueError: If fewer than 2 data points remain after removing zero powers and zero durations.
    """
    # Keep only elements with a non-zero power
    raw_xy_data = {k: v for k, v in raw_xy_data.items() if k != 0 and v != 0}

    # Two parameters cannot be fitted to fewer than 2 points
    if len(raw_xy_data) < 2:
        raise ValueError("The input dictionary must contain at least 2 elements.")

    # Convert keys and values of raw_xy_data to NumPy arrays
    duration_seconds: NDArray[np.float64] = np.array(list(raw_xy_data.keys()), dtype=float)
    power_watts: NDArray[np.float64] = np.array(list(raw_xy_data.values()), dtype=float)

    # Fit power = cp_watts + w' / duration; p0 is needed because cp_watts (~hundreds) and w' (~thousands) differ greatly in scale
    popt, _ = curve_fit(cp_w_prime_formula, duration_seconds, power_watts, p0=[250.0, 10_000.0])

    critical_power_parameter_watts: float = float(popt[0])
    w_prime_parameter_joules: float = float(popt[1])

    # Use the cp_w_prime_formula to calculate predicted y values based on the fitted parameters
    predicted_power_watts: NDArray[np.float64] = cp_w_prime_formula(
        duration_seconds, critical_power_parameter_watts, w_prime_parameter_joules
    )

    # Calculate the R-squared value
    r2: float = float(r2_score(power_watts, predicted_power_watts))

    # # Calculate the root mean square error (RMSE)
    rmse: float = float(np.sqrt(mean_squared_error(power_watts, predicted_power_watts)))

    # Recombine the original data and predicted values into a dictionary
    result: dict[int, tuple[float, float]] = {
        int(duration_seconds[i]): (power_watts[i], predicted_power_watts[i]) for i in range(len(duration_seconds))
    }

    # fmt: off
    return FittedCpWPrimeCurveItem(
        critical_power_watts       = critical_power_parameter_watts,
        w_prime_joules             = w_prime_parameter_joules,
        r2                         = r2,
        rmse                       = rmse,
        actual_and_predicted_watts = result,
    )
    # fmt: on


def do_curve_fit_using_endurance_formula(
    raw_xy_data: dict[int, float],
) -> FittedEnduranceCurveItem:
    """
    Perform modeling using the power-law decay model y = coefficient / duration_seconds^exponent, where exponent is
    typically positive so that power falls as duration increases.

    Args:
        raw_xy_data (dict[int, float]): Dictionary where keys are durations (seconds) and values are power (watts).

    Returns:
        FittedEnduranceCurveItem: The values of coefficient and exponent, the R-squared value, the RMSE, the extrapolated
        one-hour power, and the original data paired with the predicted values.

    Raises:
        ValueError: If fewer than 2 data points remain after removing zero durations and zero powers.
    """
    # Remove all elements from the dict raw_xy_data where either the key is zero or the value is zero
    raw_xy_data = {k: v for k, v in raw_xy_data.items() if k != 0 and v != 0}

    # Two parameters cannot be fitted to fewer than 2 points
    if len(raw_xy_data) < 2:
        raise ValueError("The input dictionary must contain at least 2 elements.")

    # Convert keys and values of raw_xy_data to float NumPy arrays (the keys are ints)
    duration_seconds: NDArray[np.float64] = np.array(list(raw_xy_data.keys()), dtype=float)
    power_watts: NDArray[np.float64] = np.array(list(raw_xy_data.values()), dtype=float)

    # Perform curve fitting using the endurance model
    popt, _ = curve_fit(endurance_formula, duration_seconds, power_watts)

    endurance_curve_coefficient: float = float(popt[0])
    endurance_curve_exponent: float = float(popt[1])

    # Use the endurance_formula to calculate predicted y values based on the fitted parameters
    predicted_power_watts: NDArray[np.float64] = endurance_formula(
        duration_seconds, endurance_curve_coefficient, endurance_curve_exponent
    )

    # Calculate the R-squared value
    r2: float = float(r2_score(power_watts, predicted_power_watts))

    # Calculate the root mean square error (RMSE)
    rmse: float = float(np.sqrt(mean_squared_error(power_watts, predicted_power_watts)))

    one_hour_power_watts: float = float(
        endurance_formula(np.array([3600.0]), endurance_curve_coefficient, endurance_curve_exponent)[0]
    )

    # Recombine the original duration, power and predicted power values into a dictionary
    result: dict[int, tuple[float, float]] = {
        int(duration_seconds[i]): (power_watts[i], predicted_power_watts[i]) for i in range(len(duration_seconds))
    }

    # fmt: off
    return FittedEnduranceCurveItem(
        coefficient                = endurance_curve_coefficient,
        exponent                   = endurance_curve_exponent,
        r2                         = r2,
        rmse                       = rmse,
        one_hour_power_watts       = one_hour_power_watts,
        actual_and_predicted_watts = result,
    )
    # fmt: on


def _sprint_curve_is_ok(sprint_curve: FittedSprintCurveItem) -> bool:
    """Quality gate used by compute_bundle_of_fitted_curves: is this sprint fit good, fitted and declining?"""
    # The quality gate is relative to P(15 s), so this is where we check if the RME fit is good quality
    if sprint_curve.rmse_percent_of_p_15_seconds_watts > MAX_ACCEPTABLE_RMSE_PERCENT:
        return False
    # A default (unfitted) sprint curve is all zeros
    if (
        sprint_curve.p_max_watts <= 0.0
        or sprint_curve.get_predicted_watts(15.0) <= 0.0
        or sprint_curve.p_vo2max_watts <= 0.0
        or sprint_curve.tau_seconds <= 0.0
    ):
        return False
    # Sprint curve must be a declining curve, it's rejected if not. highly unlikely eventuality. belt and braces
    return sprint_curve.p_max_watts > sprint_curve.p_vo2max_watts


def _endurance_curve_is_ok(endurance_curve: FittedEnduranceCurveItem) -> bool:
    """Quality gate used by compute_bundle_of_fitted_curves: is this endurance fit good, fitted and declining?"""
    # ditch if poor quality fit relative to governing power (40 minutes)
    if endurance_curve.rmse_percent_of_40_minute_power > MAX_ACCEPTABLE_RMSE_PERCENT:
        return False

    # A default (unfitted) endurance curve is all zeros
    if endurance_curve.coefficient <= 0.0 or endurance_curve.one_hour_power_watts <= 0.0:
        return False

    # Must be a declining curve, so ditch if exponent <= 0
    return endurance_curve.exponent > 0.0


def _sprint_curve_is_compatible_with_cp_w_prime(
    sprint_curve: FittedSprintCurveItem, cp_w_prime_curve: FittedCpWPrimeCurveItem
) -> bool:
    """Used by compute_bundle_of_fitted_curves: the sprint curve must not exceed the CP/W' curve at the shortest duration."""
    # the checks following this are meaningless if the CP/W' curve is not physiologically plausible
    if _cp_w_prime_curve_is_ok(cp_w_prime_curve) is False:
        return False

    # cp_w_prime watts go through the roof, so if the sprint watts curve is above CP/W' at the shortest duration, somethig is wrong.
    return sprint_curve.get_predicted_watts(PEAK_WATTS_CLAMP_ZONE_X_ORD) <= cp_w_prime_curve.get_predicted_watts(
        PEAK_WATTS_CLAMP_ZONE_X_ORD
    )


def _endurance_curve_is_compatible_with_cp_w_prime(
    endurance_curve: FittedEnduranceCurveItem, cp_w_prime_curve: FittedCpWPrimeCurveItem
) -> bool:
    """Used by compute_bundle_of_fitted_curves: the endurance curve must end up beneath the CP/W' curve at long durations."""
    # the checks following this are meaningless if the CP/W' curve is not physiologically plausible
    if _cp_w_prime_curve_is_ok(cp_w_prime_curve) is False:
        return False

    endurance_curve_is_beneath_cp_w_prime_eventually = endurance_curve.get_predicted_watts(
        LONG_RANGE_X_ORD
    ) < cp_w_prime_curve.get_predicted_watts(LONG_RANGE_X_ORD)

    return endurance_curve_is_beneath_cp_w_prime_eventually


def compute_bundle_of_fitted_curves(
    zwift_id: str,
    item: ZwiftPower90DayBestWattsItem,
    taus_to_explore: Sequence[float] = DEFAULT_RANGE_OF_TAU_TO_EXPLORE,
) -> BundleOfFittedCurvesItem | None:
    """
    Perform curve fitting on the given ZwiftPower90DayBestWattsItem and return the results.
    Returns None if the data is empty or none of the three curves could be fitted (too sparse or no convergence).
    A curve that could not be fitted while another could is left at its zeroed default and is not recommended.
    A sprint curve whose tau is at a limit of taus_to_explore is still recommended.
    taus_to_explore is the range of candidate fatigue time constants for the sprint fit.
    """

    all_x_to_y = item.export_all_x_to_y()

    if not all_x_to_y:
        return None

    x_to_y_sprint = item.export_x_to_y_for_sprint_modeling()
    x_to_y_cp_w_prime = item.export_x_to_y_for_cp_w_prime_modeling()
    x_to_y_endurance = item.export_x_to_y_for_endurance_modeling()

    sprint_curve = FittedSprintCurveItem()
    cp_w_prime_curve = FittedCpWPrimeCurveItem()
    endurance_curve = FittedEnduranceCurveItem()
    any_curve_fitted = False

    if len(x_to_y_sprint) >= MIN_REQUIRED_COORDINATES:
        try:
            sprint_curve = do_curve_fit_using_sprint_formula(x_to_y_sprint, taus_to_explore)
            any_curve_fitted = True
        except (ValueError, RuntimeError):
            sprint_curve = FittedSprintCurveItem()
    if len(x_to_y_cp_w_prime) >= MIN_REQUIRED_COORDINATES:
        try:
            cp_w_prime_curve = do_curve_fit_using_cp_w_prime_formula(x_to_y_cp_w_prime)
            any_curve_fitted = True
        except (ValueError, RuntimeError):
            cp_w_prime_curve = FittedCpWPrimeCurveItem()
    if len(x_to_y_endurance) >= MIN_REQUIRED_COORDINATES:
        try:
            endurance_curve = do_curve_fit_using_endurance_formula(x_to_y_endurance)
            any_curve_fitted = True
        except (ValueError, RuntimeError):
            endurance_curve = FittedEnduranceCurveItem()

    if not any_curve_fitted:
        return None

    sprint_curve.zwift_id = zwift_id
    cp_w_prime_curve.zwift_id = zwift_id
    endurance_curve.zwift_id = zwift_id

    cp_w_prime_curve.is_recommended = _cp_w_prime_curve_is_ok(cp_w_prime_curve)

    if _sprint_curve_is_ok(sprint_curve) and cp_w_prime_curve.is_recommended:
        sprint_curve.is_recommended = _sprint_curve_is_compatible_with_cp_w_prime(sprint_curve, cp_w_prime_curve)

    if _endurance_curve_is_ok(endurance_curve) and cp_w_prime_curve.is_recommended:
        endurance_curve.is_recommended = _endurance_curve_is_compatible_with_cp_w_prime(
            endurance_curve, cp_w_prime_curve
        )

    # fmt: off
    answer = build_bundle_of_fitted_curves_item(
        zwift_id                = zwift_id,
        fitted_sprint_curve     = sprint_curve,
        fitted_cp_w_prime_curve = cp_w_prime_curve,
        fitted_endurance_curve  = endurance_curve,
    )
    # fmt: on
    return answer
