from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

from cp_wprime_curve_dto import CpWprimeCurveDTO
from zwiftpower_90day_best_curve_fitting_formulae import cp_wprime_formula


@dataclass
class FittedCpWprimeCurveItem:
    zwiftID: str = ""
    rider_name: str = ""
    critical_power_watts: float = 0.0
    work_capacity_joules: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    isRecommended: bool = False
    actual_and_predicted_watts: dict[int, tuple[float, float]] = field(default_factory=dict)

    def n_second_watts(self, seconds: float) -> float:
        """The power the fitted curve predicts at the given duration, in watts. Duration must be at least 1 second."""
        duration_seconds = np.array([seconds], dtype=float)
        return float(cp_wprime_formula(duration_seconds, self.critical_power_watts, self.work_capacity_joules)[0])

    @property
    def rmse_percent_of_p_5_minute_watts(self) -> float:
        """The RMSE as a percentage of the power at 5 minutes, so fits of riders with very different powers can be compared."""
        p_5_minute_watts = self.n_second_watts(300)
        if p_5_minute_watts <= 0.0:
            return 0.0
        return self.rmse / p_5_minute_watts * 100.0

    @staticmethod
    def to_dataTransferObject(item: "FittedCpWprimeCurveItem | None") -> CpWprimeCurveDTO:
        if item is None:
            return CpWprimeCurveDTO()
        # fmt: off
        return CpWprimeCurveDTO(
            zwiftID                          = item.zwiftID,
            rider_name                       = item.rider_name,
            critical_power_watts             = item.critical_power_watts,
            work_capacity_joules             = item.work_capacity_joules,
            r2                               = item.r2,
            rmse                             = item.rmse,
            rmse_percent_of_p_5_minute_watts = item.rmse_percent_of_p_5_minute_watts,
            isRecommended                    = item.isRecommended,
            actual_and_predicted_watts       = dict(item.actual_and_predicted_watts),
        )
        # fmt: on

    @staticmethod
    def to_dataTransferObjects(
        items: Sequence["FittedCpWprimeCurveItem | None"] | None,
    ) -> list[CpWprimeCurveDTO]:
        if items is None:
            return []
        return [FittedCpWprimeCurveItem.to_dataTransferObject(item) for item in items if item is not None]

    @staticmethod
    def from_dataTransferObject(dto: "CpWprimeCurveDTO | None") -> "FittedCpWprimeCurveItem":
        if dto is None:
            return FittedCpWprimeCurveItem()
        # fmt: off
        return FittedCpWprimeCurveItem(
            zwiftID                    = dto.zwiftID,
            rider_name                 = dto.rider_name,
            critical_power_watts       = dto.critical_power_watts,
            work_capacity_joules       = dto.work_capacity_joules,
            r2                         = dto.r2,
            rmse                       = dto.rmse,
            isRecommended              = dto.isRecommended,
            actual_and_predicted_watts = dict(dto.actual_and_predicted_watts),
        )
        # fmt: on

    @staticmethod
    def from_dataTransferObjects(
        dtos: Sequence[CpWprimeCurveDTO | None] | None,
    ) -> list["FittedCpWprimeCurveItem"]:
        if dtos is None:
            return []
        return [FittedCpWprimeCurveItem.from_dataTransferObject(dto) for dto in dtos if dto is not None]
