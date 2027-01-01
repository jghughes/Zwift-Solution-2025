import numpy as np

from cycling_physics_constants import AERO_POSITION_FACTOR_DEFAULT
from paceline_constants import POWER_CURVE_IN_PACELINE
from paceline_modeling_items import RiderContributionItem, RiderExertionItem
from rider_compute_item import RiderComputeItem
from rider_solo_speed_formulae import (
    solve_for_speed_at_one_hour_watts,
    solve_for_speed_at_repeatable_30sec_pull_watts,
)
from rider_speed_power_formulae import calculate_rider_kph_from_watts, calculate_rider_watts_from_kph
from safe_arithmetic import safe_divide

# All of these functions are called during parallel processing. Logging forbidden


def _calculate_drag_ratio_in_paceline(position_in_paceline: int) -> float:
    """
    Calculate the power factor based on the rider's position
    in the paceline. The leader's factor is 1.0. Followers in
    the paceline are based on ZwiftInsider's power matrix.
    Their factors are less than 1.0, diminishing as they are
    further back.This function guards against index out of
    range errors if POWER_CURVE_IN_PACELINE is shorter than 8.
    """
    denominator = POWER_CURVE_IN_PACELINE[0]
    max_index = len(POWER_CURVE_IN_PACELINE) - 1
    # Clamp position to valid range (1 to len(POWER_CURVE_IN_PACELINE)), else use last available value
    if 1 <= position_in_paceline <= len(POWER_CURVE_IN_PACELINE):
        numerator = POWER_CURVE_IN_PACELINE[position_in_paceline - 1]
    else:
        numerator = POWER_CURVE_IN_PACELINE[max_index]  # Use last available value
    return float(numerator / denominator)


def calculate_power_riding_in_the_paceline(
    rider: RiderComputeItem, speed: float, position: int, slope_percent: float = 0.0
) -> float:
    """
    Calculate required wattage (watts) for a rider at given speed
    (km/h), position, slope (%), weight (kg), and height (cm) in the
    paceline.
    """
    base_power = calculate_rider_watts_from_kph(
        speed,
        rider.get_effective_weight_kg(),
        rider.get_effective_height_cm(),
        slope_percent,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    power_factor = _calculate_drag_ratio_in_paceline(position)
    adjusted_power = base_power * power_factor

    return adjusted_power


def solve_for_speed_riding_in_the_paceline(
    rider: RiderComputeItem, power: float, position: int, slope_percent: float = 0.0
) -> float:
    """
    Calculate speed (km/h) for a rider at given power (watts),
    position, slope (%), weight (kg), and height (cm) in the paceline.
    """
    power_factor = _calculate_drag_ratio_in_paceline(position)
    adjusted_watts = safe_divide(power, power_factor)
    speed_kph = calculate_rider_kph_from_watts(
        adjusted_watts,
        rider.get_effective_weight_kg(),
        rider.get_effective_height_cm(),
        slope_percent,
        AERO_POSITION_FACTOR_DEFAULT,
    )

    return speed_kph


def calculate_overall_average_watts(efforts: list[RiderExertionItem]) -> float:
    """
    Calculate average wattage (watts) from a list of rider efforts with
    given wattage and duration (seconds).
    """
    if not efforts:
        return 0.0

    total_kilojoules = sum(item.kilojoules for item in efforts)
    total_duration = sum(item.duration for item in efforts)
    average_watts = safe_divide(1_000 * total_kilojoules, total_duration)
    return average_watts


def _calculate_rolling_averages(numbers: list[float], window_size: int) -> list[float]:
    """
    Calculate the rolling average of the given numbers with the specified window size.

    This function computes the rolling average for a list of numbers using a
    specified window size. The window size determines the number of consecutive
    numbers to include in each average calculation. We assume that the length of
    the input list `numbers` is small, potentially as small as three items. Given
    this assumption, the function is implemented in a straightforward manner
    without complex optimizations.

    Args:
        numbers (list[float]): The list of numbers for which the rolling average
        is to be calculated.
        window_size (int): The size of the rolling window, i.e., the number of
        consecutive numbers to include in each average calculation.

    Returns:
        list[float]: The list of rolling average numbers. Each value in the
        returned list represents the average of a subset of the input numbers,
        with the subset size determined by the window size. The length of the
        returned list will be `len(numbers) - window_size + 1`.

    Example:
        >>> numbers = [1, 2, 3, 4, 5]
        >>> window_size = 3
        >>> _calculate_rolling_averages(numbers, window_size)
        [2.0, 3.0, 4.0]

    In this example, the rolling average is calculated for a window size of 3.
    The first value in the returned list is the average of the first three numbers
    in the input list (1, 2, 3), the second value is the average of the next
    three numbers (2, 3, 4), and so on.

    Handling small input lists:
    - If the length of `numbers` is less than the `window_size`, the function will
    return an empty list.
    - The function iterates over the input list and calculates the average for
    each window of the specified size.
    """
    if not numbers or window_size <= 0:
        return []

    rolling_averages: list[float] = []
    for i in range(len(numbers) - window_size + 1):
        window = numbers[i : i + window_size]
        rolling_averages.append(sum(window) / window_size)

    return rolling_averages


def calculate_overall_normalized_watts(efforts: list[RiderExertionItem]) -> float:
    """
    Calculate normalized power (watts) for a list of efforts accounting
    for variability in power output. Creates instantaneous wattages for
    each second, applies a 5-second rolling average, raises to the fourth
    power, averages, and takes the fourth root.
    """

    if not efforts:
        return 0.0

    instantaneous_wattages: list[float] = []
    for item in efforts:
        instantaneous_wattages.extend([item.wattage] * round(item.duration))

    # Calculate rolling average power - TrainingPeaks uses a 30-second rolling average
    # Our pulls are 30, 60, and 120 seconds long, so we'll use a (arbitrary) 5-second rolling average
    rolling_avg_power: list[float] = _calculate_rolling_averages(instantaneous_wattages, 5)

    # Raise the smoothed power values to the fourth power
    rolling_avg_power_4: list[float] = [p**4 for p in rolling_avg_power]

    # Calculate the average of these values
    mean_power_4 = safe_divide(sum(rolling_avg_power_4), len(rolling_avg_power_4))

    # Take the fourth root of the average
    normalized_watts = float(mean_power_4**0.25)

    return normalized_watts


def calculate_overall_average_speed_of_paceline_kph(
    exertions: dict[RiderComputeItem, list[RiderExertionItem]],
) -> float:
    """
    Calculate average paceline speed (km/h) as total distance covered
    divided by total duration (seconds) from rider exertions.
    """
    if not exertions:
        return 0.0

    # arbitrarily get the first RiderExertionItem in the exertions dict
    efforts = next(iter(exertions.values()))

    total_distance_km = sum(safe_divide((item.speed_kph * item.duration), 3600.0) for item in efforts)
    total_duration_seconds = sum(item.duration for item in efforts)

    if total_duration_seconds == 0:
        return 0.0

    average_speed_kph = safe_divide(total_distance_km, safe_divide(total_duration_seconds, 3600.0))

    return average_speed_kph


def solve_for_safe_lower_bound_speed_to_kick_off_binary_search_algorithm_kph(
    riders: list[RiderComputeItem], slope_percent: float = 0.0
) -> float:
    return 1.0  # arbitrarily small 1 kph to ensure the binary search algorithm starts at a safe lower bound speed.


def calculate_overall_intensity_factor_of_rider_contribution(
    rider: RiderComputeItem, rider_contribution: RiderContributionItem
) -> float:
    """
    Calculate intensity factor as the ratio of normalized watts to
    one-hour power (FTP).
    """
    return safe_divide(rider_contribution.normalized_watts, rider.get_1_hour_curvefit_watts())


def solve_for_repeatable_30sec_pull_speed_for_all_riders(
    riders: list[RiderComputeItem], slope_percent: float = 0.0
) -> dict[RiderComputeItem, float]:
    speeds: dict[RiderComputeItem, float] = {}
    for rider in riders:
        speeds[rider] = solve_for_speed_at_repeatable_30sec_pull_watts(rider, slope_percent)
    return speeds


def solve_for_speed_at_one_hour_watts_for_all_riders(
    riders: list[RiderComputeItem], slope_percent: float = 0.0
) -> dict[RiderComputeItem, float]:
    speeds: dict[RiderComputeItem, float] = {}
    for rider in riders:
        speeds[rider] = solve_for_speed_at_one_hour_watts(rider, slope_percent)
    return speeds


def calculate_dispersion_of_intensity_of_effort(
    rider_contributions: dict[RiderComputeItem, RiderContributionItem],
) -> float:
    """
    Calculate the dispersion (standard deviation) of
    intensity factors among all riders who performed a pull.

    This function computes the standard deviation of
    the intensity factors for all riders whose primary pull
    duration (`position_1_duration`) is not zero. Riders with
    `position_1_duration == 0` are excluded from the calculation, as
    they did not perform a pull.Returns the standard
    deviation of intensity factors among all pullers.
    Returns 100 if there are no valid pullers or if the
    result is not finite.
    """

    array_of_rider_effort_intensity_factors: list[float] = [
        contribution.intensity_factor
        for _, contribution in rider_contributions.items()
        if contribution.position_1_duration != 0
    ]
    if not array_of_rider_effort_intensity_factors:
        return 100.0  # arbitrarily big
    std_deviation_of_intensity_factors = float(np.std(array_of_rider_effort_intensity_factors))
    if not np.isfinite(std_deviation_of_intensity_factors):
        return 100.0  # arbitrarily big

    return std_deviation_of_intensity_factors
