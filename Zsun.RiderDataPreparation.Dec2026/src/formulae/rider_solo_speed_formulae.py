from cycling_physics_constants import AERO_POSITION_FACTOR_DEFAULT
from rider_compute_item import RiderComputeItem
from rider_speed_power_formulae import calculate_rider_kph_from_watts

# All of the following functions are called during parallel processing. Logging forbidden


def solve_for_speed_at_repeatable_30sec_pull_watts(rider: RiderComputeItem, slope_percent: float = 0.0) -> float:
    """
    Calculate the speed (km/h) for a rider given their 30-second pull power output (watts).
    """
    speed_kph = calculate_rider_kph_from_watts(
        rider.get_repeatable_30sec_pull_watts(),
        rider.get_effective_weight_kg(),
        rider.get_effective_height_cm(),
        slope_percent,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    return speed_kph


def solve_for_speed_at_repeatable_1_minute_pull_watts(rider: RiderComputeItem, slope_percent: float = 0.0) -> float:
    """
    Calculate the speed (km/h) for a rider given their 1-minute pull power output (watts).
    """
    speed_kph = calculate_rider_kph_from_watts(
        rider.get_repeatable_1_minute_pull_watts(),
        rider.get_effective_weight_kg(),
        rider.get_effective_height_cm(),
        slope_percent,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    return speed_kph


def solve_for_speed_at_repeatable_2_minute_pull_watts(rider: RiderComputeItem, slope_percent: float = 0.0) -> float:
    """
    Calculate the speed (km/h) for a rider given their 2-minute pull power output (watts).
    """
    speed_kph = calculate_rider_kph_from_watts(
        rider.get_repeatable_2_minute_pull_watts(),
        rider.get_effective_weight_kg(),
        rider.get_effective_height_cm(),
        slope_percent,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    return speed_kph


def solve_for_speed_at_repeatable_3_minute_pull_watts(rider: RiderComputeItem, slope_percent: float = 0.0) -> float:
    """
    Calculate the speed (km/h) for a rider given their 3-minute pull power output (watts).
    """
    speed_kph = calculate_rider_kph_from_watts(
        rider.get_repeatable_3_minute_pull_watts(),
        rider.get_effective_weight_kg(),
        rider.get_effective_height_cm(),
        slope_percent,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    return speed_kph


def solve_for_speed_at_repeatable_4_minute_pull_watts(rider: RiderComputeItem, slope_percent: float = 0.0) -> float:
    """
    Calculate the speed (km/h) for a rider given their 4-minute pull power output (watts).
    """
    speed_kph = calculate_rider_kph_from_watts(
        rider.get_repeatable_4_minute_pull_watts(),
        rider.get_effective_weight_kg(),
        rider.get_effective_height_cm(),
        slope_percent,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    return speed_kph


def solve_for_speed_at_n_second_watts(rider: RiderComputeItem, seconds: float, slope_percent: float = 0.0) -> float:
    """
    Calculate the speed (km/h) for a rider given their power output (watts)
    for a specific duration in seconds.
    """
    speed_kph = calculate_rider_kph_from_watts(
        rider.get_n_second_curvefit_watts(seconds),
        rider.get_effective_weight_kg(),
        rider.get_effective_height_cm(),
        slope_percent,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    return speed_kph


def solve_for_speed_at_one_hour_watts(rider: RiderComputeItem, slope_percent: float = 0.0) -> float:
    """
    Calculate the speed (km/h) for a rider given their one-hour power output (watts).
    """
    speed_kph = calculate_rider_kph_from_watts(
        rider.get_1_hour_curvefit_watts(),
        rider.get_effective_weight_kg(),
        rider.get_effective_height_cm(),
        slope_percent,
        AERO_POSITION_FACTOR_DEFAULT,
    )
    return speed_kph
