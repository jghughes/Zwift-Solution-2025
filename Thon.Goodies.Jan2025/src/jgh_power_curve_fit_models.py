import numpy as np
from numpy.typing import NDArray

# Project-defined range of durations (seconds) over which the critical power model is allowed to be fitted.
CP_MODEL_MIN_DURATION_SECONDS: int = 5
CP_MODEL_MAX_DURATION_SECONDS: int = 180


def critical_power_model(
    duration_seconds: NDArray[np.float64],
    critical_power_parameter_watts: float,
    work_parameter_joules: float,
) -> NDArray[np.float64]:
    """
    Two-parameter critical power model: power = CP + W' / duration.

    Algebra:
        The model starts from work rather than power. The work that can be done in a maximal effort of
        duration t is a straight line in t:

            work(t) = CP * t + W'           (joules; slope = CP in watts, intercept = W' in joules)

        Power is work divided by time, so dividing through by t gives

            power(t) = (CP * t + W') / t = CP + W' / t           (watts)

        This is a hyperbola in t: power is a straight line in 1/t, and it falls towards the horizontal
        asymptote CP as t grows. It never drops below CP. The same relationship is often written
        t = W' / (P - CP).

    How this differs from algebraic_power_law_model (power = coefficient / t^exponent):
        - algebraic_power_law_model is a power law (not strictly an exponential: an exponential would be
          coefficient * exp(-exponent * t)).
          It is a straight line on log-log axes, ln(power) = ln(coefficient) - exponent * ln(t), and it keeps
          falling towards zero as t grows. It has no floor.
        - This model has a floor, CP, and is a straight line against 1/t, not against ln(t).
        - The parameters of this model have physical units and meaning (CP in watts, W' in joules).
          In algebraic_power_law_model, the coefficient is simply the power at t = 1 s (watts * seconds^exponent) and
          the exponent is dimensionless; neither has a physiological meaning.

    Args:
        duration_seconds (NDArray[np.float64]): Duration t in seconds. All values must lie within
            CP_MODEL_MIN_DURATION_SECONDS and CP_MODEL_MAX_DURATION_SECONDS (inclusive).
        critical_power_parameter_watts (float): Critical power (CP), the power asymptote, in watts.
        work_parameter_joules (float): W' (work doable above CP), in joules (not kilojoules).

    Returns:
        NDArray[np.float64]: Predicted power in watts for each duration in duration_seconds.

    Raises:
        ValueError: If any value in duration_seconds lies outside the validity range of the model.
    """

    if np.any(duration_seconds < CP_MODEL_MIN_DURATION_SECONDS) or np.any(
        duration_seconds > CP_MODEL_MAX_DURATION_SECONDS
    ):
        raise ValueError(
            f"Jgh error message: input duration_seconds must lie between {CP_MODEL_MIN_DURATION_SECONDS} and "
            f"{CP_MODEL_MAX_DURATION_SECONDS} seconds inclusive."
        )

    result: NDArray[np.float64] = (
        critical_power_parameter_watts * duration_seconds + work_parameter_joules
    ) / duration_seconds

    return result


def algebraic_power_law_model(
    duration_seconds: NDArray[np.float64],
    graph_coefficient_parameter: float,
    graph_exponent_parameter: float,
) -> NDArray[np.float64]:
    """
    Computes a decay function using the formula: coefficient * (1 / (duration_seconds ** exponent)).

    Algebra: this is a power law, power = coefficient * t^(-exponent), not strictly an exponential decay.
    Taking logs gives a straight line, ln(power) = ln(coefficient) - exponent * ln(t). For a positive exponent
    power keeps falling towards zero as t grows; there is no floor. Contrast with critical_power_model,
    power = CP + W' / t, which levels off at CP.

    This function models an inverse power-law decay relationship between duration (seconds) and power
    output (watts). The input array `duration_seconds` must not contain values less than 1 to avoid
    invalid computations.

    Args:
        duration_seconds (NDArray[np.float64]): Duration t in seconds. All values must be >= 1.
        graph_coefficient_parameter (float): Scaling coefficient. Numerically it is the predicted power at t = 1 s.
        graph_exponent_parameter (float): Dimensionless exponent that controls the rate of decay.

    Returns:
        NDArray[np.float64]: Predicted power in watts for each duration in `duration_seconds`.

    Raises:
        ValueError: If any value in `duration_seconds` is less than 1, as this would lead to invalid computations.
    """

    if np.any(duration_seconds < 1):
        raise ValueError("Jgh error message: input duration_seconds must not contain values less than 1.")

    result: NDArray[np.float64] = graph_coefficient_parameter * (1 / (duration_seconds**graph_exponent_parameter))

    return result


def solve_algebraic_power_law_model_for_duration_seconds(
    graph_coefficient_parameter: float,
    graph_exponent_parameter: float,
    power_watts: NDArray[np.float64],
) -> NDArray[np.float64]:
    return (graph_coefficient_parameter / power_watts) ** (1 / graph_exponent_parameter)


def solve_critical_power_model_for_duration_seconds(
    critical_power_parameter_watts: float,
    work_parameter_joules: float,
    power_watts: NDArray[np.float64],
) -> NDArray[np.float64]:
    """
    Inverse of critical_power_model: the duration for which a given power can be sustained.

    Algebra:
        Start from power = CP + W' / t and solve for t:

            power - CP = W' / t
            t = W' / (power - CP)           (seconds = joules / watts)

        This is the familiar t = W' / (P - CP). It only has a meaningful answer when power > CP: at
        power = CP the duration is unbounded, and below CP the model gives a negative duration.

    Args:
        critical_power_parameter_watts (float): Critical power (CP), the power asymptote, in watts.
        work_parameter_joules (float): W' (work doable above CP), in joules (not kilojoules).
        power_watts (NDArray[np.float64]): Power in watts. All values must be greater than CP.

    Returns:
        NDArray[np.float64]: Duration in seconds for each power in power_watts.

    Raises:
        ValueError: If any power is not greater than CP, or if any resulting duration lies outside the
            validity range of critical_power_model (CP_MODEL_MIN_DURATION_SECONDS to
            CP_MODEL_MAX_DURATION_SECONDS inclusive).
    """

    if np.any(power_watts <= critical_power_parameter_watts):
        raise ValueError("Jgh error message: input power_watts must be greater than critical_power_parameter_watts.")

    result: NDArray[np.float64] = work_parameter_joules / (power_watts - critical_power_parameter_watts)

    # Tolerance so that a duration exactly on a limit is not rejected by floating-point rounding.
    tolerance = 1e-9
    if np.any(result < CP_MODEL_MIN_DURATION_SECONDS - tolerance) or np.any(
        result > CP_MODEL_MAX_DURATION_SECONDS + tolerance
    ):
        raise ValueError(
            f"Jgh error message: resulting duration must lie between {CP_MODEL_MIN_DURATION_SECONDS} and "
            f"{CP_MODEL_MAX_DURATION_SECONDS} seconds inclusive, the validity range of the critical power model."
        )

    return result
