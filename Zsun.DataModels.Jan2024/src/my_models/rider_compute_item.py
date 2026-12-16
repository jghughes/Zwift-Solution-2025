import math
import warnings
from collections.abc import Sequence
from dataclasses import dataclass, replace

import numpy as np

from constants import AERO_POSITION_FACTOR_DEFAULT, PULL_DURATION_OPTIONS_SEC
from jgh_formulae01 import calculate_rider_kph_from_watts
from jgh_number import safe_divide
from jgh_power_curve_formulae import critical_power_formula, endurance_decay_formula, sprint_fatigue_formula
from rider_compute_dto import RiderComputeDTO
from zwift_id_base import FrozenZwiftIdBase

DEFAULT_RIDER_MASS_KG = 80.0
MIN_ZONE_SECONDS = 5.0
SPRINT_UPPER_LIMIT_SECONDS = 30.0
CP_WPRIME_UPPER_LIMIT_SECONDS = 900.0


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
    zwift_FTP_watts: float = 0.0
    velo_zwiftpower_zFTP_watts: float = 0.0
    zwift_racing_score: float = 0.0
    zwift_cat_open: str = ""  # A+, A, B, C, D, E
    zwift_cat_women: str = ""  # A+, A, B, C, D, E
    velo_rating_30_days: float = 0.0
    velo_cat_num_30_days: int = 0  # Velo category 1 to 10
    velo_cat_name_30_days: str = ""  # Copper, Silver, Gold etc
    jgh_sprint_curve_p_max_watts: float = 0.0
    jgh_sprint_curve_p_vo2max_watts: float = 0.0
    jgh_sprint_curve_tau_seconds: float = 0.0
    jgh_sprint_curve_fit_r_squared: float = 0.0
    jgh_cp_w_prime_curve_cp_watts: float = 0.0  # CP in watts
    jgh_cp_w_prime_curve_w_joules: float = 0.0  # W' in joules (not kilojoules)
    jgh_cp_w_prime_curve_fit_r_squared: float = 0.0
    jgh_decay_curve_coefficient: float = 0.0
    jgh_decay_curve_exponent: float = 0.0
    jgh_decay_curve_fit_r_squared: float = 0.0
    jgh_when_curves_fitted: str = (
        ""  # Timestamp indicating when the models were fitted, must be ISO 8601 format YYYY-MM-DDTHH:mm:ss.sssZ
    )
    slot: int = 0  # Distinguishes repeat entries of the same rider filling more than one slot in a paceline. 0 for a rider's first entry

    @staticmethod
    def with_slots_assigned_to_repeated_riders(riders: list["RiderComputeItem"]) -> list["RiderComputeItem"]:
        """
        Returns the riders in the same order, with each repeat of a rider given a distinct slot
        (1, 2, ...) and a display name suffix, e.g. 'tony_chang (2)'. A rider's first entry is
        returned unchanged. This makes each repeat a distinct dictionary key.
        """
        entries_seen_per_zwift_id: dict[str, int] = {}
        answer: list[RiderComputeItem] = []
        for rider in riders:
            slot = entries_seen_per_zwift_id.get(rider.zwift_id, 0)
            entries_seen_per_zwift_id[rider.zwift_id] = slot + 1
            if slot == 0:
                answer.append(rider)
            else:
                answer.append(replace(rider, slot=slot, name=f"{rider.name} ({slot + 1})"))
        return answer

    @staticmethod
    def to_dataTransferObject(item: "RiderComputeItem | None") -> RiderComputeDTO:
        if item is None:
            return RiderComputeDTO()
        return RiderComputeDTO(
            zwift_id=item.zwift_id,
            name_racingapp=item.name,
            zwift_country_code3=item.zwift_country_code3,
            zwift_weight_kg=item.weight_kg,
            zwift_height_cm=item.height_cm,
            zwift_gender=item.gender,
            zwift_age_years=item.age_years,
            velo_age_group=item.age_group,
            zwift_FTP_watts=item.zwift_FTP_watts,
            velo_zwiftpower_zFTP_watts=item.velo_zwiftpower_zFTP_watts,
            jgh_60_min_watts=_round_or_zero(item.get_1_hour_curvefit_watts()),
            jgh_60_min_km_0pc_slope=_round_or_zero(item.get_1_hour_distance_km_on_slope(0.0), 1),
            jgh_60_min_km_2pc_slope=_round_or_zero(item.get_1_hour_distance_km_on_slope(2.0), 1),
            jgh_60_min_km_4pc_slope=_round_or_zero(item.get_1_hour_distance_km_on_slope(4.0), 1),
            jgh_60_min_km_8pc_slope=_round_or_zero(item.get_1_hour_distance_km_on_slope(8.0), 1),
            zwift_racing_score=item.zwift_racing_score,
            zwift_cat_open=item.zwift_cat_open,
            zwift_cat_women=item.zwift_cat_women,
            velo_rating_30_days=item.velo_rating_30_days,
            velo_cat_num_30_days=item.velo_cat_num_30_days,
            velo_cat_name_30_days=item.velo_cat_name_30_days,
            jgh_sprint_curve_p_max_watts=item.jgh_sprint_curve_p_max_watts,
            jgh_sprint_curve_p_vo2max_watts=item.jgh_sprint_curve_p_vo2max_watts,
            jgh_sprint_curve_tau_seconds=item.jgh_sprint_curve_tau_seconds,
            jgh_sprint_curve_fit_r_squared=item.jgh_sprint_curve_fit_r_squared,
            jgh_cp_w_prime_curve_cp_watts=item.jgh_cp_w_prime_curve_cp_watts,
            jgh_cp_w_prime_curve_w_joules=item.jgh_cp_w_prime_curve_w_joules,
            jgh_cp_w_prime_curve_fit_r_squared=item.jgh_cp_w_prime_curve_fit_r_squared,
            jgh_decay_curve_coefficient=item.jgh_decay_curve_coefficient,
            jgh_decay_curve_exponent=item.jgh_decay_curve_exponent,
            jgh_decay_curve_fit_r_squared=item.jgh_decay_curve_fit_r_squared,
            jgh_when_curves_fitted=item.jgh_when_curves_fitted,
        )

    @staticmethod
    def to_dataTransferObjects(items: Sequence["RiderComputeItem | None"] | None) -> list[RiderComputeDTO]:
        if items is None:
            return []
        return [RiderComputeItem.to_dataTransferObject(item) for item in items if item is not None]

    @staticmethod
    def from_dataTransferObject(dto: RiderComputeDTO | None) -> "RiderComputeItem":
        if dto is None:
            return RiderComputeItem()
        return RiderComputeItem(
            zwift_id=dto.zwift_id or "",
            name=dto.name_racingapp or "",
            zwift_country_code3=dto.zwift_country_code3 or "",
            weight_kg=dto.zwift_weight_kg or 0.0,
            height_cm=dto.zwift_height_cm or 0.0,
            gender=dto.zwift_gender or "",
            age_years=dto.zwift_age_years or 0.0,
            age_group=dto.velo_age_group or "",
            zwift_FTP_watts=dto.zwift_FTP_watts or 0.0,
            velo_zwiftpower_zFTP_watts=dto.velo_zwiftpower_zFTP_watts or 0.0,
            zwift_racing_score=dto.zwift_racing_score or 0.0,
            zwift_cat_open=dto.zwift_cat_open or "",
            zwift_cat_women=dto.zwift_cat_women or "",
            velo_rating_30_days=dto.velo_rating_30_days or 0.0,
            velo_cat_num_30_days=dto.velo_cat_num_30_days or 0,
            velo_cat_name_30_days=dto.velo_cat_name_30_days or "",
            jgh_sprint_curve_p_max_watts=dto.jgh_sprint_curve_p_max_watts or 0.0,
            jgh_sprint_curve_p_vo2max_watts=dto.jgh_sprint_curve_p_vo2max_watts or 0.0,
            jgh_sprint_curve_tau_seconds=dto.jgh_sprint_curve_tau_seconds or 0.0,
            jgh_sprint_curve_fit_r_squared=dto.jgh_sprint_curve_fit_r_squared or 0.0,
            jgh_cp_w_prime_curve_cp_watts=dto.jgh_cp_w_prime_curve_cp_watts or 0.0,
            jgh_cp_w_prime_curve_w_joules=dto.jgh_cp_w_prime_curve_w_joules or 0.0,
            jgh_cp_w_prime_curve_fit_r_squared=dto.jgh_cp_w_prime_curve_fit_r_squared or 0.0,
            jgh_decay_curve_coefficient=dto.jgh_decay_curve_coefficient or 0.0,
            jgh_decay_curve_exponent=dto.jgh_decay_curve_exponent or 0.0,
            jgh_decay_curve_fit_r_squared=dto.jgh_decay_curve_fit_r_squared or 0.0,
            jgh_when_curves_fitted=dto.jgh_when_curves_fitted or "",
        )

    @staticmethod
    def from_dataTransferObjects(dtos: Sequence[RiderComputeDTO | None] | None) -> list["RiderComputeItem"]:
        if dtos is None:
            return []
        return [RiderComputeItem.from_dataTransferObject(dto) for dto in dtos if dto is not None]

    def get_velo_zwiftpower_zFTP_wkg(self) -> float:
        if self.weight_kg == 0:
            return safe_divide(self.velo_zwiftpower_zFTP_watts, DEFAULT_RIDER_MASS_KG)  # arbitrary default 80kg
        return safe_divide(self.velo_zwiftpower_zFTP_watts, self.weight_kg)

    def get_proxy_1_minute_wkg(self) -> float:
        if self.weight_kg == 0:
            return safe_divide(self.get_proxy_1_minute_pull_watts(), DEFAULT_RIDER_MASS_KG)  # arbitrary default 80kg
        return safe_divide(self.get_proxy_1_minute_pull_watts(), self.weight_kg)

    def get_proxy_pull_watts(self, seconds: float) -> float:

        if seconds not in PULL_DURATION_OPTIONS_SEC:
            raise ValueError(
                f"Error calculating proxy_pull_watts: Invalid value. {seconds} seconds is not one of the permissable values {PULL_DURATION_OPTIONS_SEC} seconds."
            )
        if seconds == 30:
            permissable_watts = self.get_proxy_30sec_pull_watts()
        elif seconds == 60:
            permissable_watts = self.get_proxy_1_minute_pull_watts()
        elif seconds == 120:
            permissable_watts = self.get_proxy_2_minute_pull_watts()
        elif seconds == 180:
            permissable_watts = self.get_proxy_3_minute_pull_watts()
        elif seconds == 240:
            permissable_watts = self.get_proxy_4_minute_pull_watts()
        else:
            permissable_watts = (
                self.get_1_hour_curvefit_watts()
            )  # belt and braces. we should never get here because of the check above

        return permissable_watts

    def get_proxy_30sec_pull_watts(self) -> float:
        # apply 3.5 minute watts
        proxy_sec = 210
        answer = self.get_n_second_curvefit_watts(proxy_sec)
        return float(answer)

    def get_proxy_1_minute_pull_watts(self) -> float:
        # apply 5 minute watts
        proxy_sec = 300
        answer = self.get_n_second_curvefit_watts(proxy_sec)
        return float(answer)

    def get_proxy_2_minute_pull_watts(self) -> float:
        # # apply 12 minute watts
        proxy_sec = 720
        answer = self.get_n_second_curvefit_watts(proxy_sec)
        return float(answer)

    def get_proxy_3_minute_pull_watts(self) -> float:
        # apply 15 minute watts
        proxy_sec = 900
        answer = self.get_n_second_curvefit_watts(proxy_sec)
        return float(answer)

    def get_proxy_4_minute_pull_watts(self) -> float:
        # apply 18 minute watts
        proxy_sec = 1_080
        answer = self.get_n_second_curvefit_watts(proxy_sec)
        return float(answer)

    def get_1_hour_curvefit_watts(self) -> float:
        proxy_sec = 3_600
        answer = self.get_n_second_curvefit_watts(proxy_sec)
        return float(answer)

    def get_1_hour_curvefit_wkg(self) -> float:
        if self.weight_kg == 0:
            return safe_divide(self.get_1_hour_curvefit_watts(), DEFAULT_RIDER_MASS_KG)
        return safe_divide(self.get_1_hour_curvefit_watts(), self.weight_kg)

    def get_proxy_30sec_pull_kph(self, slope_pc: float) -> float:
        # apply 3.5 minute watts
        watts = self.get_proxy_30sec_pull_watts()
        try:
            kph = calculate_rider_kph_from_watts(
                watts, self.weight_kg, self.height_cm, slope_pc, AERO_POSITION_FACTOR_DEFAULT
            )
        except RuntimeError as e:
            warnings.warn(
                f"Error computing get_proxy_30sec_pull_kph for rider {self.zwift_id} {self.name}: calculate_rider_kph_from_watts failed to converge: {e}. defaulting to 0.0",
                stacklevel=2,
            )
            kph = 0.0
        return kph

    def get_proxy_1_minute_pull_kph(self, slope_pc: float) -> float:
        # apply 5 minute watts
        watts = self.get_proxy_1_minute_pull_watts()
        try:
            kph = calculate_rider_kph_from_watts(
                watts, self.weight_kg, self.height_cm, slope_pc, AERO_POSITION_FACTOR_DEFAULT
            )
        except RuntimeError as e:
            warnings.warn(
                f"Error computing get_proxy_1_minute_pull_kph for rider {self.zwift_id} {self.name}: calculate_rider_kph_from_watts failed to converge: {e}. defaulting to 0.0",
                stacklevel=2,
            )
            kph = 0.0
        return kph

    def get_1_hour_distance_km_on_slope(self, slope_pc: float) -> float:
        try:
            speed_kmh: float = calculate_rider_kph_from_watts(
                self.get_1_hour_curvefit_watts(), self.weight_kg, self.height_cm, slope_pc, AERO_POSITION_FACTOR_DEFAULT
            )
        except RuntimeError as e:
            warnings.warn(
                f"Error computing get_1_hour_distance_km_on_slope for rider {self.zwift_id} {self.name}: calculate_rider_kph_from_watts failed to converge: {e}. defaulting to 0.0",
                stacklevel=2,
            )
            speed_kmh = 0.0

        return speed_kmh

    def get_watts_per_kg(self, wattage: float) -> float:
        if self.weight_kg == 0:
            return 0.0
        return safe_divide(wattage, self.weight_kg)

    def get_n_second_curvefit_watts(self, seconds: float) -> float:
        if seconds <= 0:
            return 0.0
        seconds = max(
            MIN_ZONE_SECONDS, seconds
        )  # seconds less than 5 seconds are not supported by the curve-fitting formulae, so we use 5 seconds as a minimum.
        answer: float = 0.0
        if seconds <= SPRINT_UPPER_LIMIT_SECONDS:
            answer = float(
                sprint_fatigue_formula(
                    np.array([seconds]),
                    self.jgh_sprint_curve_p_max_watts,
                    self.jgh_sprint_curve_p_vo2max_watts,
                    self.jgh_sprint_curve_tau_seconds,
                )[0]
            )
        elif seconds <= CP_WPRIME_UPPER_LIMIT_SECONDS:
            answer = float(
                critical_power_formula(
                    np.array([seconds]),
                    self.jgh_cp_w_prime_curve_cp_watts,
                    self.jgh_cp_w_prime_curve_w_joules,
                )[0]
            )
        else:
            answer = float(
                endurance_decay_formula(
                    np.array([seconds]), self.jgh_decay_curve_coefficient, self.jgh_decay_curve_exponent
                )[0]
            )

        return answer

    @staticmethod  # unused for now, but might be useful in future if we want to do linear interpolation between transitions on the n_second curve.
    def _linear_transition(x: float, x_start: float, x_end: float, y_start: float, y_end: float) -> float:
        """Linearly interpolates from y_start at x_start to y_end at x_end."""
        t = (x - x_start) / (x_end - x_start)
        return (1 - t) * y_start + t * y_end

    def get_when_curvefit_done(self) -> str:
        return self.jgh_when_curves_fitted
