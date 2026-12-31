from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

from sprint_curve_dto import SprintCurveDto
from zwiftpower_90_day_best_curve_fitting_formulae import sprint_formula


@dataclass
class FittedSprintCurveItem:
    zwift_id: str = ""
    rider_name: str = ""
    p_max_watts: float = 0.0
    p_vo2max_watts: float = 0.0
    tau_seconds: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    is_recommended: bool = False
    actual_and_predicted_watts: dict[int, tuple[float, float]] = field(default_factory=dict)

    def get_predicted_watts(self, seconds: float) -> float:
        """The power the fitted curve predicts at the given duration, in watts. Duration must be at least 1 second.
        Zero if the curve is not fitted."""
        if self.tau_seconds <= 0.0:
            return 0.0
        duration_seconds = np.array([seconds], dtype=float)
        return float(sprint_formula(duration_seconds, self.p_max_watts, self.p_vo2max_watts, self.tau_seconds)[0])

    @property
    def rmse_percent_of_p_15_seconds_watts(self) -> float:
        """The RMSE as a percentage of the power at 15 seconds, so fits of riders with very different powers can be compared."""
        p_15_seconds_watts = self.get_predicted_watts(15)
        if p_15_seconds_watts <= 0.0:
            return 0.0
        return self.rmse / p_15_seconds_watts * 100.0

    @staticmethod
    def to_data_transfer_object(item: "FittedSprintCurveItem | None") -> SprintCurveDto:
        if item is None:
            return SprintCurveDto()
        # fmt: off
        return SprintCurveDto(
            zwift_id                           = item.zwift_id,
            rider_name                         = item.rider_name,
            p_max_watts                        = item.p_max_watts,
            p_vo2max_watts                     = item.p_vo2max_watts,
            tau_seconds                        = item.tau_seconds,
            r2                                 = item.r2,
            rmse                               = item.rmse,
            rmse_percent_of_p_15_seconds_watts = item.rmse_percent_of_p_15_seconds_watts,
            is_recommended                     = item.is_recommended,
            actual_and_predicted_watts         = dict(item.actual_and_predicted_watts),
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(
        items: Sequence["FittedSprintCurveItem | None"] | None,
    ) -> list[SprintCurveDto]:
        if items is None:
            return []
        return [FittedSprintCurveItem.to_data_transfer_object(item) for item in items if item is not None]

    @staticmethod
    def from_data_transfer_object(dto: "SprintCurveDto | None") -> "FittedSprintCurveItem":
        if dto is None:
            return FittedSprintCurveItem()
        # fmt: off
        return FittedSprintCurveItem(
            zwift_id                   = dto.zwift_id,
            rider_name                 = dto.rider_name,
            p_max_watts                = dto.p_max_watts,
            p_vo2max_watts             = dto.p_vo2max_watts,
            tau_seconds                = dto.tau_seconds,
            r2                         = dto.r2,
            rmse                       = dto.rmse,
            is_recommended             = dto.is_recommended,
            actual_and_predicted_watts = dict(dto.actual_and_predicted_watts),
        )
        # fmt: on

    @staticmethod
    def from_data_transfer_objects(
        dtos: Sequence[SprintCurveDto | None] | None,
    ) -> list["FittedSprintCurveItem"]:
        if dtos is None:
            return []
        return [FittedSprintCurveItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]
