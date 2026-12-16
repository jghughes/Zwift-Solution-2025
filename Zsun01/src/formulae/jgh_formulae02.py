from collections.abc import Callable

from constants import AERO_POSITION_FACTOR_DEFAULT
from jgh_formulae01 import calculate_rider_kph_from_watts
from jgh_list import JghList
from jgh_number import safe_divide
from rider_compute_item import RiderComputeItem
from route_item import RouteItem
from route_segment_item import RouteSegmentItem

# All of the following functions are called during parallel processing. Logging forbidden


def solve_for_speed_at_proxy_30sec_pull_watts(rider: RiderComputeItem, slope_pc: float = 0.0) -> float:
    """
    Calculate the speed (km/h) for a rider given their 30-second pull power output (watts).
    """
    speed_kph = calculate_rider_kph_from_watts(
        rider.get_proxy_30sec_pull_watts(),
        rider.weight_kg,
        rider.height_cm,
        slope_pc,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    return speed_kph


def solve_for_speed_at_proxy_1_minute_pull_watts(rider: RiderComputeItem, slope_pc: float = 0.0) -> float:
    """
    Calculate the speed (km/h) for a rider given their 1-minute pull power output (watts).
    """
    speed_kph = calculate_rider_kph_from_watts(
        rider.get_proxy_1_minute_pull_watts(),
        rider.weight_kg,
        rider.height_cm,
        slope_pc,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    return speed_kph


def solve_for_speed_at_proxy_2_minute_pull_watts(rider: RiderComputeItem, slope_pc: float = 0.0) -> float:
    """
    Calculate the speed (km/h) for a rider given their 2-minute pull power output (watts).
    """
    speed_kph = calculate_rider_kph_from_watts(
        rider.get_proxy_2_minute_pull_watts(),
        rider.weight_kg,
        rider.height_cm,
        slope_pc,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    return speed_kph


def solve_for_speed_at_proxy_3_minute_pull_watts(rider: RiderComputeItem, slope_pc: float = 0.0) -> float:
    """
    Calculate the speed (km/h) for a rider given their 3-minute pull power output (watts).
    """
    speed_kph = calculate_rider_kph_from_watts(
        rider.get_proxy_3_minute_pull_watts(),
        rider.weight_kg,
        rider.height_cm,
        slope_pc,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    return speed_kph


def solve_for_speed_at_proxy_4_minute_pull_watts(rider: RiderComputeItem, slope_pc: float = 0.0) -> float:
    """
    Calculate the speed (km/h) for a rider given their 4-minute pull power output (watts).
    """
    speed_kph = calculate_rider_kph_from_watts(
        rider.get_proxy_4_minute_pull_watts(),
        rider.weight_kg,
        rider.height_cm,
        slope_pc,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    return speed_kph


def solve_for_speed_at_n_second_watts(rider: RiderComputeItem, seconds: float, slope_pc: float = 0.0) -> float:
    """
    Calculate the speed (km/h) for a rider given their power output (watts)
    for a specific duration in seconds.
    """
    speed_kph = calculate_rider_kph_from_watts(
        rider.get_n_second_curvefit_watts(seconds),
        rider.weight_kg,
        rider.height_cm,
        slope_pc,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    return speed_kph


def solve_for_speed_at_one_hour_watts(rider: RiderComputeItem, slope_pc: float = 0.0) -> float:
    """
    Calculate the speed (km/h) for a rider given their one-hour power output (watts).
    """
    speed_kph = calculate_rider_kph_from_watts(
        rider.get_1_hour_curvefit_watts(),
        rider.weight_kg,
        rider.height_cm,
        slope_pc,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    return speed_kph


def solve_for_route_duration_at_constant_tt_power_throughout(
    rider: RiderComputeItem, routeItem: RouteItem, intensity_factor: float = 1.0
) -> RouteItem:
    """
    Time-trial model: finds the single highest constant power output the rider can just barely
    sustain over the whole route, rides every segment at that same wattage, and returns the
    mutated RouteItem. Speed (and therefore duration) varies by segment because slope varies.
    Contrast with solve_for_route_duration_as_aggregate_of_segment_durations_at_max_individual_power,
    which solves each segment independently at its own wattage.

    The route duration falls as power rises, while the power the rider can sustain
    (rider.get_n_second_curvefit_watts, scaled by intensity_factor) falls as duration rises,
    so a binary search on power converges on the crossover where the two are equal.

    Algorithm:
        0. Any distance of the route (lead-in plus length) not covered by the segments is added
           to the first 0% segment, or to a new "residual 0%" segment if none exists.
           This mutates the segment list, so pass a private copy of a shared RouteItem.
        1. Find an upper bound: step the test power up from 0 W in 20 W chunks until it exceeds
           the power the rider can sustain for the route duration it produces. A test power that
           stalls the rider on any segment (speed <= 0) is too low and is skipped.
        2. Binary search between 0 W and the upper bound until the interval is within 1 W
           (or 40 iterations). A stalled midpoint raises the lower bound.
        3. Populate the segments using the lower bound, the highest power known to be sustainable.

    Failsafe: if no upper bound is found within 300 steps (6000 W), the route is returned without
    a solution; its segments then hold whatever values the last trial simulation wrote.

    Final population:
        Each segment is populated in-place using lower_bound_watts:
            calculated_segment_watts         rounded to 1 decimal place (W)
            calculated_segment_speed_kph     rounded to 2 decimal places (kph)
            calculated_segment_duration_sec  rounded to 1 decimal place (sec)
        If the computed speed for a segment is zero or negative,
        calculated_segment_speed_kph is set to 0.0 and calculated_segment_duration_sec to inf.

    Args:
        rider (RiderComputeItem): The rider, supplying weight_kg, height_cm and the
            fitted power curve used by get_n_second_curvefit_watts.
        routeItem (RouteItem): The route, supplying route_lead_in_km, route_length_km and an ordered
            list of segments (RouteSegmentItem), each supplying segment_length_km and segment_slope_pc.
        intensity_factor (float): The factor to apply to the rider's best 90-day power
            for the duration of the route.

    Returns:
        RouteItem: The same instance, mutated. The route duration is the sum of the segment durations.
    """
    if not routeItem.route_segments:
        return routeItem

    _add_residual_distance_to_route_segments(routeItem)

    def simulate_route_duration_sec(power_watts: float) -> float:
        # Note: This mutates routeItem in-place.
        simulated_route = _calculate_route_duration_at_a_specific_power_throughout(rider, routeItem, power_watts)
        if any(segment.calculated_segment_duration_sec == float("inf") for segment in simulated_route.route_segments):
            return float("inf")  # stalled: power too low to overcome gravity on at least one segment
        return sum(segment.calculated_segment_duration_sec for segment in simulated_route.route_segments)

    max_sustainable_watts = _find_max_sustainable_watts_using_binary_search(
        rider, simulate_route_duration_sec, intensity_factor
    )

    # Failsafe: no solution found, so return the routeItem as-is.
    if max_sustainable_watts is None:
        return routeItem

    for segment in routeItem.route_segments:
        _populate_segment_at_watts(rider, segment, max_sustainable_watts)

    return routeItem


def solve_for_route_duration_as_aggregate_of_segment_durations_at_max_individual_power(
    rider: RiderComputeItem, routeItem: RouteItem, intensity_factor: float = 1.0
) -> RouteItem:
    """
    Solves every segment of the route independently, each at the highest power the rider could just
    barely sustain for that segment alone, and returns the mutated RouteItem. The route duration is
    the sum of the segment durations.

    Contrast with solve_for_route_duration_at_constant_tt_power_throughout, which
    holds one constant power across the whole route and so respects the rider's endurance over the
    full route duration. Here each segment is treated as if the rider were fresh, so the wattage
    differs from segment to segment (short, steep segments get high watts) and no limit is applied to
    total endurance. The result is therefore an optimistic lower bound on the true route duration.

    As in the constant-power solver, any distance of the route (lead-in plus length) not covered by
    the segments is first added to the first 0% segment, or to a new "residual 0%" segment.
    This mutates the segment list, so pass a private copy of a shared RouteItem.

    Each segment is populated in-place; see _solve_for_single_segment_duration_based_on_n_second_power_using_binary_search
    for the details of the per-segment solution, rounding and stall handling.

    Args:
        rider (RiderComputeItem): The rider, supplying weight_kg, height_cm and the fitted power curve.
        routeItem (RouteItem): The route, supplying route_lead_in_km, route_length_km and its segments.
        intensity_factor (float): The factor to apply to the rider's best 90-day power
            for the duration of each segment.

    Returns:
        RouteItem: The same instance, mutated.
    """
    if not routeItem.route_segments:
        return routeItem

    _add_residual_distance_to_route_segments(routeItem)

    for segment in routeItem.route_segments:
        _solve_for_single_segment_duration_based_on_n_second_power_using_binary_search(rider, segment, intensity_factor)

    return routeItem


def _solve_for_single_segment_duration_based_on_n_second_power_using_binary_search(
    rider: RiderComputeItem, segmentItem: RouteSegmentItem, intensity_factor: float = 1.0
) -> RouteSegmentItem:
    """
    Finds the highest constant power output the rider can just barely sustain over a
    single segment, populates the segment with the resulting watts, speed, and
    duration, and returns the mutated RouteSegmentItem.

    The segment duration falls as power rises, while the power the rider can sustain
    falls as duration rises, so a binary search on power converges on the crossover.

    Final population (using converged lower_bound_watts):
        calculated_segment_watts         rounded to 1 decimal place (W)
        calculated_segment_speed_kph     rounded to 2 decimal places (kph)
        calculated_segment_duration_sec  rounded to 1 decimal place (sec)
    If the computed speed is zero or negative, calculated_segment_speed_kph is set to 0.0
    and calculated_segment_duration_sec to inf. If the segment has no length, watts, speed
    and duration are all set to zero.

    Args:
        rider (RiderComputeItem): The rider, supplying weight_kg, height_cm and the
            fitted decay-curve used by get_n_second_curvefit_watts.
        segmentItem (RouteSegmentItem): The segment, supplying segment_length_km and segment_slope_pc.
        intensity_factor (float): The factor to apply to the rider's best 90-day power
            for the duration of the segment.
    """
    if segmentItem.segment_length_km <= 0:
        segmentItem.calculated_segment_watts = 0.0
        segmentItem.calculated_segment_speed_kph = 0.0
        segmentItem.calculated_segment_duration_sec = 0.0
        return segmentItem

    distance_meters = segmentItem.segment_length_km * 1000.0

    def simulate_duration_sec(power_watts: float) -> float:
        speed_kph = calculate_rider_kph_from_watts(
            power_watts,
            rider.weight_kg,
            rider.height_cm,
            segmentItem.segment_slope_pc,
            AERO_POSITION_FACTOR_DEFAULT,
        )
        if speed_kph <= 0:
            return float("inf")  # stalled: power too low to overcome gravity
        return distance_meters / (speed_kph / 3.6)

    max_sustainable_watts = _find_max_sustainable_watts_using_binary_search(
        rider, simulate_duration_sec, intensity_factor
    )

    # Failsafe: no solution found, so return the segment as-is.
    if max_sustainable_watts is None:
        return segmentItem

    _populate_segment_at_watts(rider, segmentItem, max_sustainable_watts)

    return segmentItem


def _find_max_sustainable_watts_using_binary_search(
    rider: RiderComputeItem, simulate_duration_sec: Callable[[float], float], intensity_factor: float
) -> float | None:
    """
    Finds the highest constant power the rider can just barely sustain for the duration that power
    produces, where simulate_duration_sec(power_watts) returns the duration (sec) of the effort at that
    power, or inf if the rider stalls (power too low to overcome gravity).

    The duration falls as power rises, while the power the rider can sustain
    (rider.get_n_second_curvefit_watts, scaled by intensity_factor) falls as duration rises,
    so a binary search on power converges on the crossover where the two are equal.

    Returns the lower bound, the highest power known to be sustainable (within 1 W), or None if no
    upper bound is found within 300 steps (6000 W).
    """
    # Get ready
    lower_bound_watts = 0.0
    upper_bound_watts = lower_bound_watts

    # 1. Find Safe Upper Bound for binary-search

    CHUNK_OF_WATTS_PER_ITERATION = 20.0  # arbitrary
    SUFFICIENT_ITERATIONS_TO_GUARANTEE_FINDING_A_SAFE_UPPER_BOUND = 300  # 6000 W conservative!

    for _ in range(SUFFICIENT_ITERATIONS_TO_GUARANTEE_FINDING_A_SAFE_UPPER_BOUND):
        simulated_duration_sec = simulate_duration_sec(upper_bound_watts)

        # A stalled rider means the test power is simply too low. Keep increasing watts.
        if simulated_duration_sec != float("inf"):
            best_90_day_power_for_duration = float(rider.get_n_second_curvefit_watts(simulated_duration_sec))

            # Did we push the guess power past what the rider is physically capable of for this duration?
            if upper_bound_watts > best_90_day_power_for_duration * intensity_factor:
                break

        upper_bound_watts += CHUNK_OF_WATTS_PER_ITERATION
    else:
        return None

    # 2. Do binary-search.

    REQUIRED_PRECISION_OF_WATTS = 1.0
    MAX_PERMITTED_ITERATIONS_TO_ACHIEVE_REQUIRED_PRECISION = 40  # conservative?

    binary_search_iterations = 0

    while (
        (upper_bound_watts - lower_bound_watts) > REQUIRED_PRECISION_OF_WATTS
        and binary_search_iterations < MAX_PERMITTED_ITERATIONS_TO_ACHIEVE_REQUIRED_PRECISION
    ):
        mid_point_watts = safe_divide((lower_bound_watts + upper_bound_watts), 2)
        simulated_duration_sec = simulate_duration_sec(mid_point_watts)

        if simulated_duration_sec == float("inf"):
            # Power is too low to overcome gravity. Raise the lower bound to search higher.
            lower_bound_watts = mid_point_watts
        else:
            best_90_day_power_for_duration = float(rider.get_n_second_curvefit_watts(simulated_duration_sec))
            target_power_for_duration = best_90_day_power_for_duration * intensity_factor
            if mid_point_watts > target_power_for_duration:
                upper_bound_watts = mid_point_watts
            else:
                lower_bound_watts = mid_point_watts

        binary_search_iterations += 1

    # We must return the LOWER bound, representing a power output the rider can actually achieve.
    return lower_bound_watts


def _populate_segment_at_watts(rider: RiderComputeItem, segment: RouteSegmentItem, power_watts: float) -> None:
    """
    Rides the segment at the given power and writes the rounded results into it:
        calculated_segment_watts         rounded to 1 decimal place (W)
        calculated_segment_speed_kph     rounded to 2 decimal places (kph)
        calculated_segment_duration_sec  rounded to 1 decimal place (sec)
    If the computed speed is zero or negative, speed is set to 0.0 and duration to inf.
    """
    speed_kph: float = calculate_rider_kph_from_watts(
        power_watts,
        rider.weight_kg,
        rider.height_cm,
        segment.segment_slope_pc,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    segment.calculated_segment_watts = round(power_watts, 1)
    if speed_kph <= 0:
        segment.calculated_segment_speed_kph = 0.0
        segment.calculated_segment_duration_sec = float("inf")
    else:
        duration_sec: float = (segment.segment_length_km * 1000.0) / (speed_kph / 3.6)
        segment.calculated_segment_duration_sec = round(duration_sec, 1)
        segment.calculated_segment_speed_kph = round(speed_kph, 2)


def _add_residual_distance_to_route_segments(route: RouteItem) -> None:
    """
    If the segments cover less than the route (lead-in plus length), add the residual distance to the
    first 0% slope segment, creating a 0% segment if there isn't one. Mutates the route in place.
    """
    candidate_distance_km: float = sum(segment.segment_length_km for segment in route.route_segments)
    residual_distance: float = route.route_lead_in_km + route.route_length_km - candidate_distance_km

    # tolerance avoids appending ever-smaller segments because of floating point rounding
    if residual_distance > 1e-9:
        zero_slope_segment = JghList(route.route_segments).first(lambda segment: segment.segment_slope_pc == 0.0)
        if zero_slope_segment:
            zero_slope_segment.segment_length_km += residual_distance
        else:
            route.route_segments.append(
                RouteSegmentItem(
                    segment_description="residual 0% segment",
                    segment_length_km=residual_distance,
                    segment_slope_pc=0.0,
                )
            )


def _calculate_route_duration_at_a_specific_power_throughout(
    rider: RiderComputeItem, route: RouteItem, power: float
) -> RouteItem:
    """
    Rides every segment at the same power, writing watts, speed and duration into each segment
    unrounded. If any segment stalls (speed <= 0) its duration is set to inf and the function returns
    early, leaving later segments untouched; the caller treats inf as 'power too low'.
    """
    for segment in route.route_segments:
        speed_kph: float = calculate_rider_kph_from_watts(
            power,
            rider.weight_kg,
            rider.height_cm,
            segment.segment_slope_pc,
            AERO_POSITION_FACTOR_DEFAULT,
        )

        # Guard against zero or negative speeds breaking the duration math
        if speed_kph <= 0:
            segment.calculated_segment_watts = power
            segment.calculated_segment_speed_kph = 0.0
            segment.calculated_segment_duration_sec = float("inf")
            return route  # early-out: inf duration flags this route as infeasible to the caller

        speed_meters_per_second: float = speed_kph / 3.6
        distance_meters: float = segment.segment_length_km * 1000.0

        segment_duration_sec: float = distance_meters / speed_meters_per_second

        segment.calculated_segment_watts = power
        segment.calculated_segment_speed_kph = speed_kph
        segment.calculated_segment_duration_sec = segment_duration_sec

    return route
