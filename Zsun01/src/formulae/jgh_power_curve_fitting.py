import numpy as np
from numpy.typing import NDArray
from scipy.optimize import curve_fit
from sklearn.metrics import mean_squared_error, r2_score

from jgh_power_curve_fit_models import (
    critical_power_model,
    decay_model,
    exponential_fatigue_model,
)

# Published tau is about 50 s (k = 0.020 / s; Sundberg et al. 2017, Bundle et al. 2003). The published subjects were
# younger and fitter than the recreational adults in their fifties this model serves, who cannot hold VO2max for
# long, so tau is pinned a little lower. This is a judgement, not a published value. Bounded free-tau fits to
# synthetic 50+ recreational curves gave about 47 - 57 s.
PINNED_FATIGUE_TIME_CONSTANT_SECONDS = 45.0


def do_curve_fit_with_exponential_fatigue_model(
    raw_xy_data: dict[int, float],
    fatigue_time_constant_seconds: float = PINNED_FATIGUE_TIME_CONSTANT_SECONDS,
) -> tuple[float, float, float, float, float, dict[int, tuple[float, float]]]:
    """
    Fit the exponential fatigue model P(t) = (P_max - P_vo2max) * exp(-t / tau) + P_vo2max to duration and power
    data. The x axis is time in seconds and the y axis is power in watts.
    P_max is the maximum power, P_vo2max the power at VO2max and tau the fatigue time constant.

    Only P_max and P_vo2max are fitted. Tau is pinned to the given value because it is not identifiable from a
    handful of noisy best-power points, and published values are consistent between individuals. P_vo2max is only
    identifiable when the data extends to about 4 minutes, so supply best powers from about 2 s out to 240 s.
    The model is validated in the literature for about 3 s to 15 min.

    Args:
        raw_xy_data (dict[int, float]): Dictionary where keys are durations (seconds) and values are power (watts).
        fatigue_time_constant_seconds (float): The pinned fatigue time constant tau in seconds. Must be > 0.

    Returns:
        tuple[float, float, float, float, float, dict[int, tuple[float, float]]]: The values of P_max (watts),
        P_vo2max (watts) and tau (seconds, the pinned value), the R-squared value, the RMSE, and a dictionary
        combining the original data and predicted values.

    Raises:
        ValueError: If fewer than 3 data points remain after removing zero powers and zero durations, or if tau
        is not positive.
    """
    if fatigue_time_constant_seconds <= 0.0:
        raise ValueError("The fatigue time constant must be greater than zero.")

    # Keep only elements with a non-zero duration and a non-zero power
    raw_xy_data = {k: v for k, v in raw_xy_data.items() if k != 0 and v != 0}

    # Insist on at least 3 points so the fit is never exactly determined
    if len(raw_xy_data) < 3:
        raise ValueError("The input dictionary must contain at least 3 elements.")

    duration_seconds: NDArray[np.float64] = np.array(list(raw_xy_data.keys()), dtype=float)
    power_watts: NDArray[np.float64] = np.array(list(raw_xy_data.values()), dtype=float)

    def pinned_tau_model(t: NDArray[np.float64], p_max: float, p_vo2max: float) -> NDArray[np.float64]:
        return exponential_fatigue_model(t, p_max, p_vo2max, fatigue_time_constant_seconds)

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

    predicted_power_watts: NDArray[np.float64] = exponential_fatigue_model(
        duration_seconds,
        p_max_watts,
        p_vo2max_watts,
        fatigue_time_constant_seconds,
    )

    r2: float = float(r2_score(power_watts, predicted_power_watts))

    rmse: float = float(np.sqrt(mean_squared_error(power_watts, predicted_power_watts)))

    # Recombine the original data and predicted values into a dictionary
    answer: dict[int, tuple[float, float]] = {
        int(duration_seconds[i]): (power_watts[i], predicted_power_watts[i]) for i in range(len(duration_seconds))
    }

    return (
        p_max_watts,
        p_vo2max_watts,
        fatigue_time_constant_seconds,
        r2,
        rmse,
        answer,
    )


def do_curve_fit_with_critical_power_model(
    raw_xy_data: dict[int, float],
) -> tuple[float, float, float, float, dict[int, tuple[float, float]]]:
    """
    Estimate critical power parameter and corresponding work capacity parameter from duration and power data.
    Fits the nonlinear form power = cp_watts + w' / duration, which is the critical power model
    work = cp_watts * duration + w' divided through by duration. The x axis is time in seconds and the y axis is power in watts.
    cp_watts is the critical power parameter, and w' is the work capacity parameter (joules).

    Args:
        raw_xy_data_cp (dict[int, float]): Dictionary where keys are durations (seconds) and values are power (watts).

    Returns:
        tuple[float, float, float, float, dict[int, tuple[float, float]]]: The values of cp_watts and w', the R-squared value,
        the RMSE, and a dictionary combining the original data and predicted values.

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
    popt, _ = curve_fit(critical_power_model, duration_seconds, power_watts, p0=[250, 10_000])

    critical_power_parameter_watts: float = float(popt[0])
    work_capacity_parameter_joules: float = float(popt[1])

    # Use the cp_w_prime_model to calculate predicted y values based on the fitted parameters
    predicted_power_watts: NDArray[np.float64] = critical_power_model(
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

    return critical_power_parameter_watts, work_capacity_parameter_joules, r2, rmse, result


def do_curve_fit_with_decay_model(
    raw_xy_data: dict[int, float],
) -> tuple[float, float, float, float, dict[int, tuple[float, float]]]:
    """
    Perform modeling using the power-law decay model y = coefficient / duration_seconds^exponent, where exponent is
    typically positive so that power falls as duration increases.

    Args:
        raw_xy_data_cp (dict[int, float]): Dictionary where keys are durations (seconds) and values are power (watts).

    Returns:
        tuple[float, float, float, float, dict[int, tuple[float, float]]]: The values of coefficient and exponent, the R-squared value,
        the RMSE, and a dictionary combining the original data and predicted values.

    Raises:
        ValueError: If fewer than 2 data points remain after removing zero durations and zero powers.
    """
    # Remove all elements from the dict raw_xy_data_cp where either the key is zero or the value is zero
    raw_xy_data = {k: v for k, v in raw_xy_data.items() if k != 0 and v != 0}

    # Raise an error if the dict contains less than 2 elements
    if len(raw_xy_data) < 2:
        raise ValueError("The input dictionary must contain at least 2 elements.")

    # Convert keys and values of raw_xy_data_cp to NumPy arrays (intrinsically floats)
    duration_seconds: NDArray[np.float64] = np.array(list(raw_xy_data.keys()))
    power_watts: NDArray[np.float64] = np.array(list(raw_xy_data.values()))

    # Perform curve fitting using the decay model
    popt, _ = curve_fit(decay_model, duration_seconds, power_watts)

    decay_curve_coefficient: float = float(popt[0])
    decay_curve_exponent: float = float(popt[1])

    # Calculate the predicted y values based on the fitted parameters
    predicted_power_watts: NDArray[np.float64] = decay_model(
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

    return decay_curve_coefficient, decay_curve_exponent, r2, rmse, result
