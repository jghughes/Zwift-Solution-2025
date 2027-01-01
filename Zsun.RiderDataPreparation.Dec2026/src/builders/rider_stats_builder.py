import copy
import math

from cycling_physics_constants import DEFAULT_INTENSITY_FACTOR_FOR_ROUTES_AND_SEGMENTS
from number_and_time_formatting import (
    format_elapsed_seconds_for_display,
    format_number_0dp_padded1,
    format_number_0dp_padded3,
    format_number_0dp_padded4,
    format_number_2dp,
    get_current_utc_iso8601_timestamp,
)
from rider_compute_item import RiderComputeItem
from rider_solo_duration_formulae import (
    solve_for_route_duration_as_aggregate_of_segment_durations_at_max_individual_power,
)
from rider_stats_item import RiderStatsItem
from route_item import RouteItem
from safe_arithmetic import safe_divide
from team_member_item import TeamMemberItem
from zwift_rider_name_cleaning import cleanup_name_string
from zwift_rider_profile_item import ZwiftRiderProfileItem
from zwiftpower_90_day_best_watts_item import ZwiftPower90DayBestWattsItem
from zwiftracingapp_item import ZwiftRacingAppItem


def _populate_rider_stats_item_with_route_item(
    route_item: RouteItem, rider_stats_item: RiderStatsItem
) -> RiderStatsItem:
    # fmt: off
    rider_stats_item.route_name             = route_item.route_name
    rider_stats_item.route_zwift_world_name = route_item.zwift_world_name
    rider_stats_item.route_description      = route_item.route_description
    rider_stats_item.route_lead_in_km       = route_item.route_lead_in_km
    rider_stats_item.route_length_km        = route_item.route_length_km
    rider_stats_item.route_elevation_m      = route_item.route_elevation_m
    # fmt: on
    return rider_stats_item


def _populate_rider_stats_item_with_zwiftpower_90_day_best_watts_item(
    rider_stats_item: RiderStatsItem,
    zwiftpower_90_day_best_watts_item: ZwiftPower90DayBestWattsItem,
    weight_kg: float,
) -> RiderStatsItem:
    # Arbitrary cut-off to avoid division by zero or unrealistic weight values
    valid_weight = weight_kg and weight_kg > 10

    # ZwiftPower attributes (wkg)
    rider_stats_item.wkg_05sec = (
        zwiftpower_90_day_best_watts_item.best_power_5s_watts / weight_kg if valid_weight else 0.0
    )
    rider_stats_item.wkg_15sec = (
        zwiftpower_90_day_best_watts_item.best_power_15s_watts / weight_kg if valid_weight else 0.0
    )
    rider_stats_item.wkg_30sec = (
        zwiftpower_90_day_best_watts_item.best_power_30s_watts / weight_kg if valid_weight else 0.0
    )
    rider_stats_item.wkg_01min = (
        zwiftpower_90_day_best_watts_item.best_power_60s_watts / weight_kg if valid_weight else 0.0
    )
    rider_stats_item.wkg_02min = (
        zwiftpower_90_day_best_watts_item.best_power_120s_watts / weight_kg if valid_weight else 0.0
    )
    rider_stats_item.wkg_03min = (
        zwiftpower_90_day_best_watts_item.best_power_180s_watts / weight_kg if valid_weight else 0.0
    )
    rider_stats_item.wkg_05min = (
        zwiftpower_90_day_best_watts_item.best_power_300s_watts / weight_kg if valid_weight else 0.0
    )
    rider_stats_item.wkg_10min = (
        zwiftpower_90_day_best_watts_item.best_power_600s_watts / weight_kg if valid_weight else 0.0
    )
    rider_stats_item.wkg_12min = (
        zwiftpower_90_day_best_watts_item.best_power_720s_watts / weight_kg if valid_weight else 0.0
    )
    rider_stats_item.wkg_15min = (
        zwiftpower_90_day_best_watts_item.best_power_900s_watts / weight_kg if valid_weight else 0.0
    )
    rider_stats_item.wkg_20min = (
        zwiftpower_90_day_best_watts_item.best_power_1200s_watts / weight_kg if valid_weight else 0.0
    )
    rider_stats_item.wkg_30min = (
        zwiftpower_90_day_best_watts_item.best_power_1800s_watts / weight_kg if valid_weight else 0.0
    )
    rider_stats_item.wkg_40min = (
        zwiftpower_90_day_best_watts_item.best_power_2400s_watts / weight_kg if valid_weight else 0.0
    )

    # ZwiftPower attributes (w)
    rider_stats_item.w_05sec = zwiftpower_90_day_best_watts_item.best_power_5s_watts
    rider_stats_item.w_15sec = zwiftpower_90_day_best_watts_item.best_power_15s_watts
    rider_stats_item.w_30sec = zwiftpower_90_day_best_watts_item.best_power_30s_watts
    rider_stats_item.w_01min = zwiftpower_90_day_best_watts_item.best_power_60s_watts
    rider_stats_item.w_02min = zwiftpower_90_day_best_watts_item.best_power_120s_watts
    rider_stats_item.w_03min = zwiftpower_90_day_best_watts_item.best_power_180s_watts
    rider_stats_item.w_05min = zwiftpower_90_day_best_watts_item.best_power_300s_watts
    rider_stats_item.w_10min = zwiftpower_90_day_best_watts_item.best_power_600s_watts
    rider_stats_item.w_12min = zwiftpower_90_day_best_watts_item.best_power_720s_watts
    rider_stats_item.w_15min = zwiftpower_90_day_best_watts_item.best_power_900s_watts
    rider_stats_item.w_20min = zwiftpower_90_day_best_watts_item.best_power_1200s_watts
    rider_stats_item.w_30min = zwiftpower_90_day_best_watts_item.best_power_1800s_watts
    rider_stats_item.w_40min = zwiftpower_90_day_best_watts_item.best_power_2400s_watts

    return rider_stats_item


def build_rider_stats_item(
    zwift_rider_profile_item: ZwiftRiderProfileItem,
    zwift_racing_app_item: ZwiftRacingAppItem | None,
    rider_compute_item: RiderComputeItem | None,
    zwiftpower_90_day_best_watts_item: ZwiftPower90DayBestWattsItem | None,
    team_member_item: TeamMemberItem | None,
    route_item: RouteItem | None,
) -> RiderStatsItem:
    """
    Constructs and returns a fully populated RiderStatsItem for a single rider.

    This is the sole place in the codebase where a RiderStatsItem is instantiated.
    The optional data sources (zwift_racing_app_item, rider_compute_item, zwiftpower_90_day_best_watts_item,
    team_member_item and route_item) may be passed as None; the first three are silently
    replaced with a default empty instance so that the rest of the function can
    operate unconditionally on non-None values. A None route_item means no route statistics.

    The function performs the following steps in order:
        1. Resolves None inputs to safe defaults.
        2. Instantiates RiderStatsItem from zwift_rider_profile_item, zwift_racing_app_item, and rider_compute_item.
        3. Computes derived fields: zwift_zftp_wkg, zwift_cat_label, and velo_cat_label.
        4. Populates all wkg/w power fields from zwiftpower_90_day_best_watts_item.

    Returns:
        RiderStatsItem: A fully populated rider statistics item.
    """

    if zwift_racing_app_item is None:
        zwift_racing_app_item = (
            ZwiftRacingAppItem()
        )  # proceed with default values, not deemed critical. many/most riders will not have zwiftracingapp data

    if rider_compute_item is None:
        rider_compute_item = RiderComputeItem()  # proceed with empty values, not deemed critical for rider stats. many riders will not have riderCompute items because they are not curve fitted because they lack zwiftpower 90-day best watts data

    if zwiftpower_90_day_best_watts_item is None:
        zwiftpower_90_day_best_watts_item = (
            ZwiftPower90DayBestWattsItem()
        )  # proceed with default values, not deemed critical. many riders will not have zwiftpower 90-day watts data

    name = (
        zwift_racing_app_item.full_name or f"{zwift_rider_profile_item.first_name} {zwift_rider_profile_item.last_name}"
    )
    weight_kg = round((zwift_rider_profile_item.weight_grams or 0.0) / 1_000.0, 1)

    # fmt: off
    answer = RiderStatsItem(
        zwift_id              = zwift_rider_profile_item.zwift_id,
        name                  = cleanup_name_string(name),
        zwift_country_code3   = zwift_rider_profile_item.country_code3,
        age                   = zwift_rider_profile_item.age_years,
        height_cm             = round((zwift_rider_profile_item.height_mm or 0.0) / 10.0, 0),
        weight_kg             = weight_kg,
        gender_code           = "m" if zwift_rider_profile_item.is_male else "f",
        cat_open              = zwift_rider_profile_item.competition_metrics.zwift_category_open,
        cat_women             = zwift_rider_profile_item.competition_metrics.zwift_category_women,
        achievement_level     = int(zwift_rider_profile_item.achievement_level / 100.0),
        team_names            = team_member_item.team_name if team_member_item is not None else "",
        zwift_racing_score    = round(zwift_rider_profile_item.competition_metrics.zwift_racing_score, 0),
        zwift_ftp_w           = round(zwift_rider_profile_item.ftp_on_zwift, 0),
        zwift_zftp_w          = round(zwift_racing_app_item.zwiftpower_ftp_watts, 0),
        velo_age_group        = zwift_racing_app_item.age_group,
        velo_cat_num_30_days  = zwift_racing_app_item.velo_max_ratings.max_rating_30_days.velo_category.velo_cat_num,
        velo_cat_name_30_days = zwift_racing_app_item.velo_max_ratings.max_rating_30_days.velo_category.velo_cat_name,
        velo_rating_30_days   = round(zwift_racing_app_item.velo_max_ratings.max_rating_30_days.velo_rating, 0),
        wkg_60min_curvefit    = round(rider_compute_item.get_1_hour_curvefit_wkg(), 2),
        w_60min_curvefit      = round(rider_compute_item.get_1_hour_curvefit_watts(), 2),
        timestamp             = get_current_utc_iso8601_timestamp(),
    )
    # fmt: on

    answer.zwift_zftp_wkg = safe_divide(zwift_racing_app_item.zwiftpower_ftp_watts, answer.weight_kg)

    if answer.cat_open == "":
        answer.cat_open = "?"
        answer.cat_women = "?"
    if answer.cat_women == "" and answer.gender_code != "m":
        answer.cat_women = "?"

    cat_combo_text = answer.cat_open if answer.gender_code == "m" else answer.cat_open + "/" + answer.cat_women

    zftp_wkg_text = f"{format_number_2dp(round(answer.zwift_zftp_wkg, 2))}wkg"
    zwift_racing_score_text = f"{format_number_0dp_padded3(answer.zwift_racing_score)}zrs"
    answer.zwift_cat_label = f"{zftp_wkg_text} - {zwift_racing_score_text} - {cat_combo_text}"

    velo_cat_num_text = format_number_0dp_padded1(answer.velo_cat_num_30_days)
    velo_rating_text = format_number_0dp_padded4(answer.velo_rating_30_days)

    answer.velo_cat_label = (
        "# none"
        if answer.velo_rating_30_days == 0
        else f"{velo_rating_text} {answer.velo_cat_name_30_days} - {velo_cat_num_text}"
    )

    answer = _populate_rider_stats_item_with_zwiftpower_90_day_best_watts_item(
        answer, zwiftpower_90_day_best_watts_item, weight_kg
    )
    if route_item is None:
        return answer

    # print(f"Lead-in length={route_item.route_lead_in_km}km")
    answer = _populate_rider_stats_item_with_route_item(route_item, answer)
    # the solver mutates the segments in place, so give each rider a private copy of the shared route
    route_item = solve_for_route_duration_as_aggregate_of_segment_durations_at_max_individual_power(
        rider_compute_item, copy.deepcopy(route_item), DEFAULT_INTENSITY_FACTOR_FOR_ROUTES_AND_SEGMENTS
    )
    route_time_seconds = sum(segment.calculated_segment_duration_sec for segment in route_item.route_segments)

    if not math.isfinite(route_time_seconds):
        answer.route_sec = 0.0
        answer.route_time_for_display = "n/a"
    else:
        answer.route_sec = round(route_time_seconds, 1)
        answer.route_time_for_display = format_elapsed_seconds_for_display(route_time_seconds)

    route_watts = route_item.route_segments[0].calculated_segment_watts if len(route_item.route_segments) > 0 else 0.0
    route_wkg = safe_divide(route_watts, answer.weight_kg)
    route_kph = safe_divide(route_item.route_lead_in_km + route_item.route_length_km, route_time_seconds / 3600.0)

    answer.route_watts = round(route_watts, 1)
    answer.route_wkg = round(route_wkg, 2)
    answer.route_kph = round(route_kph, 0)

    return answer
