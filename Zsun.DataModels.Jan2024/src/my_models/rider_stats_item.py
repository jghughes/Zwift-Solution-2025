import copy
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING

from constants import DEFAULT_INTENSITY_FACTOR_FOR_ROUTES_AND_SEGMENTS
from jgh_formatting import (
    format_number_0dp_padded1,
    format_number_0dp_padded3,
    format_number_0dp_padded4,
    format_number_2dp,
    get_current_utc_iso8601_timestamp,
)
from jgh_number import safe_divide
from jgh_string import cleanup_name_string, format_seconds_to_hh_mm_ss
from rider_compute_item import RiderComputeItem
from rider_stats_dto import RiderStatsDTO
from team_member_item import TeamMemberItem

# from jgh_formulae00 import calculate_frontal_area
from zwift_id_base import ZwiftIdBase
from zwift_item import ZwiftItem
from zwiftracingapp_item import ZwiftRacingAppItem

if TYPE_CHECKING:
    from route_item import RouteItem
    from zwiftpower_flattened_90_day_watts_item import ZwiftPowerFlattened90dayWattsItem


@dataclass
class RiderStatsItem(ZwiftIdBase):
    name: str = ""
    zwift_country_code3: str = ""
    age: float = 0.0
    height_cm: float = 0.0
    weight_kg: float = 0.0
    gender_code: str = ""
    cat_open: str = ""
    cat_women: str = ""
    team_names: str = ""
    achievement_level: int = 0
    zwift_racing_score: float = 0.0
    zwift_ftp_w: float = 0.0
    zwift_zftp_w: float = 0.0
    zwift_zftp_wkg: float = 0.0
    zwift_cat_label: str = ""
    velo_age_group: str = ""
    velo_cat_num_30_days: int = 0
    velo_cat_name_30_days: str = ""
    velo_rating_30_days: float = 0.0
    velo_cat_label: str = ""
    wkg_05sec: float = 0.0
    wkg_15sec: float = 0.0
    wkg_30sec: float = 0.0
    wkg_01min: float = 0.0
    wkg_02min: float = 0.0
    wkg_03min: float = 0.0
    wkg_05min: float = 0.0
    wkg_10min: float = 0.0
    wkg_12min: float = 0.0
    wkg_15min: float = 0.0
    wkg_20min: float = 0.0
    wkg_30min: float = 0.0
    wkg_40min: float = 0.0
    wkg_60min_curvefit: float = 0.0
    w_05sec: float = 0.0
    w_15sec: float = 0.0
    w_30sec: float = 0.0
    w_01min: float = 0.0
    w_02min: float = 0.0
    w_03min: float = 0.0
    w_05min: float = 0.0
    w_10min: float = 0.0
    w_12min: float = 0.0
    w_15min: float = 0.0
    w_20min: float = 0.0
    w_30min: float = 0.0
    w_40min: float = 0.0
    w_60min_curvefit: float = 0.0
    route_name: str = ""
    route_zwift_world_name: str = ""
    route_description: str = ""
    route_lead_in_km: float = 0.0
    route_length_km: float = 0.0
    route_elevation_m: float = 0.0
    route_intensity_factor_limit: float = 0.0
    route_sec: float = 0.0
    route_hh_mm_ss: str = ""
    route_watts: float = 0.0
    route_wkg: float = 0.0
    route_kph: float = 0.0
    timestamp: str = (
        ""  # Timestamp indicating when the models were fitted, must be ISO 8601 format YYYY-MM-DDTHH:mm:ss.sssZ
    )

    @staticmethod
    def to_dataTransferObject(item: "RiderStatsItem | None") -> RiderStatsDTO:
        if item is None:
            return RiderStatsDTO()
        # fmt: off
        return RiderStatsDTO(
            zwift_id                     = item.zwift_id,
            full_name                    = item.name,
            zwift_country_code3          = item.zwift_country_code3,
            age_years                    = item.age,
            height_cm                    = item.height_cm,
            weight_kg                    = item.weight_kg,
            gender_code                  = item.gender_code,
            cat_open                     = item.cat_open,
            cat_women                    = item.cat_women,
            level                        = item.achievement_level,
            team_names                   = item.team_names,
            zwift_racing_score           = item.zwift_racing_score,
            zwift_ftp_w                  = round(item.zwift_ftp_w),
            zwift_zftp_w                 = round(item.zwift_zftp_w),
            zwift_zftp_wkg               = round(item.zwift_zftp_wkg, 2),
            zwift_cat_label              = item.zwift_cat_label,
            velo_age_group               = item.velo_age_group,
            velo_cat_num_30_days         = item.velo_cat_num_30_days,
            velo_cat_name_30_days        = item.velo_cat_name_30_days,
            velo_rating_30_days          = item.velo_rating_30_days,
            velo_cat_label               = item.velo_cat_label,
            wkg_05sec                    = round(item.wkg_05sec, 2),
            wkg_15sec                    = round(item.wkg_15sec, 2),
            wkg_30sec                    = round(item.wkg_30sec, 2),
            wkg_01min                    = round(item.wkg_01min, 2),
            wkg_02min                    = round(item.wkg_02min, 2),
            wkg_03min                    = round(item.wkg_03min, 2),
            wkg_05min                    = round(item.wkg_05min, 2),
            wkg_10min                    = round(item.wkg_10min, 2),
            wkg_12min                    = round(item.wkg_12min, 2),
            wkg_15min                    = round(item.wkg_15min, 2),
            wkg_20min                    = round(item.wkg_20min, 2),
            wkg_30min                    = round(item.wkg_30min, 2),
            wkg_40min                    = round(item.wkg_40min, 2),
            wkg_60min_curvefit           = round(item.wkg_60min_curvefit, 2),
            w_05sec                      = round(item.w_05sec),
            w_15sec                      = round(item.w_15sec),
            w_30sec                      = round(item.w_30sec),
            w_01min                      = round(item.w_01min),
            w_02min                      = round(item.w_02min),
            w_03min                      = round(item.w_03min),
            w_05min                      = round(item.w_05min),
            w_10min                      = round(item.w_10min),
            w_12min                      = round(item.w_12min),
            w_15min                      = round(item.w_15min),
            w_20min                      = round(item.w_20min),
            w_30min                      = round(item.w_30min),
            w_40min                      = round(item.w_40min),
            w_60min_curvefit             = round(item.w_60min_curvefit),
            route_name                   = item.route_name,
            route_zwift_world_name       = item.route_zwift_world_name,
            route_description            = item.route_description,
            route_lead_in_km             = item.route_lead_in_km,
            route_length_km              = item.route_length_km,
            route_elevation_m            = item.route_elevation_m,
            route_intensity_factor_limit = item.route_intensity_factor_limit,
            route_sec                    = item.route_sec,
            route_hh_mm_ss               = item.route_hh_mm_ss,
            route_watts                  = item.route_watts,
            route_wkg                    = item.route_wkg,
            route_kph                    = item.route_kph,
            timestamp                    = item.timestamp,
        )
        # fmt: on

    @staticmethod
    def to_dataTransferObjects(items: Sequence["RiderStatsItem | None"] | None) -> list[RiderStatsDTO]:
        if items is None:
            return []
        return [RiderStatsItem.to_dataTransferObject(item) for item in items if item is not None]

    @staticmethod
    def from_dataTransferObject(dto: RiderStatsDTO | None) -> "RiderStatsItem":
        if dto is None:
            return RiderStatsItem()
        item = RiderStatsItem()
        # fmt: off
        item.zwift_id                     = dto.zwift_id
        item.name                         = dto.full_name
        item.zwift_country_code3          = dto.zwift_country_code3
        item.age                          = dto.age_years
        item.height_cm                    = dto.height_cm
        item.weight_kg                    = dto.weight_kg
        item.gender_code                  = dto.gender_code
        item.cat_open                     = dto.cat_open
        item.cat_women                    = dto.cat_women
        item.achievement_level            = dto.level
        item.team_names                   = dto.team_names
        item.zwift_racing_score           = dto.zwift_racing_score
        item.zwift_ftp_w                  = dto.zwift_ftp_w
        item.zwift_zftp_w                 = dto.zwift_zftp_w
        item.zwift_zftp_wkg               = dto.zwift_zftp_wkg
        item.zwift_cat_label              = dto.zwift_cat_label
        item.velo_age_group               = dto.velo_age_group
        item.velo_cat_num_30_days         = dto.velo_cat_num_30_days
        item.velo_cat_name_30_days        = dto.velo_cat_name_30_days
        item.velo_rating_30_days          = dto.velo_rating_30_days
        item.velo_cat_label               = dto.velo_cat_label
        item.wkg_05sec                    = dto.wkg_05sec
        item.wkg_15sec                    = dto.wkg_15sec
        item.wkg_30sec                    = dto.wkg_30sec
        item.wkg_01min                    = dto.wkg_01min
        item.wkg_02min                    = dto.wkg_02min
        item.wkg_03min                    = dto.wkg_03min
        item.wkg_05min                    = dto.wkg_05min
        item.wkg_10min                    = dto.wkg_10min
        item.wkg_12min                    = dto.wkg_12min
        item.wkg_15min                    = dto.wkg_15min
        item.wkg_20min                    = dto.wkg_20min
        item.wkg_30min                    = dto.wkg_30min
        item.wkg_40min                    = dto.wkg_40min
        item.wkg_60min_curvefit           = dto.wkg_60min_curvefit
        item.w_05sec                      = dto.w_05sec
        item.w_15sec                      = dto.w_15sec
        item.w_30sec                      = dto.w_30sec
        item.w_01min                      = dto.w_01min
        item.w_02min                      = dto.w_02min
        item.w_03min                      = dto.w_03min
        item.w_05min                      = dto.w_05min
        item.w_10min                      = dto.w_10min
        item.w_12min                      = dto.w_12min
        item.w_15min                      = dto.w_15min
        item.w_20min                      = dto.w_20min
        item.w_30min                      = dto.w_30min
        item.w_40min                      = dto.w_40min
        item.w_60min_curvefit             = dto.w_60min_curvefit
        item.route_name                   = dto.route_name
        item.route_zwift_world_name       = dto.route_zwift_world_name
        item.route_description            = dto.route_description
        item.route_lead_in_km             = dto.route_lead_in_km
        item.route_length_km              = dto.route_length_km
        item.route_elevation_m            = dto.route_elevation_m
        item.route_intensity_factor_limit = dto.route_intensity_factor_limit
        item.route_sec                    = dto.route_sec
        item.route_hh_mm_ss               = dto.route_hh_mm_ss
        item.route_watts                  = dto.route_watts
        item.route_wkg                    = dto.route_wkg
        item.route_kph                    = dto.route_kph
        item.timestamp                    = dto.timestamp
        # fmt: on
        return item

    @staticmethod
    def from_dataTransferObjects(dtos: Sequence[RiderStatsDTO | None] | None) -> list["RiderStatsItem"]:
        if dtos is None:
            return []
        return [RiderStatsItem.from_dataTransferObject(dto) for dto in dtos if dto is not None]


def build_RiderStatsItem(
    zwiftItem: ZwiftItem,
    zraItem: ZwiftRacingAppItem | None,
    computeItem: RiderComputeItem | None,
    watts_90_day_item: "ZwiftPowerFlattened90dayWattsItem | None",
    team_member_item: TeamMemberItem | None,
    routeItem: "RouteItem | None",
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

    # imported here because these modules import RiderStatsItem at module level (circular import)
    from jgh_formulae02 import (
        solve_for_route_duration_as_aggregate_of_segment_durations_at_max_individual_power,
    )
    from route_item import RouteItem
    from zwiftpower_flattened_90_day_watts_item import ZwiftPowerFlattened90dayWattsItem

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
