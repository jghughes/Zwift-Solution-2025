"""
Cycling Physics Formulae Module
================================

Academic Background and Literature
------------------------------------
The power model implemented here is drawn from the following peer-reviewed
literature. The physics is well-established and widely accepted.

1. Martin, J.C., Milliken, D.L., Cobb, J.E., McFadden, K.L., & Coggan,
   A.R. (1998). "Validation of a Mathematical Model for Road Cycling
   Power." Journal of Applied Biomechanics, 14(3), 276-291.
   https://collections.lib.utah.edu/dl_files/b4/8e/b48ef26086091662c561e673d7bd990d77868437.pdf

   This is the foundational paper for the entire power model. It
   validates the equation:

       P = v * (F_aero + F_roll + F_gravity)
         = v * (0.5*rho*CdA*v^2 + Crr*m*g*cos(theta) + m*g*sin(theta))

   where P is power (W), v is velocity (m/s), rho is air density (kg/m^3),
   CdA is the product of drag coefficient and frontal area (m^2), Crr is
   the rolling resistance coefficient, m is total mass (kg), g is
   gravitational acceleration (m/s^2), and theta is the road gradient
   angle (radians). Martin et al. treat CdA as a single empirically
   measured quantity rather than estimating A from anthropometric data.

2. Bassett, D.R., Kyle, C.R., Passfield, L., Broker, J.P., & Burke, E.R.
   (1999). "Comparing cycling world hour records, 1967-1996: modeling
   with empirical data." Medicine & Science in Sports & Exercise,
   31(11), 1665-1676.

   Bassett et al. use a fixed frontal area of
   approximately 0.4 m^2 for a standard road-cycling position.
   Typical modern road positions are half this, highly dependent
   on rider position.

3. Padilla, S., Mujika, I., Angulo, F., & Goiriena, J.J. (2000).
   "Scientific approach to the 1-h cycling world record." Journal of
   Applied Physiology, 89(4), 1522-1527.

   Padilla et al. used fixed empirical CdA values (e.g. 0.2294 m^2 in
   the time-trial position) derived from wind-tunnel measurements rather
   than anthropometric estimation.
"""

import math
import warnings
from collections.abc import Callable

from cycling_physics_constants import (
    AERO_POSITION_FACTOR_DEFAULT,
    DEFAULT_ROAD_SLOPE_PERCENT,
    COEFFICIENT_Cd,
    COEFFICIENT_Crr,
    COEFFICIENT_g,
    COEFFICIENT_rho,
)


def calculate_rolling_resistance_and_gravity_force(total_mass_kg: float, slope_percent: float) -> tuple[float, float]:
    """
    Return rolling resistance and gravity forces from total mass (kg)
    and slope (%); returns (rolling_force_newtons, gravity_force_newtons) in N.
    """
    theta: float = math.atan(slope_percent / 100.0)
    rolling_force_newtons: float = COEFFICIENT_Crr * total_mass_kg * COEFFICIENT_g * math.cos(theta)  # always >= 0
    gravity_force_newtons: float = total_mass_kg * COEFFICIENT_g * math.sin(theta)  # <0 descent, >0 climb
    return rolling_force_newtons, gravity_force_newtons


def calculate_frontal_area(height_cm: float, aero_factor: float = AERO_POSITION_FACTOR_DEFAULT) -> float:
    """
    Estimate frontal area from rider height (cm) and
    aero factor (unitless); returns area (m^2).
    """
    answer: float = aero_factor * (0.00155 * height_cm)
    return answer


def calculate_drag_coefficient_times_frontal_area(height_cm: float, aero_factor: float) -> float:
    """
    Estimate CdA (drag coefficient times frontal area) from rider height (cm) and aero factor (unitless); returns CdA (m^2).
    """
    effective_frontal_area: float = calculate_frontal_area(height_cm, aero_factor)
    return COEFFICIENT_Cd * effective_frontal_area


def calculate_power_from_velocity(
    velocity_kph: float,
    height_cm: float,
    total_mass_kg: float,
    slope_percent: float = DEFAULT_ROAD_SLOPE_PERCENT,
    aero_factor: float = AERO_POSITION_FACTOR_DEFAULT,
) -> float:
    """
    Return required watts from speed (km/h), rider weight (kg),
    rider height (cm), and slope (%); returns watts (W).
    """
    rolling_force_newtons, gravity_force_newtons = calculate_rolling_resistance_and_gravity_force(
        total_mass_kg, slope_percent
    )

    velocity_mps: float = velocity_kph / 3.6

    drag_area_m2: float = calculate_drag_coefficient_times_frontal_area(height_cm, aero_factor)
    aero_force_newtons: float = 0.5 * COEFFICIENT_rho * drag_area_m2 * velocity_mps**2

    total_force_newtons: float = aero_force_newtons + rolling_force_newtons + gravity_force_newtons

    power_w: float = total_force_newtons * velocity_mps

    if power_w <= 0.0:
        return 0.0

    return power_w


def calculate_velocity_from_power(
    power_watts: float,
    height_cm: float,
    total_mass_kg: float,
    slope_percent: float = DEFAULT_ROAD_SLOPE_PERCENT,
    aero_factor: float = AERO_POSITION_FACTOR_DEFAULT,
) -> float:
    return solve_for_velocity_from_power_using_binary_search(
        power_watts, height_cm, total_mass_kg, slope_percent, aero_factor
    )


def solve_for_velocity_from_power_using_binary_search(
    power_watts: float,
    height_cm: float,
    total_mass_kg: float,
    slope_percent: float = DEFAULT_ROAD_SLOPE_PERCENT,
    aero_factor: float = AERO_POSITION_FACTOR_DEFAULT,
) -> float:
    """
    Solve for the steady-state cycling velocity (km/h) at which a rider
    producing a specified constant power output (W) will travel, given
    the physical and environmental parameters of the rider and road.
    Defaults to a typical time-trial position for the
    aero factor, which is not the same as the hoods position
    or the supertuck position.


    Algorithm
    ---------
    Phase 1 - Upper bound scan:
        Start at 0 kph and step upward in fixed increments until
        calculate_power_from_velocity() first exceeds power_watts.
        That step becomes the upper bound for the binary search.

    Phase 2 - Binary search:
        Bisect [lower_bound_kph, upper_bound_kph] until the interval
        width is within required_precision_of_speed_kph.

    Args:
        power_watts (float):
            Target mechanical power output in watts (W).
        aero_factor (float):
            Dimensionless aerodynamic factor.
            Defaults to a typical time-trial position.
        height_cm (float):
            Rider height in centimeters (cm).
        Crr (float):
            Dimensionless rolling resistance coefficient.
        total_mass_kg (float):
            Combined mass of rider and bicycle in kilograms (kg)..
        slope_percent (float):
            Road gradient as a % (rise / run).
            For example, 5 for a 5% climb, -5 for a 5% descent,
            0 for flat terrain.

    Returns:
        float: Steady-state velocity in kilometers per hour (km/h).

    Raises:
        ValueError: If total_mass_kg is not a positive finite number, or if the CdA
            derived from height_cm and aero_factor is not a positive finite number
            (no aerodynamic drag means power never rises with speed, so there is
            no solution), or if Phase 1 fails to find an upper bound within
            sufficient_iterations_to_guarantee_finding_a_safe_upper_bound steps.
    """

    if power_watts <= 0.0:
        return 0.0

    if not math.isfinite(total_mass_kg) or total_mass_kg <= 0.0:
        raise ValueError(
            f"solve_for_velocity_from_power_using_binary_search in cycling_physics_formulae.py cannot solve for velocity: "
            f"total_mass_kg must be a positive finite number but is {total_mass_kg}. "
            f"\nInputs:  (1) power {power_watts:.1f} W, (2) rider height_cm {height_cm}, (3) total_mass_kg {total_mass_kg}, and (4) slope {slope_percent}%."
        )

    drag_area_m2: float = calculate_drag_coefficient_times_frontal_area(height_cm, aero_factor)
    if not math.isfinite(drag_area_m2) or drag_area_m2 <= 0.0:
        raise ValueError(
            f"solve_for_velocity_from_power_using_binary_search in cycling_physics_formulae.py cannot solve for velocity: "
            f"CdA is {drag_area_m2} (from height_cm {height_cm} and aero_factor {aero_factor}) but must be positive. "
            f"With no aerodynamic drag, power never rises with speed, so no steady-state speed exists. "
            f"Check that the rider's height_cm is present and greater than zero."
            f"\nInputs:  (1) power {power_watts:.1f} W, (2) rider height_cm {height_cm}, (3) total_mass_kg {total_mass_kg}, and (4) slope {slope_percent}%."
        )

    chunk_of_kph_per_iteration = 20.0
    sufficient_iterations_to_guarantee_finding_a_safe_upper_bound = 30
    required_precision_of_speed_kph = 0.001
    max_permitted_iterations_to_achieve_required_precision = 100

    def is_too_fast(velocity_kph: float) -> bool:
        return (
            calculate_power_from_velocity(
                velocity_kph,
                height_cm=height_cm,
                total_mass_kg=total_mass_kg,
                slope_percent=slope_percent,
                aero_factor=aero_factor,
            )
            > power_watts
        )

    bounds = find_highest_value_that_is_not_too_high_using_binary_search(
        is_too_fast,
        chunk_of_kph_per_iteration,
        sufficient_iterations_to_guarantee_finding_a_safe_upper_bound,
        required_precision_of_speed_kph,
        max_permitted_iterations_to_achieve_required_precision,
    )

    if bounds is None:
        raise ValueError(
            f"solve_for_velocity_from_power_using_binary_search in cycling_physics_formulae.py failed to find an upper bound after {sufficient_iterations_to_guarantee_finding_a_safe_upper_bound} iterations. "
            f"\nInputs:  (1) power {power_watts:.1f} W, (2) rider height_cm {height_cm}, (3) total_mass_kg {total_mass_kg}, and (4) slope {slope_percent}%."
            f"\nMaximum speed scanned: {chunk_of_kph_per_iteration * sufficient_iterations_to_guarantee_finding_a_safe_upper_bound:.1f} kph."
        )

    lower_bound_kph, upper_bound_kph = bounds

    if (upper_bound_kph - lower_bound_kph) > required_precision_of_speed_kph:
        warnings.warn(
            f"solve_for_velocity_from_power_using_binary_search hit the iteration cap "
            f"({max_permitted_iterations_to_achieve_required_precision} iterations) without "
            f"achieving the required precision of {required_precision_of_speed_kph} kph. "
            f"Residual interval: {upper_bound_kph - lower_bound_kph:.5f} kph "
            f"at {power_watts:.1f} W, slope {slope_percent:.1f}%.",
            UserWarning,
            stacklevel=2,
        )

    # Return lower_bound: the highest speed provably achievable at power_watts.
    return lower_bound_kph


def find_highest_value_that_is_not_too_high_using_binary_search(
    is_too_high: Callable[[float], bool],
    scan_step: float,
    max_scan_steps: int,
    required_precision: float,
    max_bisection_iterations: int,
) -> tuple[float, float] | None:
    """
    Generic bracket-and-bisect search for the boundary of a monotonic predicate over x >= 0:
    is_too_high(x) is False for small x and True for large x.

    Phase 1 - Upper bound scan:
        Test x = scan_step, 2*scan_step, ... for up to max_scan_steps steps. The first x for which
        is_too_high is True becomes the upper bound; the last x before it (or 0) becomes the lower bound.

    Phase 2 - Binary search:
        Bisect [lower, upper] until its width is within required_precision or
        max_bisection_iterations is reached.

    Returns:
        (lower_bound, upper_bound), where lower_bound is the highest x known not to be too high,
        or None if no upper bound is found within max_scan_steps. The caller can compare the
        interval width with required_precision to detect that the iteration cap was hit.
    """
    lower_bound: float = 0.0
    upper_bound: float = 0.0

    for _ in range(max_scan_steps):
        upper_bound += scan_step
        if is_too_high(upper_bound):
            break
        lower_bound = upper_bound
    else:
        return None

    iterations: int = 0
    while (upper_bound - lower_bound) > required_precision and iterations < max_bisection_iterations:
        mid_point: float = (lower_bound + upper_bound) / 2.0
        iterations += 1
        if is_too_high(mid_point):
            upper_bound = mid_point
        else:
            lower_bound = mid_point

    return lower_bound, upper_bound
