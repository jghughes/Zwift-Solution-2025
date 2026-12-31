from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

from cp_w_prime_curve_dto import CpWPrimeCurveDTO
from zwiftpower_90_day_best_curve_fitting_formulae import cp_w_prime_formula


@dataclass
class FittedCpWPrimeCurveItem:
    zwift_id: str = ""
    rider_name: str = ""
    critical_power_watts: float = 0.0
    w_prime_joules: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    is_recommended: bool = False
    actual_and_predicted_watts: dict[int, tuple[float, float]] = field(default_factory=dict)

    def get_predicted_watts(self, seconds: float) -> float:
        """The power the fitted curve predicts at the given duration, in watts. Duration must be at least 1 second."""
        duration_seconds = np.array([seconds], dtype=float)
        return float(cp_w_prime_formula(duration_seconds, self.critical_power_watts, self.w_prime_joules)[0])

    @property
    def rmse_percent_of_p_5_minute_watts(self) -> float:
        """The RMSE as a percentage of the power at 5 minutes, so fits of riders with very different powers can be compared."""
        p_5_minute_watts = self.get_predicted_watts(300)
        if p_5_minute_watts <= 0.0:
            return 0.0
        return self.rmse / p_5_minute_watts * 100.0

    @staticmethod
    def to_data_transfer_object(item: "FittedCpWPrimeCurveItem | None") -> CpWPrimeCurveDTO:
        if item is None:
            return CpWPrimeCurveDTO()
        # fmt: off
        return CpWPrimeCurveDTO(
            zwift_id                         = item.zwift_id,
            rider_name                       = item.rider_name,
            critical_power_watts             = item.critical_power_watts,
            w_prime_joules                   = item.w_prime_joules,
            r2                               = item.r2,
            rmse                             = item.rmse,
            rmse_percent_of_p_5_minute_watts = item.rmse_percent_of_p_5_minute_watts,
            is_recommended                   = item.is_recommended,
            actual_and_predicted_watts       = dict(item.actual_and_predicted_watts),
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(
        items: Sequence["FittedCpWPrimeCurveItem | None"] | None,
    ) -> list[CpWPrimeCurveDTO]:
        if items is None:
            return []
        return [FittedCpWPrimeCurveItem.to_data_transfer_object(item) for item in items if item is not None]

    @staticmethod
    def from_data_transfer_object(dto: "CpWPrimeCurveDTO | None") -> "FittedCpWPrimeCurveItem":
        if dto is None:
            return FittedCpWPrimeCurveItem()
        # fmt: off
        return FittedCpWPrimeCurveItem(
            zwift_id                   = dto.zwift_id,
            rider_name                 = dto.rider_name,
            critical_power_watts       = dto.critical_power_watts,
            w_prime_joules             = dto.w_prime_joules,
            r2                         = dto.r2,
            rmse                       = dto.rmse,
            is_recommended             = dto.is_recommended,
            actual_and_predicted_watts = dict(dto.actual_and_predicted_watts),
        )
        # fmt: on

    @staticmethod
    def from_data_transfer_objects(
        dtos: Sequence[CpWPrimeCurveDTO | None] | None,
    ) -> list["FittedCpWPrimeCurveItem"]:
        if dtos is None:
            return []
        return [FittedCpWPrimeCurveItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]
