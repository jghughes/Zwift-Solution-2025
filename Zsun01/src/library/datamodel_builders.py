import copy
import math

from bundle_of_fitted_curves import BundleOfFittedCurves
from constants import DEFAULT_INTENSITY_FACTOR_FOR_ROUTES_AND_SEGMENTS
from cp_wprime_curve_item import CpWprimeCurveItem
from endurance_curve_item import EnduranceCurveItem
from jgh_formatting import (
    format_number_0dp_padded1,
    format_number_0dp_padded3,
    format_number_0dp_padded4,
    format_number_2dp,
    get_current_utc_iso8601_timestamp,
)
from jgh_formulae02 import (
    solve_for_route_duration_as_aggregate_of_segment_durations_at_max_individual_power,
)
from jgh_number import safe_divide
from jgh_string import cleanup_name_string, format_seconds_to_hh_mm_ss
from rider_compute_item import RiderComputeItem
from rider_stats_item import RiderStatsItem
from route_item import RouteItem
from sprint_curve_item import SprintCurveItem
from team_member_item import TeamMemberItem
from zwift_item import ZwiftItem
from zwiftpower_flattened_90_day_watts_item import ZwiftPowerFlattened90dayWattsItem
from zwiftracingapp_item import ZwiftRacingAppItem


def build_CurveFittingResultItem(
    zwift_id: str,
    fitted_sprint_curve: SprintCurveItem,
    fitted_cp_w_prime_curve: CpWprimeCurveItem,
    fitted_endurance_curve: EnduranceCurveItem,
) -> BundleOfFittedCurves:
    # fmt: off
    answer = BundleOfFittedCurves(
        zwift_id                = zwift_id,
        fitted_sprint_curve     = fitted_sprint_curve,
        fitted_cp_w_prime_curve = fitted_cp_w_prime_curve,
        fitted_endurance_curve  = fitted_endurance_curve,
        when_curves_fitted      = get_current_utc_iso8601_timestamp(),
    )
    # fmt: on
    return answer


def build_RiderComputeItem(
    zwiftItem: ZwiftItem,
    zraItem: ZwiftRacingAppItem | None,
    bundle: BundleOfFittedCurves,
) -> RiderComputeItem:
    """
    Constructs and returns a fully populated RiderComputeItem for a single rider.

    This is the sole place in the codebase where a RiderComputeItem is instantiated.
    zwiftItem and bundle are required -- callers must not pass None for either.
    By definition, a RiderComputeItem only exists for riders who have curve fit data.
    zraItem may be None, in which case it is replaced with a default
    empty instance so that the rest of the function can operate unconditionally.

    Args:
        zwiftItem (ZwiftItem):
            Core Zwift profile data. Required -- callers must not pass None.
        zraItem (ZwiftRacingAppItem | None):
            ZwiftRacingApp profile data. If None, a default ZwiftRacingAppItem() is used.
            Some racers will not have ZwiftRacingApp data.
        bundle (BundleOfFittedCurves):
            Curve fitting result for the rider. Required -- callers must not pass None.

    Returns:
        RiderComputeItem: A fully populated rider riderCompute item.
    """

    if zraItem is None:
        zraItem = (
            ZwiftRacingAppItem()
        )  # proceed with default values, not deemed critical. some racers will not have zwiftracingapp data

    name = zraItem.full_name or f"{zwiftItem.first_name} {zwiftItem.last_name}"

    # fmt: off
    return RiderComputeItem(
        zwift_id                           = zwiftItem.zwift_id,
        name                               = cleanup_name_string(name),
        weight_kg                          = round((zwiftItem.weight_grams or 0.0) / 1_000.0, 1),
        zwift_country_code3                = zwiftItem.country_code3,
        height_cm                          = round((zwiftItem.height_mm or 0.0) / 10.0, 0),
        gender                             = "m" if zwiftItem.is_male else "f",
        age_years                          = zwiftItem.age_years,
        age_group                          = zraItem.age_group,
        zwift_FTP_watts                    = round(zwiftItem.ftp_on_zwift, 0),
        velo_zwiftpower_zFTP_watts         = round(zraItem.zp_FTP, 0),
        zwift_racing_score                 = round(zwiftItem.competition_metrics.zwift_racing_score, 0),
        zwift_cat_open                     = zwiftItem.competition_metrics.zwift_category_open,
        zwift_cat_women                    = zwiftItem.competition_metrics.zwift_category_women,
        velo_rating_30_days                = round(zraItem.veloitem.racing_score_max30_obj.velo_rating, 0),
        velo_cat_num_30_days               = zraItem.veloitem.racing_score_max30_obj.mixed_things_obj.velo_cat_num,
        velo_cat_name_30_days              = zraItem.veloitem.racing_score_max30_obj.mixed_things_obj.velo_cat_name,
        jgh_sprint_curve_p_max_watts       = bundle.fitted_sprint_curve.p_max_watts,
        jgh_sprint_curve_p_vo2max_watts    = bundle.fitted_sprint_curve.p_aer_watts,
        jgh_sprint_curve_tau_seconds       = bundle.fitted_sprint_curve.tau_seconds,
        jgh_sprint_curve_fit_r_squared     = bundle.fitted_sprint_curve.r2,
        jgh_cp_w_prime_curve_cp_watts      = bundle.fitted_cp_w_prime_curve.critical_power_watts,
        jgh_cp_w_prime_curve_w_joules      = bundle.fitted_cp_w_prime_curve.work_capacity_joules,
        jgh_cp_w_prime_curve_fit_r_squared = bundle.fitted_cp_w_prime_curve.r2,
        jgh_endurance_curve_coefficient    = bundle.fitted_endurance_curve.coefficient,
        jgh_endurance_curve_exponent       = bundle.fitted_endurance_curve.exponent,
        jgh_endurance_curve_fit_r_squared  = bundle.fitted_endurance_curve.r2,
        sprint_curve_is_recommended        = bundle.fitted_sprint_curve.isRecommended,
        cp_w_prime_curve_is_recommended    = bundle.fitted_cp_w_prime_curve.isRecommended,
        endurance_curve_is_recommended     = bundle.fitted_endurance_curve.isRecommended,
        when_curves_fitted                 = bundle.when_curves_fitted,
    )
    # fmt: on


def build_RiderStatsItem(
    zwiftItem: ZwiftItem,
    zraItem: ZwiftRacingAppItem | None,
    computeItem: RiderComputeItem | None,
    watts_90_day_item: ZwiftPowerFlattened90dayWattsItem | None,
    team_member_item: TeamMemberItem | None,
    routeItem: RouteItem | None,
) -> RiderStatsItem:
    """
    Constructs and returns a fully populated RiderStatsItem for a single rider.

    This is the sole place in the codebase where a RiderStatsItem is instantiated.
    The optional data sources (zraItem, computeItem, watts_90_day_item,
    team_member_item and routeItem) may be passed as None; the first three are silently
    replaced with a default empty instance so that the rest of the function can
    operate unconditionally on non-None values. A None routeItem means no route statistics.

    The function performs the following steps in order:
        1. Resolves None inputs to safe defaults.
        2. Instantiates RiderStatsItem from zwiftItem, zraItem, and computeItem.
        3. Computes derived fields: zwift_zftp_wkg, zwift_cat_label, and velo_cat_label.
        4. Populates all wkg/w power fields from watts_90_day_item.

    Returns:
        RiderStatsItem: A fully populated rider statistics item.
    """

    if zraItem is None:
        zraItem = (
            ZwiftRacingAppItem()
        )  # proceed with default values, not deemed critical. many/most riders will not have zwiftracingapp data

    if computeItem is None:
        computeItem = RiderComputeItem()  # proceed with empty values, not deemed critical for rider stats. many riders will not have riderCompute items because they are not curve fitted because they lack zwiftpower90daywatts data

    if watts_90_day_item is None:
        watts_90_day_item = (
            ZwiftPowerFlattened90dayWattsItem()
        )  # proceed with default values, not deemed critical. many riders will not have zwiftpower 90-day watts data

    name = zraItem.full_name or f"{zwiftItem.first_name} {zwiftItem.last_name}"
    weight_kg = round((zwiftItem.weight_grams or 0.0) / 1_000.0, 1)

    # fmt: off
    answer = RiderStatsItem(
        zwift_id              = zwiftItem.zwift_id,
        name                  = cleanup_name_string(name),
        zwift_country_code3   = zwiftItem.country_code3,
        age                   = zwiftItem.age_years,
        height_cm             = round((zwiftItem.height_mm or 0.0) / 10.0, 0),
        weight_kg             = weight_kg,
        gender_code           = "m" if zwiftItem.is_male else "f",
        cat_open              = zwiftItem.competition_metrics.zwift_category_open,
        cat_women             = zwiftItem.competition_metrics.zwift_category_women,
        achievement_level     = int(zwiftItem.achievement_level / 100.0),
        team_names            = team_member_item.team_name if team_member_item is not None else "",
        zwift_racing_score    = round(zwiftItem.competition_metrics.zwift_racing_score, 0),
        zwift_ftp_w           = round(zwiftItem.ftp_on_zwift, 0),
        zwift_zftp_w          = round(zraItem.zp_FTP, 0),
        velo_age_group        = zraItem.age_group,
        velo_cat_num_30_days  = zraItem.veloitem.racing_score_max30_obj.mixed_things_obj.velo_cat_num,
        velo_cat_name_30_days = zraItem.veloitem.racing_score_max30_obj.mixed_things_obj.velo_cat_name,
        velo_rating_30_days   = round(zraItem.veloitem.racing_score_max30_obj.velo_rating, 0),
        wkg_60min_curvefit    = round(computeItem.get_1_hour_curvefit_wkg(), 2),
        w_60min_curvefit      = round(computeItem.get_1_hour_curvefit_watts(), 2),
        timestamp             = get_current_utc_iso8601_timestamp(),
    )
    # fmt: on

    answer.zwift_zftp_wkg = safe_divide(zraItem.zp_FTP, answer.weight_kg)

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

    answer = ZwiftPowerFlattened90dayWattsItem.populate_riderStatsItem_with_90dayWattsItem(
        answer, watts_90_day_item, weight_kg
    )
    if routeItem is None:
        return answer

    # print(f"Lead-in length={routeItem.route_lead_in_km}km")
    answer = RouteItem.populate_riderStatsItem_with_routeItem(routeItem, answer)
    # the solver mutates the segments in place, so give each rider a private copy of the shared route
    routeItem = solve_for_route_duration_as_aggregate_of_segment_durations_at_max_individual_power(
        computeItem, copy.deepcopy(routeItem), DEFAULT_INTENSITY_FACTOR_FOR_ROUTES_AND_SEGMENTS
    )
    route_time_sec = sum(segment.calculated_segment_duration_sec for segment in routeItem.route_segments)

    if not math.isfinite(route_time_sec):
        answer.route_sec = 0.0
        answer.route_hh_mm_ss = "n/a"
    else:
        answer.route_sec = round(route_time_sec, 1)
        answer.route_hh_mm_ss = format_seconds_to_hh_mm_ss(route_time_sec)

    route_watts = routeItem.route_segments[0].calculated_segment_watts if len(routeItem.route_segments) > 0 else 0.0
    route_wkg = safe_divide(route_watts, answer.weight_kg)
    route_kph = safe_divide(routeItem.route_lead_in_km + routeItem.route_length_km, route_time_sec / 3600.0)

    answer.route_watts = round(route_watts, 1)
    answer.route_wkg = round(route_wkg, 2)
    answer.route_kph = round(route_kph, 0)

    return answer
