import numpy as np
from numpy.typing import NDArray


def sprint_formula(
    duration_seconds: NDArray[np.float64],
    p_max_watts: float,
    p_vo2max_watts: float,
    tau_seconds: float,
) -> NDArray[np.float64]:
    """
    Three-parameter exponential fatigue model (shifted exponential decay to an asymptote) for sprinting:

        P(t) = (P_max - P_aer) * exp(-t / tau) + P_aer

    This is the performance-duration relationship of Bundle, Hoyt and Weyand (2003, J Appl Physiol 95:1955) and
    Sundberg, Hunter and Bundle (2017, J Appl Physiol 122:130, Eq. 2), P(t) = P_aer + (P_max - P_aer) * exp(-k * t),
    where k = 1 / tau. The published k is about 0.020 / s (tau about 50 s). The concept is that the
    fatiguable part of power (the anaerobic zone), (P - P_aer), decays exponentially with a time constant tau, to an
    asymptote at the aerobic ceiling, P_aer - which is constant. Analysis of 500 riders in ZSUN shows tau
    is common across a range of 20-80 s, with mode of 45 s.

    The model is validated in the literature for efforts of about 3 s to roughly 15 min. P_aer is not a power that
    can be sustained indefinitely, so the asymptote should not be extrapolated to much longer durations.

    References:
        Bundle MW, Hoyt RW, Weyand PG (2003), running speed rather than power.
            https://doi.org/10.1152/japplphysiol.00921.2002
            https://pubmed.ncbi.nlm.nih.gov/14555668/
        Sundberg CW, Hunter SK, Bundle MW (2017), cycling power, Eq. 2.
            https://doi.org/10.1152/japplphysiol.00468.2016
            https://pmc.ncbi.nlm.nih.gov/articles/PMC5504436/

    Symbols:
        t         Duration of the maximal effort, in seconds.
        P(t)      Predicted power, in watts.
        P_max     Maximum power: in the literature the peak power sustained for 3 s or less, in watts (the largest
                  power the model predicts; P_max > P_aer). Here it is a fitted parameter, the model value at t = 0.
        P_aer     Maximal aerobic power (parameter p_vo2max_watts; the literature calls it P_aer): in the literature the greatest power sustained for about 5 minutes while
                  eliciting VO2max, in watts. It is the upper limit of power supported primarily by aerobic
                  metabolism; efforts above it rely on a net anaerobic contribution and cannot be sustained.
                  It is the floor of the model (the limit as t grows large), but it slightly overestimates critical
                  power (CP), the true sustainable limit. Here it is a fitted parameter, so it is only as well
                  determined as the data beyond 30 s allow.
        tau       Time constant, in seconds: the time for the fatigable part of power, (P - P_aer), to fall to
                  1/e (about 36.8%) of its initial size, (P_max - P_aer). The half-life is tau * ln(2).
    """
    if np.any(duration_seconds < 1):
        raise ValueError("Jgh error message: input duration_seconds must not contain values less than 1.")

    if tau_seconds <= 0:
        tau_seconds = 15.0  # Typically the smallest amount seen in ZSUN riders
    t = np.array(duration_seconds, dtype=float)
    p_max = p_max_watts
    p_vo2max = p_vo2max_watts
    tau = tau_seconds
    answer_watts: NDArray[np.float64] = (p_max - p_vo2max) * np.exp(-t / tau) + p_vo2max
    return answer_watts


def cp_w_prime_formula(
    duration_seconds: NDArray[np.float64],
    critical_power_watts: float,
    w_prime_joules: float,
) -> NDArray[np.float64]:
    """
    Two-parameter critical power model: power = CP + W' / duration. The physiological interpretation is
    that the power at at or above CP can be sustained for a finite amount of work capacity, W'. the
    curve is asymptotic to the horizontal line at CP. CP is determined in real life in an all-out test
    for three minutes at VO2max. How long a rider can sustain power above sustainable Vo2max i.e. above CP
    is determined by how much work capacity they have, W'.

    Algebra:
        The model starts from work rather than power. The work that can be done in a maximal effort of
        duration t is a straight line in t:

            work(t) = CP * t + W'           (joules; slope = CP in watts, intercept = W' in joules)

        Power is work divided by time, so dividing through by t gives

            power(t) = (CP * t + W') / t = CP + W' / t           (watts)

        This is a hyperbola in t: power is a straight line in 1/t, and it falls towards the horizontal
        asymptote CP as t grows. It never drops below CP. The same relationship is often written
        t = W' / (P - CP).

    How this differs from endurance_formula (power = coefficient / t^exponent):
        - endurance_formula is a power law (not strictly an exponential: an exponential would be
          coefficient * exp(-exponent * t)).
          It is a straight line on log-log axes, ln(power) = ln(coefficient) - exponent * ln(t), and it keeps
          falling towards zero as t grows. It has no floor.
        - This model has a floor, CP, and is a straight line against 1/t, not against ln(t).
        - The parameters of this model have physical units and meaning (CP in watts, W' in joules).
          In endurance_formula, the coefficient is simply the power at t = 1 s (watts * seconds^exponent) and
          the exponent is dimensionless; neither has a physiological meaning.

    Args:
        duration_seconds (NDArray[np.float64]): Duration t in seconds. All values must be >= 1.
        critical_power_watts (float): Critical power (CP), the power asymptote, in watts.
        w_prime_joules (float): W' (work doable above CP), in joules (not kilojoules).

    Returns:
        NDArray[np.float64]: Predicted power in watts for each duration in duration_seconds.

    Raises:
        ValueError: If any value in duration_seconds is less than 1.
    """

    if np.any(duration_seconds < 1):
        raise ValueError("Jgh error message: input duration_seconds must not contain values less than 1.")

    answer_watts: NDArray[np.float64] = (critical_power_watts * duration_seconds + w_prime_joules) / duration_seconds

    return answer_watts


def endurance_formula(
    duration_seconds: NDArray[np.float64],
    curve_coefficient: float,
    curve_exponent: float,
) -> NDArray[np.float64]:
    """
    Computes a decay function using the formula: coefficient * (1 / (duration_seconds ** exponent)).

    Algebra: this is a power law, power = coefficient * t^(-exponent), not strictly an exponential decay.
    Taking logs gives a straight line, ln(power) = ln(coefficient) - exponent * ln(t). For a positive exponent
    power keeps falling towards zero as t grows; there is no floor. Contrast with cp_w_prime_formula,
    power = CP + W' / t, which levels off at CP.

    This function models an inverse power-law decay relationship between duration (seconds) and power
    output (watts). The input array `duration_seconds` must not contain values less than 1 to avoid
    invalid computations.

    Args:
        duration_seconds (NDArray[np.float64]): Duration t in seconds. All values must be >= 1.
        curve_coefficient (float): Scaling coefficient. Numerically it is the predicted power at t = 1 s.
        curve_exponent (float): Dimensionless exponent that controls the rate of decay.

    Returns:
        NDArray[np.float64]: Predicted power in watts for each duration in `duration_seconds`.

    Raises:
        ValueError: If any value in `duration_seconds` is less than 1, as this would lead to invalid computations.
    """

    if np.any(duration_seconds < 1):
        raise ValueError("Jgh error message: input duration_seconds must not contain values less than 1.")

    # Callers often pass integer arrays; an integer array raised to a negative integer exponent raises an error
    t = np.asarray(duration_seconds, dtype=float)
    answer_watts: NDArray[np.float64] = curve_coefficient * (1 / (t**curve_exponent))

    return answer_watts


def solve_sprint_formula_for_duration_seconds(
    p_max_watts: float,
    p_vo2max_watts: float,
    tau_seconds: float,
    specified_power_watts: NDArray[np.float64],
) -> NDArray[np.float64]:
    """
    Inverse of sprint_formula: t = -tau * ln((P - P_aer) / (P_max - P_aer)).
    Valid for P between P_aer (exclusive) and P_max (inclusive); outside that range the logarithm is
    undefined (NaN) or t is negative. If P_max == P_aer the model is degenerate and NaN is returned.
    """
    if p_max_watts == p_vo2max_watts:
        return np.full(specified_power_watts.shape, np.nan, dtype=float)

    if tau_seconds <= 0:
        tau_seconds = 15.0  # Same fallback as sprint_formula, so the two remain inverses
    duration_seconds: NDArray[np.float64] = -tau_seconds * np.log(
        (specified_power_watts - p_vo2max_watts) / (p_max_watts - p_vo2max_watts)
    )
    return duration_seconds


def solve_cp_w_prime_formula_for_duration_seconds(
    critical_power_watts: float,
    w_prime_joules: float,
    specified_power_watts: NDArray[np.float64],
) -> NDArray[np.float64]:
    """
    Inverse of cp_w_prime_formula: t = W' / (P - CP).
    Valid for P > CP; for P <= CP the duration is unbounded or undefined, so NaN is returned.
    """
    power_above_cp = specified_power_watts - critical_power_watts
    duration_seconds: NDArray[np.float64] = np.full(power_above_cp.shape, np.nan, dtype=float)
    np.divide(w_prime_joules, power_above_cp, out=duration_seconds, where=power_above_cp > 0)
    return duration_seconds


def solve_endurance_formula_for_duration_seconds(
    curve_coefficient: float,
    curve_exponent: float,
    specified_power_watts: NDArray[np.float64],
) -> NDArray[np.float64]:
    """
    Inverse of endurance_formula: t = (coefficient / P) ** (1 / exponent).
    Valid for P > 0; for P <= 0 the duration is undefined, so NaN is returned.

    Raises:
        ValueError: If curve_exponent is zero, as the model is then constant and cannot be inverted.
    """
    if curve_exponent == 0:
        raise ValueError("Jgh error message: curve_exponent must not be zero.")

    duration_seconds: NDArray[np.float64] = np.full(specified_power_watts.shape, np.nan, dtype=float)
    valid = specified_power_watts > 0
    duration_seconds[valid] = (curve_coefficient / specified_power_watts[valid]) ** (1 / curve_exponent)
    return duration_seconds
