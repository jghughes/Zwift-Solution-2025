import math
import warnings
from collections.abc import Sequence
from dataclasses import dataclass, replace
from enum import Enum

import numpy as np

from constants import (
    AERO_POSITION_FACTOR_DEFAULT,
    DEFAULT_RIDER_HEIGHT_CM,
    DEFAULT_RIDER_MASS_KG,
    PULL_DURATION_OPTIONS_SEC,
)
from jgh_formulae01 import calculate_rider_kph_from_watts
from jgh_number import safe_divide
from jgh_power_curve_formulae import cp_wprime_formula, endurance_formula, sprint_formula
from rider_compute_dto import RiderComputeDTO
from zwift_id_base import FrozenZwiftIdBase


def _linear_transition(x: float, x_start: float, x_end: float, y_start: float, y_end: float) -> float:
    """Linearly interpolates from y_start at x_start to y_end at x_end.  Do linear interpolation during transitions from each formula. must be 0 or negative gradient from x_start to x_end."""
    t = (x - x_start) / (x_end - x_start)
    return (1 - t) * y_start + t * y_end


CROSS_OVER_FROM_CAPPED_SPRINT_TO_SPRINT_FORMULA_SECONDS = 5.0
CROSS_OVER_FROM_SPRINT_TO_CP_WPRIME_FORMULA_SECONDS = 30.0
CROSS_OVER_FROM_CP_WPRIME_TO_ENDURANCE_FORMULA_SECONDS = 900.0
DURATION_OF_SPRINT_TO_CP_WPRIME_TRANSITION_SECONDS = 10.0
DURATION_OF_CP_WPRIME_TO_ENDURANCE_TRANSITION_SECONDS = 60.0
# Each transition starts at its crossover and lasts for its transition duration
SPRINT_TO_CP_WPRIME_TRANSITION_END_SECONDS = (
    CROSS_OVER_FROM_SPRINT_TO_CP_WPRIME_FORMULA_SECONDS + DURATION_OF_SPRINT_TO_CP_WPRIME_TRANSITION_SECONDS
)
CP_WPRIME_TO_ENDURANCE_TRANSITION_END_SECONDS = (
    CROSS_OVER_FROM_CP_WPRIME_TO_ENDURANCE_FORMULA_SECONDS + DURATION_OF_CP_WPRIME_TO_ENDURANCE_TRANSITION_SECONDS
)


class PowerFormulaEnum(Enum):
    CAPPED_SPRINT = "capped_sprint"
    SPRINT = "sprint"
    SPRINT_TO_CP_WPRIME_TRANSITION = "sprint_cp_wprime_transition"
    CP_WPRIME = "cp_wprime"
    CP_WPRIME_TO_ENDURANCE_TRANSITION = "cp_wprime_endurance_transition"
    ENDURANCE = "endurance"


@dataclass()
class PowerFormulaDeterminer:
    """
    Determines the power formula enum for a given duration.
    """

    def determine_power_power_formula(self, duration_seconds: float) -> PowerFormulaEnum:
        """
        Each crossover duration is the upper bound of the formula before it. A transition starts at its crossover
        and lasts for its transition duration, after which the next formula applies.
        """
        if duration_seconds <= CROSS_OVER_FROM_CAPPED_SPRINT_TO_SPRINT_FORMULA_SECONDS:
            return PowerFormulaEnum.CAPPED_SPRINT
        if duration_seconds <= CROSS_OVER_FROM_SPRINT_TO_CP_WPRIME_FORMULA_SECONDS:
            return PowerFormulaEnum.SPRINT
        if duration_seconds <= SPRINT_TO_CP_WPRIME_TRANSITION_END_SECONDS:
            return PowerFormulaEnum.SPRINT_TO_CP_WPRIME_TRANSITION
        if duration_seconds <= CROSS_OVER_FROM_CP_WPRIME_TO_ENDURANCE_FORMULA_SECONDS:
            return PowerFormulaEnum.CP_WPRIME
        if duration_seconds <= CP_WPRIME_TO_ENDURANCE_TRANSITION_END_SECONDS:
            return PowerFormulaEnum.CP_WPRIME_TO_ENDURANCE_TRANSITION
        return PowerFormulaEnum.ENDURANCE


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
    jgh_endurance_curve_coefficient: float = 0.0
    jgh_endurance_curve_exponent: float = 0.0
    jgh_endurance_curve_fit_r_squared: float = 0.0
    ttt_paceline_slot: int = 0  # Distinguishes repeat entries of the same rider filling more than one slot in a TTT paceline. 0 for a rider's first entry
    when_curves_fitted: str = (
        ""  # Timestamp indicating when the models were fitted, must be ISO 8601 format YYYY-MM-DDTHH:mm:ss.sssZ
    )

    @staticmethod
    def with_ttt_paceline_slots_assigned_to_repeated_riders(
        riders: list["RiderComputeItem"],
    ) -> list["RiderComputeItem"]:
        """
        Returns the riders in the same order, with each repeat of a rider given a distinct ttt_paceline_slot
        (1, 2, ...) and a display name suffix, e.g. 'tony_chang (2)'. A rider's first entry is
        returned unchanged. This makes each repeat a distinct dictionary key.
        """
        entries_seen_per_zwift_id: dict[str, int] = {}
        answer: list[RiderComputeItem] = []
        for rider in riders:
            ttt_paceline_slot = entries_seen_per_zwift_id.get(rider.zwift_id, 0)
            entries_seen_per_zwift_id[rider.zwift_id] = ttt_paceline_slot + 1
            if ttt_paceline_slot == 0:
                answer.append(rider)
            else:
                answer.append(
                    replace(
                        rider,
                        ttt_paceline_slot=ttt_paceline_slot,
                        name=f"{rider.name} ({ttt_paceline_slot + 1})",
                    )
                )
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
            jgh_endurance_curve_coefficient=item.jgh_endurance_curve_coefficient,
            jgh_endurance_curve_exponent=item.jgh_endurance_curve_exponent,
            jgh_endurance_curve_fit_r_squared=item.jgh_endurance_curve_fit_r_squared,
            ttt_paceline_slot=item.ttt_paceline_slot,
            when_curves_fitted=item.when_curves_fitted,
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
            jgh_endurance_curve_coefficient=dto.jgh_endurance_curve_coefficient or 0.0,
            jgh_endurance_curve_exponent=dto.jgh_endurance_curve_exponent or 0.0,
            jgh_endurance_curve_fit_r_squared=dto.jgh_endurance_curve_fit_r_squared or 0.0,
            ttt_paceline_slot=dto.ttt_paceline_slot or 0,
            when_curves_fitted=dto.when_curves_fitted or "",
        )

    @staticmethod
    def from_dataTransferObjects(dtos: Sequence[RiderComputeDTO | None] | None) -> list["RiderComputeItem"]:
        if dtos is None:
            return []
        return [RiderComputeItem.from_dataTransferObject(dto) for dto in dtos if dto is not None]

    def _sprint_watts(self, seconds: float) -> float:
        return float(
            sprint_formula(
                np.array([seconds]),
                self.jgh_sprint_curve_p_max_watts,
                self.jgh_sprint_curve_p_vo2max_watts,
                self.jgh_sprint_curve_tau_seconds,
            )[0]
        )

    def _cp_wprime_watts(self, seconds: float) -> float:
        return float(
            cp_wprime_formula(
                np.array([seconds]), self.jgh_cp_w_prime_curve_cp_watts, self.jgh_cp_w_prime_curve_w_joules
            )[0]
        )

    def _endurance_watts(self, seconds: float) -> float:
        return float(
            endurance_formula(
                np.array([seconds]), self.jgh_endurance_curve_coefficient, self.jgh_endurance_curve_exponent
            )[0]
        )

    def get_n_second_curvefit_watts(self, seconds: float) -> float:
        """Curve-fitted watts for the duration; 0.0 if the duration is not positive or the fit yields a non-finite value."""
        if seconds <= 0:
            return 0.0

        match PowerFormulaDeterminer().determine_power_power_formula(seconds):
            case PowerFormulaEnum.CAPPED_SPRINT:
                answer = self._sprint_watts(CROSS_OVER_FROM_CAPPED_SPRINT_TO_SPRINT_FORMULA_SECONDS)
            case PowerFormulaEnum.SPRINT:
                # answer1 = self._sprint_watts(seconds)
                # answer2 = self._cp_wprime_watts(seconds)
                # answer = min(answer1, answer2)
                answer = self._sprint_watts(seconds)

            # case PowerFormulaEnum.SPRINT_TO_CP_WPRIME_TRANSITION:
            #     answer = _linear_transition(
            #         seconds,
            #         CROSS_OVER_FROM_SPRINT_TO_CP_WPRIME_FORMULA_SECONDS,
            #         SPRINT_TO_CP_WPRIME_TRANSITION_END_SECONDS,
            #         self._sprint_watts(CROSS_OVER_FROM_SPRINT_TO_CP_WPRIME_FORMULA_SECONDS),
            #         self._cp_wprime_watts(SPRINT_TO_CP_WPRIME_TRANSITION_END_SECONDS),
            #     )
            case PowerFormulaEnum.CP_WPRIME:
                answer1 = self._cp_wprime_watts(seconds)
                answer2 = self._endurance_watts(seconds)
                answer = min(answer1, answer2)
            # case PowerFormulaEnum.CP_WPRIME_TO_ENDURANCE_TRANSITION:
            #     answer = _linear_transition(
            #         seconds,
            #         CROSS_OVER_FROM_CP_WPRIME_TO_ENDURANCE_FORMULA_SECONDS,
            #         CP_WPRIME_TO_ENDURANCE_TRANSITION_END_SECONDS,
            #         self._cp_wprime_watts(CROSS_OVER_FROM_CP_WPRIME_TO_ENDURANCE_FORMULA_SECONDS),
            #         self._endurance_watts(CP_WPRIME_TO_ENDURANCE_TRANSITION_END_SECONDS),
            #     )
            case _:  # PowerFormulaEnum.ENDURANCE
                answer1 = self._cp_wprime_watts(seconds)
                answer2 = self._endurance_watts(seconds)
                answer = min(answer1, answer2)

        return answer if math.isfinite(answer) else 0.0

    # def get_n_second_curvefit_watts(self, seconds: float) -> float:
    #     """Curve-fitted watts for the duration; 0.0 if the duration is not positive or the fit yields a non-finite value."""
    #     if seconds <= 0:
    #         return 0.0

    #     match PowerFormulaDeterminer().determine_power_power_formula(seconds):
    #         case PowerFormulaEnum.CAPPED_SPRINT:
    #             answer = self._sprint_watts(CROSS_OVER_FROM_CAPPED_SPRINT_TO_SPRINT_FORMULA_SECONDS)
    #         case PowerFormulaEnum.SPRINT:
    #             answer = self._sprint_watts(seconds)
    #         case PowerFormulaEnum.SPRINT_TO_CP_WPRIME_TRANSITION:
    #             answer = _linear_transition(
    #                 seconds,
    #                 CROSS_OVER_FROM_SPRINT_TO_CP_WPRIME_FORMULA_SECONDS,
    #                 SPRINT_TO_CP_WPRIME_TRANSITION_END_SECONDS,
    #                 self._sprint_watts(CROSS_OVER_FROM_SPRINT_TO_CP_WPRIME_FORMULA_SECONDS),
    #                 self._cp_wprime_watts(SPRINT_TO_CP_WPRIME_TRANSITION_END_SECONDS),
    #             )
    #         case PowerFormulaEnum.CP_WPRIME:
    #             answer = self._cp_wprime_watts(seconds)
    #         case PowerFormulaEnum.CP_WPRIME_TO_ENDURANCE_TRANSITION:
    #             answer = _linear_transition(
    #                 seconds,
    #                 CROSS_OVER_FROM_CP_WPRIME_TO_ENDURANCE_FORMULA_SECONDS,
    #                 CP_WPRIME_TO_ENDURANCE_TRANSITION_END_SECONDS,
    #                 self._cp_wprime_watts(CROSS_OVER_FROM_CP_WPRIME_TO_ENDURANCE_FORMULA_SECONDS),
    #                 self._endurance_watts(CP_WPRIME_TO_ENDURANCE_TRANSITION_END_SECONDS),
    #             )
    #         case _:  # PowerFormulaEnum.ENDURANCE
    #             answer = self._endurance_watts(seconds)

    #     return answer if math.isfinite(answer) else 0.0

    def get_delta_across_transition_from_sprint_to_cp_wprime_watts(self) -> float:
        answer = self.get_n_second_curvefit_watts(
            SPRINT_TO_CP_WPRIME_TRANSITION_END_SECONDS
        ) - self.get_n_second_curvefit_watts(CROSS_OVER_FROM_SPRINT_TO_CP_WPRIME_FORMULA_SECONDS)
        return answer if math.isfinite(answer) else 0.0

    def get_delta_across_transition_from_cp_wprime_to_endurance_watts(self) -> float:
        answer = self.get_n_second_curvefit_watts(
            CP_WPRIME_TO_ENDURANCE_TRANSITION_END_SECONDS
        ) - self.get_n_second_curvefit_watts(CROSS_OVER_FROM_CP_WPRIME_TO_ENDURANCE_FORMULA_SECONDS)
        return answer if math.isfinite(answer) else 0.0

    def get_proxy_pull_watts(self, seconds: float) -> float:

        if seconds not in PULL_DURATION_OPTIONS_SEC:
            raise ValueError(
                f"Error calculating proxy_pull_watts: Invalid value. {seconds} seconds is not one of the permissable values {PULL_DURATION_OPTIONS_SEC} seconds."
            )
        if seconds == 0:
            permissable_watts = 0.0  # a rider who takes no pull
        elif seconds == 30:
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
            raise ValueError(
                f"Error calculating proxy_pull_watts: no proxy is defined for {seconds} seconds. "
                "Add a branch here when adding a value to PULL_DURATION_OPTIONS_SEC."
            )

        return permissable_watts

    def get_proxy_30sec_pull_watts(self) -> float:
        # apply 3.5 minute watts
        proxy_sec = 210
        return self.get_n_second_curvefit_watts(proxy_sec)

    def get_proxy_1_minute_pull_watts(self) -> float:
        # apply 5 minute watts
        proxy_sec = 300
        return self.get_n_second_curvefit_watts(proxy_sec)

    def get_proxy_2_minute_pull_watts(self) -> float:
        # apply 12 minute watts
        proxy_sec = 720
        return self.get_n_second_curvefit_watts(proxy_sec)

    def get_proxy_3_minute_pull_watts(self) -> float:
        # apply 15 minute watts
        proxy_sec = 900
        return self.get_n_second_curvefit_watts(proxy_sec)

    def get_proxy_4_minute_pull_watts(self) -> float:
        # apply 18 minute watts
        proxy_sec = 1_080
        return self.get_n_second_curvefit_watts(proxy_sec)

    def get_1_hour_curvefit_watts(self) -> float:
        proxy_sec = 3_600
        return self.get_n_second_curvefit_watts(proxy_sec)

    def get_watts_per_kg(self, wattage: float) -> float:
        return safe_divide(wattage, self.get_effective_weight_kg())

    def get_velo_zwiftpower_zFTP_wkg(self) -> float:
        return safe_divide(self.velo_zwiftpower_zFTP_watts, self.get_effective_weight_kg())

    def get_proxy_1_minute_wkg(self) -> float:
        return safe_divide(self.get_proxy_1_minute_pull_watts(), self.get_effective_weight_kg())

    def get_1_hour_curvefit_wkg(self) -> float:
        return safe_divide(self.get_1_hour_curvefit_watts(), self.get_effective_weight_kg())

    def get_proxy_30sec_pull_kph(self, slope_pc: float) -> float:
        # apply 3.5 minute watts
        return self._kph_from_watts_or_zero(self.get_proxy_30sec_pull_watts(), slope_pc, "get_proxy_30sec_pull_kph")

    def get_proxy_1_minute_pull_kph(self, slope_pc: float) -> float:
        # apply 5 minute watts
        return self._kph_from_watts_or_zero(
            self.get_proxy_1_minute_pull_watts(), slope_pc, "get_proxy_1_minute_pull_kph"
        )

    def get_1_hour_distance_km_on_slope(self, slope_pc: float) -> float:
        return self._kph_from_watts_or_zero(
            self.get_1_hour_curvefit_watts(), slope_pc, "get_1_hour_distance_km_on_slope"
        )

    def get_when_curvefit_done(self) -> str:
        return self.when_curves_fitted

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

    def _kph_from_watts_or_zero(self, watts: float, slope_pc: float, caller_name: str) -> float:
        """Speed in km/h for the given watts, or 0.0 (with a warning) if the physics solver cannot produce one."""
        try:
            kph = calculate_rider_kph_from_watts(
                watts,
                self.get_effective_weight_kg(),
                self.get_effective_height_cm(),
                slope_pc,
                AERO_POSITION_FACTOR_DEFAULT,
            )
        except (RuntimeError, ValueError) as e:
            warnings.warn(
                f"Error computing {caller_name} for rider {self.zwift_id} {self.name}: calculate_rider_kph_from_watts failed: {e}. defaulting to 0.0",
                stacklevel=3,
            )
            return 0.0
        return kph if math.isfinite(kph) else 0.0
