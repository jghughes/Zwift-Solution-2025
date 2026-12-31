import math
import warnings
from collections.abc import Sequence
from dataclasses import dataclass, replace

import numpy as np

from bundle_of_fitted_curves_item import BundleOfFittedCurvesItem
from cycling_physics_constants import AERO_POSITION_FACTOR_DEFAULT, DEFAULT_RIDER_HEIGHT_CM, DEFAULT_RIDER_MASS_KG
from jgh_number import safe_divide
from paceline_constants import ALLOWED_PULL_DURATIONS_SECONDS
from power_curve_fitting_constants import (
    CP_W_PRIME_TO_ENDURANCE_HANDOVER_X_ORD,
    PEAK_WATTS_CLAMP_ZONE_X_ORD,
    SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD,
)
from rider_compute_dto import RiderComputeDTO
from rider_speed_power_formulae import calculate_rider_kph_from_watts
from zwift_id_base import FrozenZwiftIdBase
from zwift_item import ZwiftItem
from zwift_rider_name_cleaning import cleanup_name_string
from zwiftpower_90_day_best_curve_fitting_formulae import cp_w_prime_formula, endurance_formula, sprint_formula
from zwiftracingapp_item import ZwiftRacingAppItem


def _round_or_zero(value: float, ndigits: int = 0) -> float:
    """Rounds value, returning 0.0 instead of raising when value is NaN or infinite."""
    if not math.isfinite(value):
        return 0.0
    return round(value, ndigits)


@dataclass(frozen=True, eq=True)  # immutable and hashable, we use this as a dictionary key everywhere
class RiderComputeItem(FrozenZwiftIdBase):
    """
    A frozen data class representing a Zwift rider.
    Can be used as a cache key or dictionary key, or in a set.
    """

    name: str = ""
    zwift_country_code3: str = ""
    weight_kg: float = 0.0
    height_cm: float = 0.0
    gender: str = ""
    age_years: float = 0.0
    age_group: str = ""
    zwift_ftp_watts: float = 0.0
    zwiftpower_ftp_watts: float = 0.0  # ZwiftPower FTP, as reported by the Zwift Racing App
    zwift_racing_score: float = 0.0
    zwift_cat_open: str = ""  # A+, A, B, C, D, E
    zwift_cat_women: str = ""  # A+, A, B, C, D, E
    velo_rating_30_days: float = 0.0
    velo_cat_num_30_days: int = 0  # Velo category 1 to 10
    velo_cat_name_30_days: str = ""  # Copper, Silver, Gold etc
    sprint_curve_p_max_watts: float = 0.0
    sprint_curve_p_vo2max_watts: float = 0.0
    sprint_curve_tau_seconds: float = 0.0
    sprint_curve_fit_r_squared: float = 0.0
    cp_w_prime_curve_critical_power_watts: float = 0.0  # CP in watts
    cp_w_prime_curve_w_prime_joules: float = 0.0  # W' in joules (not kilojoules)
    cp_w_prime_curve_fit_r_squared: float = 0.0
    endurance_curve_coefficient: float = 0.0
    endurance_curve_exponent: float = 0.0
    endurance_curve_fit_r_squared: float = 0.0
    paceline_repeat_entry_index: int = 0  # Distinguishes repeat entries of the same rider filling more than one slot in a team time trial paceline. 0 for a rider's first entry
    sprint_curve_is_recommended: bool = False
    cp_w_prime_curve_is_recommended: bool = False
    endurance_curve_is_recommended: bool = False
    when_curves_fitted: str = (
        ""  # Timestamp indicating when the models were fitted, must be ISO 8601 format YYYY-MM-DDTHH:mm:ss.sssZ
    )

    @staticmethod
    def with_paceline_repeat_entry_indexes_assigned_to_repeated_riders(
        riders: list["RiderComputeItem"],
    ) -> list["RiderComputeItem"]:
        """
        Returns the riders in the same order, with each repeat of a rider given a distinct paceline_repeat_entry_index
        (1, 2, ...) and a display name suffix, e.g. 'tony_chang (2)'. A rider's first entry is
        returned unchanged. This makes each repeat a distinct dictionary key.
        """
        entries_seen_per_zwift_id: dict[str, int] = {}
        answer: list[RiderComputeItem] = []
        for rider in riders:
            paceline_repeat_entry_index = entries_seen_per_zwift_id.get(rider.zwift_id, 0)
            entries_seen_per_zwift_id[rider.zwift_id] = paceline_repeat_entry_index + 1
            if paceline_repeat_entry_index == 0:
                answer.append(rider)
            else:
                answer.append(
                    replace(
                        rider,
                        paceline_repeat_entry_index=paceline_repeat_entry_index,
                        name=f"{rider.name} ({paceline_repeat_entry_index + 1})",
                    )
                )
        return answer

    @staticmethod
    def to_dataTransferObject(item: "RiderComputeItem | None") -> RiderComputeDTO:
        if item is None:
            return RiderComputeDTO()
        # fmt: off
        return RiderComputeDTO(
            zwift_id                           = item.zwift_id,
            rider_name                         = item.name,
            zwift_country_code3                = item.zwift_country_code3,
            zwift_weight_kg                    = item.weight_kg,
            zwift_height_cm                    = item.height_cm,
            zwift_gender                       = item.gender,
            zwift_age_years                    = item.age_years,
            velo_age_group                     = item.age_group,
            zwift_ftp_watts                    = item.zwift_ftp_watts,
            zwiftpower_ftp_watts               = item.zwiftpower_ftp_watts,
            curvefit_60_min_watts                 = _round_or_zero(item.get_1_hour_curvefit_watts()),
            curvefit_60_min_km_on_0_percent_slope = _round_or_zero(item.get_1_hour_distance_km_on_slope(0.0), 1),
            curvefit_60_min_km_on_2_percent_slope = _round_or_zero(item.get_1_hour_distance_km_on_slope(2.0), 1),
            curvefit_60_min_km_on_4_percent_slope = _round_or_zero(item.get_1_hour_distance_km_on_slope(4.0), 1),
            curvefit_60_min_km_on_8_percent_slope = _round_or_zero(item.get_1_hour_distance_km_on_slope(8.0), 1),
            zwift_racing_score                 = item.zwift_racing_score,
            zwift_cat_open                     = item.zwift_cat_open,
            zwift_cat_women                    = item.zwift_cat_women,
            velo_rating_30_days                = item.velo_rating_30_days,
            velo_cat_num_30_days               = item.velo_cat_num_30_days,
            velo_cat_name_30_days              = item.velo_cat_name_30_days,
            sprint_curve_p_max_watts           = item.sprint_curve_p_max_watts,
            sprint_curve_p_vo2max_watts    = item.sprint_curve_p_vo2max_watts,
            sprint_curve_tau_seconds       = item.sprint_curve_tau_seconds,
            sprint_curve_fit_r_squared     = item.sprint_curve_fit_r_squared,
            cp_w_prime_curve_critical_power_watts = item.cp_w_prime_curve_critical_power_watts,
            cp_w_prime_curve_w_prime_joules       = item.cp_w_prime_curve_w_prime_joules,
            cp_w_prime_curve_fit_r_squared        = item.cp_w_prime_curve_fit_r_squared,
            endurance_curve_coefficient    = item.endurance_curve_coefficient,
            endurance_curve_exponent       = item.endurance_curve_exponent,
            endurance_curve_fit_r_squared  = item.endurance_curve_fit_r_squared,
            paceline_repeat_entry_index        = item.paceline_repeat_entry_index,
            sprint_curve_is_recommended        = item.sprint_curve_is_recommended,
            cp_w_prime_curve_is_recommended    = item.cp_w_prime_curve_is_recommended,
            endurance_curve_is_recommended     = item.endurance_curve_is_recommended,
            when_curves_fitted                 = item.when_curves_fitted,
        )
        # fmt: on

    @staticmethod
    def to_dataTransferObjects(items: Sequence["RiderComputeItem | None"] | None) -> list[RiderComputeDTO]:
        if items is None:
            return []
        return [RiderComputeItem.to_dataTransferObject(item) for item in items if item is not None]

    @staticmethod
    def from_dataTransferObject(dto: RiderComputeDTO | None) -> "RiderComputeItem":
        if dto is None:
            return RiderComputeItem()
        # fmt: off
        return RiderComputeItem(
            zwift_id                           = dto.zwift_id or "",
            name                               = dto.rider_name or "",
            zwift_country_code3                = dto.zwift_country_code3 or "",
            weight_kg                          = dto.zwift_weight_kg or 0.0,
            height_cm                          = dto.zwift_height_cm or 0.0,
            gender                             = dto.zwift_gender or "",
            age_years                          = dto.zwift_age_years or 0.0,
            age_group                          = dto.velo_age_group or "",
            zwift_ftp_watts                    = dto.zwift_ftp_watts or 0.0,
            zwiftpower_ftp_watts               = dto.zwiftpower_ftp_watts or 0.0,
            zwift_racing_score                 = dto.zwift_racing_score or 0.0,
            zwift_cat_open                     = dto.zwift_cat_open or "",
            zwift_cat_women                    = dto.zwift_cat_women or "",
            velo_rating_30_days                = dto.velo_rating_30_days or 0.0,
            velo_cat_num_30_days               = dto.velo_cat_num_30_days or 0,
            velo_cat_name_30_days              = dto.velo_cat_name_30_days or "",
            sprint_curve_p_max_watts           = dto.sprint_curve_p_max_watts or 0.0,
            sprint_curve_p_vo2max_watts         = dto.sprint_curve_p_vo2max_watts or 0.0,
            sprint_curve_tau_seconds            = dto.sprint_curve_tau_seconds or 0.0,
            sprint_curve_fit_r_squared          = dto.sprint_curve_fit_r_squared or 0.0,
            cp_w_prime_curve_critical_power_watts = dto.cp_w_prime_curve_critical_power_watts or 0.0,
            cp_w_prime_curve_w_prime_joules     = dto.cp_w_prime_curve_w_prime_joules or 0.0,
            cp_w_prime_curve_fit_r_squared      = dto.cp_w_prime_curve_fit_r_squared or 0.0,
            endurance_curve_coefficient         = dto.endurance_curve_coefficient or 0.0,
            endurance_curve_exponent            = dto.endurance_curve_exponent or 0.0,
            endurance_curve_fit_r_squared       = dto.endurance_curve_fit_r_squared or 0.0,
            paceline_repeat_entry_index         = dto.paceline_repeat_entry_index or 0,
            sprint_curve_is_recommended         = dto.sprint_curve_is_recommended or False,
            cp_w_prime_curve_is_recommended     = dto.cp_w_prime_curve_is_recommended or False,
            endurance_curve_is_recommended      = dto.endurance_curve_is_recommended or False,
            when_curves_fitted                  = dto.when_curves_fitted or "",
        )
        # fmt: on

    @staticmethod
    def from_dataTransferObjects(dtos: Sequence[RiderComputeDTO | None] | None) -> list["RiderComputeItem"]:
        if dtos is None:
            return []
        return [RiderComputeItem.from_dataTransferObject(dto) for dto in dtos if dto is not None]

    def get_sprint_watts(self, seconds: float) -> float:
        return float(
            sprint_formula(
                np.array([seconds]),
                self.sprint_curve_p_max_watts,
                self.sprint_curve_p_vo2max_watts,
                self.sprint_curve_tau_seconds,
            )[0]
        )

    def get_cp_w_prime_watts(self, seconds: float) -> float:
        return float(
            cp_w_prime_formula(
                np.array([seconds]), self.cp_w_prime_curve_critical_power_watts, self.cp_w_prime_curve_w_prime_joules
            )[0]
        )

    def get_endurance_watts(self, seconds: float) -> float:
        return float(
            endurance_formula(np.array([seconds]), self.endurance_curve_coefficient, self.endurance_curve_exponent)[0]
        )

    def get_delta_watts_at_sprint_to_cp_w_prime_boundary(self) -> float:
        answer = self.get_sprint_watts(SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD) - self.get_cp_w_prime_watts(
            SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD
        )
        return answer if math.isfinite(answer) else 0.0

    def get_delta_watts_at_cp_w_prime_to_endurance_boundary(self) -> float:
        answer = self.get_cp_w_prime_watts(CP_W_PRIME_TO_ENDURANCE_HANDOVER_X_ORD) - self.get_endurance_watts(
            CP_W_PRIME_TO_ENDURANCE_HANDOVER_X_ORD
        )
        return answer if math.isfinite(answer) else 0.0

    def get_n_second_curvefit_watts(self, seconds: float) -> float:
        """Curve-fitted watts for the duration; 0.0 if the duration is not positive or the fit yields a non-finite value."""

        if seconds <= 0:
            return 0.0

        seconds = max(seconds, PEAK_WATTS_CLAMP_ZONE_X_ORD)

        if seconds <= SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD and self.sprint_curve_is_recommended:
            answer = self.get_sprint_watts(seconds)
        elif (
            seconds > SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD
            and seconds <= CP_W_PRIME_TO_ENDURANCE_HANDOVER_X_ORD
            and self.cp_w_prime_curve_is_recommended
        ):
            answer = min(self.get_cp_w_prime_watts(seconds), self.get_sprint_watts(SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD))
        elif seconds > CP_W_PRIME_TO_ENDURANCE_HANDOVER_X_ORD and self.endurance_curve_is_recommended:
            answer = min(self.get_endurance_watts(seconds), self.get_cp_w_prime_watts(seconds))
        else:
            # default and fallback to CP/W' curve if no other curve is recommended
            answer = self.get_cp_w_prime_watts(seconds)

        return answer if math.isfinite(answer) else 0.0

    def get_repeatable_pull_watts(self, seconds: float) -> float:
        """
        The watts the rider can repeat on every pull of the given duration in a rotating paceline.
        A pull is far shorter than a rider's all-out effort of that length because the rider must recover in the
        paceline and then pull again, so each pull duration is mapped to the rider's curve-fitted watts for a
        longer duration (for example a 30 second pull uses the 3.5 minute watts).
        """

        if seconds not in ALLOWED_PULL_DURATIONS_SECONDS:
            raise ValueError(
                f"Error calculating repeatable_pull_watts: Invalid value. {seconds} seconds is not one of the permissable values {ALLOWED_PULL_DURATIONS_SECONDS} seconds."
            )
        if seconds == 0:
            permissable_watts = 0.0  # a rider who takes no pull
        elif seconds == 30:
            permissable_watts = self.get_repeatable_30sec_pull_watts()
        elif seconds == 60:
            permissable_watts = self.get_repeatable_1_minute_pull_watts()
        elif seconds == 120:
            permissable_watts = self.get_repeatable_2_minute_pull_watts()
        elif seconds == 180:
            permissable_watts = self.get_repeatable_3_minute_pull_watts()
        elif seconds == 240:
            permissable_watts = self.get_repeatable_4_minute_pull_watts()
        else:
            raise ValueError(
                f"Error calculating repeatable_pull_watts: no repeatable watts are defined for {seconds} seconds. "
                "Add a branch here when adding a value to ALLOWED_PULL_DURATIONS_SECONDS."
            )

        return permissable_watts

    def get_repeatable_30sec_pull_watts(self) -> float:
        # apply 3.5 minute watts
        curvefit_duration_seconds = 210
        return self.get_n_second_curvefit_watts(curvefit_duration_seconds)

    def get_repeatable_1_minute_pull_watts(self) -> float:
        # apply 5 minute watts
        curvefit_duration_seconds = 300
        return self.get_n_second_curvefit_watts(curvefit_duration_seconds)

    def get_repeatable_2_minute_pull_watts(self) -> float:
        # apply 12 minute watts
        curvefit_duration_seconds = 720
        return self.get_n_second_curvefit_watts(curvefit_duration_seconds)

    def get_repeatable_3_minute_pull_watts(self) -> float:
        # apply 15 minute watts
        curvefit_duration_seconds = 900
        return self.get_n_second_curvefit_watts(curvefit_duration_seconds)

    def get_repeatable_4_minute_pull_watts(self) -> float:
        # apply 18 minute watts
        curvefit_duration_seconds = 1_080
        return self.get_n_second_curvefit_watts(curvefit_duration_seconds)

    def get_1_hour_curvefit_watts(self) -> float:
        curvefit_duration_seconds = 3_600
        return self.get_n_second_curvefit_watts(curvefit_duration_seconds)

    def get_watts_per_kg(self, wattage: float) -> float:
        return safe_divide(wattage, self.get_effective_weight_kg())

    def get_zwiftpower_ftp_wkg(self) -> float:
        return safe_divide(self.zwiftpower_ftp_watts, self.get_effective_weight_kg())

    def get_repeatable_1_minute_pull_wkg(self) -> float:
        return safe_divide(self.get_repeatable_1_minute_pull_watts(), self.get_effective_weight_kg())

    def get_1_hour_curvefit_wkg(self) -> float:
        return safe_divide(self.get_1_hour_curvefit_watts(), self.get_effective_weight_kg())

    def get_repeatable_30sec_pull_kph(self, slope_percent: float) -> float:
        # apply 3.5 minute watts
        return self._kph_from_watts_or_zero(
            self.get_repeatable_30sec_pull_watts(), slope_percent, "get_repeatable_30sec_pull_kph"
        )

    def get_repeatable_1_minute_pull_kph(self, slope_percent: float) -> float:
        # apply 5 minute watts
        return self._kph_from_watts_or_zero(
            self.get_repeatable_1_minute_pull_watts(), slope_percent, "get_repeatable_1_minute_pull_kph"
        )

    def get_1_hour_distance_km_on_slope(self, slope_percent: float) -> float:
        return self._kph_from_watts_or_zero(
            self.get_1_hour_curvefit_watts(), slope_percent, "get_1_hour_distance_km_on_slope"
        )

    def get_effective_weight_kg(self) -> float:
        """The rider's weight, or DEFAULT_RIDER_MASS_KG when the weight is missing (not positive or not finite)."""
        if math.isfinite(self.weight_kg) and self.weight_kg > 0:
            return self.weight_kg
        return DEFAULT_RIDER_MASS_KG

    def get_effective_height_cm(self) -> float:
        """The rider's height, or DEFAULT_RIDER_HEIGHT_CM when the height is missing (not positive or not finite)."""
        if math.isfinite(self.height_cm) and self.height_cm > 0:
            return self.height_cm
        return DEFAULT_RIDER_HEIGHT_CM

    def _kph_from_watts_or_zero(self, watts: float, slope_percent: float, caller_name: str) -> float:
        """Speed in km/h for the given watts, or 0.0 (with a warning) if the physics solver cannot produce one."""
        try:
            kph = calculate_rider_kph_from_watts(
                watts,
                self.get_effective_weight_kg(),
                self.get_effective_height_cm(),
                slope_percent,
                AERO_POSITION_FACTOR_DEFAULT,
            )
        except (RuntimeError, ValueError) as e:
            warnings.warn(
                f"Error computing {caller_name} for rider {self.zwift_id} {self.name}: calculate_rider_kph_from_watts failed: {e}. defaulting to 0.0",
                stacklevel=3,
            )
            return 0.0
        return kph if math.isfinite(kph) else 0.0


def build_rider_compute_item(
    zwift_item: ZwiftItem,
    zwift_racing_app_item: ZwiftRacingAppItem | None,
    bundle: BundleOfFittedCurvesItem,
) -> RiderComputeItem:
    """
    Constructs and returns a fully populated RiderComputeItem for a single rider.

    This is the sole place in the codebase where a RiderComputeItem is instantiated.
    zwift_item and bundle are required -- callers must not pass None for either.
    By definition, a RiderComputeItem only exists for riders who have curve fit data.
    zwift_racing_app_item may be None, in which case it is replaced with a default
    empty instance so that the rest of the function can operate unconditionally.

    Args:
        zwift_item (ZwiftItem):
            Core Zwift profile data. Required -- callers must not pass None.
        zwift_racing_app_item (ZwiftRacingAppItem | None):
            ZwiftRacingApp profile data. If None, a default ZwiftRacingAppItem() is used.
            Some racers will not have ZwiftRacingApp data.
        bundle (BundleOfFittedCurvesItem):
            Curve fitting result for the rider. Required -- callers must not pass None.

    Returns:
        RiderComputeItem: A fully populated RiderComputeItem for the rider.
    """

    if zwift_racing_app_item is None:
        zwift_racing_app_item = (
            ZwiftRacingAppItem()
        )  # proceed with default values, not deemed critical. some racers will not have zwiftracingapp data

    name = zwift_racing_app_item.full_name or f"{zwift_item.first_name} {zwift_item.last_name}"

    # fmt: off
    return RiderComputeItem(
        zwift_id                           = zwift_item.zwift_id,
        name                               = cleanup_name_string(name),
        weight_kg                          = round((zwift_item.weight_grams or 0.0) / 1_000.0, 1),
        zwift_country_code3                = zwift_item.country_code3,
        height_cm                          = round((zwift_item.height_mm or 0.0) / 10.0, 0),
        gender                             = "m" if zwift_item.is_male else "f",
        age_years                          = zwift_item.age_years,
        age_group                          = zwift_racing_app_item.age_group,
        zwift_ftp_watts                    = round(zwift_item.ftp_on_zwift, 0),
        zwiftpower_ftp_watts               = round(zwift_racing_app_item.zwiftpower_ftp_watts, 0),
        zwift_racing_score                 = round(zwift_item.competition_metrics.zwift_racing_score, 0),
        zwift_cat_open                     = zwift_item.competition_metrics.zwift_category_open,
        zwift_cat_women                    = zwift_item.competition_metrics.zwift_category_women,
        velo_rating_30_days                = round(zwift_racing_app_item.velo_max_ratings.max_rating_30_days.velo_rating, 0),
        velo_cat_num_30_days               = zwift_racing_app_item.velo_max_ratings.max_rating_30_days.velo_category.velo_cat_num,
        velo_cat_name_30_days              = zwift_racing_app_item.velo_max_ratings.max_rating_30_days.velo_category.velo_cat_name,
        sprint_curve_p_max_watts           = bundle.fitted_sprint_curve.p_max_watts,
        sprint_curve_p_vo2max_watts    = bundle.fitted_sprint_curve.p_vo2max_watts,
        sprint_curve_tau_seconds       = bundle.fitted_sprint_curve.tau_seconds,
        sprint_curve_fit_r_squared     = bundle.fitted_sprint_curve.r2,
        cp_w_prime_curve_critical_power_watts = bundle.fitted_cp_w_prime_curve.critical_power_watts,
        cp_w_prime_curve_w_prime_joules       = bundle.fitted_cp_w_prime_curve.w_prime_joules,
        cp_w_prime_curve_fit_r_squared        = bundle.fitted_cp_w_prime_curve.r2,
        endurance_curve_coefficient    = bundle.fitted_endurance_curve.coefficient,
        endurance_curve_exponent       = bundle.fitted_endurance_curve.exponent,
        endurance_curve_fit_r_squared  = bundle.fitted_endurance_curve.r2,
        sprint_curve_is_recommended        = bundle.fitted_sprint_curve.is_recommended,
        cp_w_prime_curve_is_recommended    = bundle.fitted_cp_w_prime_curve.is_recommended,
        endurance_curve_is_recommended     = bundle.fitted_endurance_curve.is_recommended,
        when_curves_fitted                 = bundle.when_curves_fitted,
    )
    # fmt: on
