import numpy as np
from numpy.typing import NDArray


def exponential_fatigue_model(
    duration_seconds: NDArray[np.float64],
    extrapolated_instantaneous_power_watts: float,
    asymptotic_power_watts: float,
    fatigue_time_constant_seconds: float,
) -> NDArray[np.float64]:
    """
    Three-parameter exponential fatigue model (shifted exponential decay to an asymptote):

        P(t) = (P0 - P_inf) * exp(-t / tau) + P_inf

    Symbols:
        t      Duration of the maximal effort, in seconds.
        P(t)   Predicted power, in watts.
        P0     Extrapolated instantaneous power: the fitted power at t = 0, in watts (the largest power the
               model predicts; P0 > P_inf). It is extrapolated because power cannot be measured at t = 0.
        P_inf  Asymptotic power: the limit power decays to as t grows large, in watts.
        tau    Time constant, in seconds: the time for the fatigable part of power, (P - P_inf), to fall to
               1/e (about 36.8%) of its initial size, (P0 - P_inf). The half-life is tau * ln(2).

    Considered reasonably accurate in the range of 10 - 90 seconds for elite athletes.

    use best power at 1,2,5,10,15,20,30 sec
    """
    if np.any(duration_seconds < 1):
        raise ValueError("Jgh error message: input duration_seconds must not contain values less than 1.")

    t = np.array(duration_seconds, dtype=float)
    p0 = extrapolated_instantaneous_power_watts
    p_inf = asymptotic_power_watts
    tau = fatigue_time_constant_seconds
    answer_watts: NDArray[np.float64] = (p0 - p_inf) * np.exp(-t / tau) + p_inf
    return answer_watts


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
        duration_seconds (NDArray[np.float64]): Duration t in seconds. All values must be >= 1.
        critical_power_parameter_watts (float): Critical power (CP), the power asymptote, in watts.
        work_parameter_joules (float): W' (work doable above CP), in joules (not kilojoules).

    Returns:
        NDArray[np.float64]: Predicted power in watts for each duration in duration_seconds.

    Raises:
        ValueError: If any value in duration_seconds is less than 1.
    """

    if np.any(duration_seconds < 1):
        raise ValueError("Jgh error message: input duration_seconds must not contain values less than 1.")

    answer_watts: NDArray[np.float64] = (
        critical_power_parameter_watts * duration_seconds + work_parameter_joules
    ) / duration_seconds

    return answer_watts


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

    answer_watts: NDArray[np.float64] = graph_coefficient_parameter * (1 / (duration_seconds**graph_exponent_parameter))

    return answer_watts


def solve_exponential_fatigue_model_for_duration_seconds(
    extrapolated_instantaneous_power_watts: float,
    asymptotic_power_watts: float,
    fatigue_time_constant_seconds: float,
    power_watts: NDArray[np.float64],
) -> NDArray[np.float64]:
    """
    Inverse of exponential_fatigue_model: t = -tau * ln((P - P_inf) / (P0 - P_inf)).
    Valid for P_inf < P <= P0; outside that range the logarithm is undefined (NaN) or t is negative.
    """
    duration_seconds: NDArray[np.float64] = -fatigue_time_constant_seconds * np.log(
        (power_watts - asymptotic_power_watts) / (extrapolated_instantaneous_power_watts - asymptotic_power_watts)
    )
    return duration_seconds


def solve_critical_power_model_for_duration_seconds(
    critical_power_parameter_watts: float,
    work_parameter_joules: float,
    power_watts: NDArray[np.float64],
) -> NDArray[np.float64]:
    return work_parameter_joules / (power_watts - critical_power_parameter_watts)


def solve_algebraic_power_law_model_for_duration_seconds(
    graph_coefficient_parameter: float,
    graph_exponent_parameter: float,
    power_watts: NDArray[np.float64],
) -> NDArray[np.float64]:
    return (graph_coefficient_parameter / power_watts) ** (1 / graph_exponent_parameter)
