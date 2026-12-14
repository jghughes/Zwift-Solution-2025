from collections.abc import Sequence
from dataclasses import replace

import numpy as np
from numpy.typing import NDArray
from scipy.optimize import curve_fit
from sklearn.metrics import mean_squared_error, r2_score

from critical_power_curve_fit_item import CriticalPowerCurveFitItem
from decay_curve_fit_item import DecayCurveFitItem
from jgh_power_curve_formulae import (
    critical_power_formula,
    decay_formula,
    exponential_fatigue_formula,
)
from sprint_fatigue_curve_fit_item import SprintFatigueCurveFitItem
from zwiftpower_flattened_90_day_watts_item import ZwiftPowerFlattened90dayWattsItem

# Published tau is about 50 s (k = 0.020 / s; Sundberg et al. 2017, Bundle et al. 2003). The published subjects were
# younger and fitter than the recreational adults in their fifties this model serves, who cannot hold VO2max for
# long, so tau is pinned a little lower. This is a judgement, not a published value. Bounded free-tau fits to
# all ZSUN riders were determined to be common in the range of 20 - 80 s, with a mode of 45 s
PINNED_TAU_SECONDS = 45.0
RANGE_OF_TAU_TO_EXPLORE: list[float] = [float(tau) for tau in range(20, 85, 5)]


def optimise_in_sprint_zone_for_single_rider(
    zwiftID: str,
    rider_name: str,
    watts_graph: ZwiftPowerFlattened90dayWattsItem,
    taus_to_explore: Sequence[float] = RANGE_OF_TAU_TO_EXPLORE,
) -> SprintFatigueCurveFitItem | None:
    """
    Returns the curve fit with the lowest RMSE across the range of time constants, or None if the rider's data
    cannot be fitted (too few non-zero points, or no convergence).
    """
    x_y_coords_exponential_fatigue = watts_graph.export_x_y_ordinates_for_exponential_fatigue_modelling()

    try:
        fit = do_curve_fit_with_sprint_fatigue_formula(x_y_coords_exponential_fatigue, taus_to_explore)
    except (ValueError, RuntimeError):
        return None

    return replace(fit, zwiftID=zwiftID, rider_name=rider_name)


def do_curve_fit_with_sprint_fatigue_formula(
    raw_xy_data: dict[int, float],
    taus_to_explore: Sequence[float] = RANGE_OF_TAU_TO_EXPLORE,
) -> SprintFatigueCurveFitItem:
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
        FatigueCurveFitItem: The optimum P_max (watts), P_vo2max (watts) and tau (seconds, the optimum candidate),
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

    best_fit: SprintFatigueCurveFitItem | None = None
    for tau in taus_to_explore:
        try:
            candidate_fit = _fit_exponential_fatigue_with_pinned_tau(raw_xy_data, float(tau))
        except (ValueError, RuntimeError):
            continue
        if best_fit is None or candidate_fit.rmse < best_fit.rmse:
            best_fit = candidate_fit

    if best_fit is None:
        raise RuntimeError("The exponential fatigue fit did not converge for any candidate fatigue time constant.")

    return best_fit


def _fit_exponential_fatigue_with_pinned_tau(
    raw_xy_data: dict[int, float],
    tau_seconds: float,
) -> SprintFatigueCurveFitItem:
    """
    Fit only P_max and P_vo2max of the exponential fatigue model, with tau pinned to tau_seconds.
    The data must already be free of zero durations and zero powers and hold at least 3 points.
    """
    duration_seconds: NDArray[np.float64] = np.array(list(raw_xy_data.keys()), dtype=float)
    power_watts: NDArray[np.float64] = np.array(list(raw_xy_data.values()), dtype=float)

    def pinned_tau_model(t: NDArray[np.float64], p_max: float, p_vo2max: float) -> NDArray[np.float64]:
        return exponential_fatigue_formula(t, p_max, p_vo2max, tau_seconds)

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

    predicted_power_watts: NDArray[np.float64] = exponential_fatigue_formula(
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

    return SprintFatigueCurveFitItem(
        p_max_watts=p_max_watts,
        p_vo2max_watts=p_vo2max_watts,
        tau_seconds=tau_seconds,
        r2=r2,
        rmse=rmse,
        actual_and_predicted_watts=answer,
    )


def do_curve_fit_with_critical_power_formula(
    raw_xy_data: dict[int, float],
) -> CriticalPowerCurveFitItem:
    """
    Estimate critical power parameter and corresponding work capacity parameter from duration and power data.
    Fits the nonlinear form power = cp_watts + w' / duration, which is the critical power model
    work = cp_watts * duration + w' divided through by duration. The x axis is time in seconds and the y axis is power in watts.
    cp_watts is the critical power parameter, and w' is the work capacity parameter (joules).

    Args:
        raw_xy_data_cp (dict[int, float]): Dictionary where keys are durations (seconds) and values are power (watts).

    Returns:
        CriticalPowerCurveFitItem: The values of cp_watts and w', the R-squared value, the RMSE, and the original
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
    popt, _ = curve_fit(critical_power_formula, duration_seconds, power_watts, p0=[250.0, 10_000.0])

    critical_power_parameter_watts: float = float(popt[0])
    work_capacity_parameter_joules: float = float(popt[1])

    # Use the cp_w_prime_model to calculate predicted y values based on the fitted parameters
    predicted_power_watts: NDArray[np.float64] = critical_power_formula(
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

    return CriticalPowerCurveFitItem(
        critical_power_watts=critical_power_parameter_watts,
        work_capacity_joules=work_capacity_parameter_joules,
        r2=r2,
        rmse=rmse,
        actual_and_predicted_watts=result,
    )


def do_curve_fit_with_decay_model(
    raw_xy_data: dict[int, float],
) -> DecayCurveFitItem:
    """
    Perform modeling using the power-law decay model y = coefficient / duration_seconds^exponent, where exponent is
    typically positive so that power falls as duration increases.

    Args:
        raw_xy_data_cp (dict[int, float]): Dictionary where keys are durations (seconds) and values are power (watts).

    Returns:
        DecayCurveFitItem: The values of coefficient and exponent, the R-squared value, the RMSE, and the original
        data paired with the predicted values.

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
    popt, _ = curve_fit(decay_formula, duration_seconds, power_watts)

    decay_curve_coefficient: float = float(popt[0])
    decay_curve_exponent: float = float(popt[1])

    # Calculate the predicted y values based on the fitted parameters
    predicted_power_watts: NDArray[np.float64] = decay_formula(
        duration_seconds, decay_curve_coefficient, decay_curve_exponent
    )

    # Calculate the R-squared value
    r2: float = float(r2_score(power_watts, predicted_power_watts))

    # Calculate the root mean square error (RMSE)
    rmse: float = float(np.sqrt(mean_squared_error(power_watts, predicted_power_watts)))

    # Recombine the original duration, power and predicted power values into a dictionary
    result: dict[int, tuple[float, float]] = {
        int(duration_seconds[i]): (power_watts[i], predicted_power_watts[i]) for i in range(len(duration_seconds))
    }

    return DecayCurveFitItem(
        coefficient=decay_curve_coefficient,
        exponent=decay_curve_exponent,
        r2=r2,
        rmse=rmse,
        actual_and_predicted_watts=result,
    )
