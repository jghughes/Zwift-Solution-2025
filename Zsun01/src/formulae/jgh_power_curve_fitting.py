import numpy as np
from numpy.typing import NDArray
from scipy.optimize import curve_fit
from sklearn.metrics import mean_squared_error, r2_score

from jgh_power_curve_fit_models import (
    algebraic_power_law_model,
    critical_power_model,
    exponential_fatigue_model,
)


def do_curve_fit_with_exponential_fatigue_model(
    raw_xy_data: dict[int, float],
) -> tuple[float, float, float, float, float, dict[int, tuple[float, float]]]:
    """
    Fit the three-parameter exponential fatigue model P(t) = (P0 - P_inf) * exp(-t / tau) + P_inf to duration and
    power data. The x axis is time in seconds and the y axis is power in watts.
    P0 is the extrapolated instantaneous power, P_inf the asymptotic power and tau the fatigue time constant.
    The model is considered reasonably accurate for durations of about 10 - 90 seconds for elite athletes; best
    powers at 1, 2, 5, 10, 15, 20 and 30 seconds are a suitable input.

    Args:
        raw_xy_data (dict[int, float]): Dictionary where keys are durations (seconds) and values are power (watts).

    Returns:
        tuple[float, float, float, float, float, dict[int, tuple[float, float]]]: The values of P0 (watts),
        P_inf (watts) and tau (seconds), the R-squared value, the RMSE, and a dictionary combining the original
        data and predicted values.

    Raises:
        ValueError: If fewer than 3 data points remain after removing zero powers and zero durations, or if a
        duration is less than 1 second.
    """
    # Keep only elements with a non-zero duration and a non-zero power
    raw_xy_data = {k: v for k, v in raw_xy_data.items() if k != 0 and v != 0}

    # Three parameters cannot be fitted to fewer than 3 points
    if len(raw_xy_data) < 3:
        raise ValueError("The input dictionary must contain at least 3 elements.")

    duration_seconds: NDArray[np.float64] = np.array(list(raw_xy_data.keys()), dtype=float)
    power_watts: NDArray[np.float64] = np.array(list(raw_xy_data.values()), dtype=float)

    # Starting guesses: P0 above the best power, P_inf below the weakest, tau about half the longest duration
    initial_guess = [
        float(np.max(power_watts)) * 1.1,
        float(np.min(power_watts)) * 0.8,
        float(np.max(duration_seconds)) / 2,
    ]

    # Bounds keep the parameters physically meaningful: powers >= 0 and tau > 0 (avoids division by zero in the model)
    popt, _ = curve_fit(
        exponential_fatigue_model,
        duration_seconds,
        power_watts,
        p0=initial_guess,
        bounds=([0.0, 0.0, 1e-3], [np.inf, np.inf, np.inf]),
        maxfev=10_000,
    )

    extrapolated_instantaneous_power_watts: float = float(popt[0])
    asymptotic_power_watts: float = float(popt[1])
    fatigue_time_constant_seconds: float = float(popt[2])

    predicted_power_watts: NDArray[np.float64] = exponential_fatigue_model(
        duration_seconds,
        extrapolated_instantaneous_power_watts,
        asymptotic_power_watts,
        fatigue_time_constant_seconds,
    )

    r2: float = float(r2_score(power_watts, predicted_power_watts))

    rmse: float = float(np.sqrt(mean_squared_error(power_watts, predicted_power_watts)))

    # Recombine the original data and predicted values into a dictionary
    result: dict[int, tuple[float, float]] = {
        int(duration_seconds[i]): (power_watts[i], predicted_power_watts[i]) for i in range(len(duration_seconds))
    }

    return (
        extrapolated_instantaneous_power_watts,
        asymptotic_power_watts,
        fatigue_time_constant_seconds,
        r2,
        rmse,
        result,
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


def do_curve_fit_with_algebraic_power_law_model(
    raw_xy_data: dict[int, float],
) -> tuple[float, float, float, float, dict[int, tuple[float, float]]]:
    """
    Perform modeling using a power-law decay model y = coefficient_ftp / duration_seconds^exponent_ftp, where exponent_ftp is
    typically positive so that power falls as duration increases.

    Args:
        raw_xy_data_cp (dict[int, float]): Dictionary where keys are durations (seconds) and values are power (watts).

    Returns:
        tuple[float, float, float, float, dict[int, tuple[float, float]]]: The values of coefficient_ftp and exponent_ftp, the R-squared value,
        the RMSE, and coefficient_ftp dictionary combining the original data and predicted values.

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

    # Perform curve fitting using the inverse model
    popt, _ = curve_fit(algebraic_power_law_model, duration_seconds, power_watts)

    algebraic_power_law_coefficient: float = float(popt[0])
    algebraic_power_law_exponent: float = float(popt[1])

    # Calculate the predicted y values based on the fitted parameters
    predicted_power_watts: NDArray[np.float64] = algebraic_power_law_model(
        duration_seconds, algebraic_power_law_coefficient, algebraic_power_law_exponent
    )

    # Calculate the R-squared value
    r2: float = float(r2_score(power_watts, predicted_power_watts))

    # Calculate the root mean square error (RMSE)
    rmse: float = float(np.sqrt(mean_squared_error(power_watts, predicted_power_watts)))

    # Recombine the original duration, power and predicted power values into a dictionary
    result: dict[int, tuple[float, float]] = {
        int(duration_seconds[i]): (power_watts[i], predicted_power_watts[i]) for i in range(len(duration_seconds))
    }

    return algebraic_power_law_coefficient, algebraic_power_law_exponent, r2, rmse, result
