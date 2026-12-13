import numpy as np
from numpy.typing import NDArray


def exponential_fatigue_formula(
    duration_seconds: NDArray[np.float64],
    p_max_watts: float,
    p_vo2max_watts: float,
    tau_seconds: float,
) -> NDArray[np.float64]:
    """
    Three-parameter exponential fatigue model (shifted exponential decay to an asymptote) for sprinting:

        P(t) = (P_max - P_vo2max) * exp(-t / tau) + P_vo2max

    This is the performance-duration relationship of Bundle, Hoyt and Weyand (2003, J Appl Physiol 95:1955) and
    Sundberg, Hunter and Bundle (2017, J Appl Physiol 122:130, Eq. 2), P(t) = P_aer + (P_max - P_aer) * exp(-k * t),
    where P_aer is called P_vo2max here and k = 1 / tau. The published k is about 0.020 / s (tau about 50 s).
    The concept is that the fatiguable part of power (the anaerobic zone), (P - P_vo2max), decays exponentially
    with a time constant tau, to an asymptote of the non-fatiguable part, P_vo2max - which is constant. analysis of
    500 riders in ZSUN shows tau is typically 20-80 s, with mode of 45 s.

    Symbols:
        t         Duration of the maximal effort, in seconds.
        P(t)      Predicted power, in watts.
        P_max     Maximum power: in the literature the peak power sustained for 3 s or less, in watts (the largest
                  power the model predicts; P_max > P_vo2max). Here it is a fitted parameter, the model value at t = 0.
        P_vo2max  Power at VO2max: in the literature the greatest power sustained for about 5 minutes while
                  eliciting VO2max (P_aer), in watts. It is the limit power decays to as t grows large. Here it is a
                  fitted parameter, so it is only as well determined as the data beyond 30 s allow.
        tau       Time constant, in seconds: the time for the fatigable part of power, (P - P_vo2max), to fall to
                  1/e (about 36.8%) of its initial size, (P_max - P_vo2max). The half-life is tau * ln(2).
    """
    if np.any(duration_seconds < 1):
        raise ValueError("Jgh error message: input duration_seconds must not contain values less than 1.")

    if tau_seconds <= 0:
        tau_seconds = 15  # Typically the smallest amount seen in ZSUN riders
    t = np.array(duration_seconds, dtype=float)
    p_max = p_max_watts
    p_vo2max = p_vo2max_watts
    tau = tau_seconds
    answer_watts: NDArray[np.float64] = (p_max - p_vo2max) * np.exp(-t / tau) + p_vo2max
    return answer_watts


def critical_power_formula(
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

    How this differs from decay_formula (power = coefficient / t^exponent):
        - decay_formula is a power law (not strictly an exponential: an exponential would be
          coefficient * exp(-exponent * t)).
          It is a straight line on log-log axes, ln(power) = ln(coefficient) - exponent * ln(t), and it keeps
          falling towards zero as t grows. It has no floor.
        - This model has a floor, CP, and is a straight line against 1/t, not against ln(t).
        - The parameters of this model have physical units and meaning (CP in watts, W' in joules).
          In decay_formula, the coefficient is simply the power at t = 1 s (watts * seconds^exponent) and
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


def decay_formula(
    duration_seconds: NDArray[np.float64],
    graph_coefficient_parameter: float,
    graph_exponent_parameter: float,
) -> NDArray[np.float64]:
    """
    Computes a decay function using the formula: coefficient * (1 / (duration_seconds ** exponent)).

    Algebra: this is a power law, power = coefficient * t^(-exponent), not strictly an exponential decay.
    Taking logs gives a straight line, ln(power) = ln(coefficient) - exponent * ln(t). For a positive exponent
    power keeps falling towards zero as t grows; there is no floor. Contrast with critical_power_formula,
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


def solve_exponential_fatigue_formula_for_duration_seconds(
    p_max_watts: float,
    p_vo2max_watts: float,
    tau_seconds: float,
    power_watts: NDArray[np.float64],
) -> NDArray[np.float64]:
    """
    Inverse of exponential_fatigue_formula: t = -tau * ln((P - P_vo2max) / (P_max - P_vo2max)).
    Valid for P_vo2max < P <= P_max; outside that range the logarithm is undefined (NaN) or t is negative.
    """
    duration_seconds: NDArray[np.float64] = -tau_seconds * np.log(
        (power_watts - p_vo2max_watts) / (p_max_watts - p_vo2max_watts)
    )
    return duration_seconds


def solve_critical_power_formula_for_duration_seconds(
    critical_power_parameter_watts: float,
    work_parameter_joules: float,
    power_watts: NDArray[np.float64],
) -> NDArray[np.float64]:
    return work_parameter_joules / (power_watts - critical_power_parameter_watts)


def solve_decay_model_for_duration_seconds(
    graph_coefficient_parameter: float,
    graph_exponent_parameter: float,
    power_watts: NDArray[np.float64],
) -> NDArray[np.float64]:
    return (graph_coefficient_parameter / power_watts) ** (1 / graph_exponent_parameter)
