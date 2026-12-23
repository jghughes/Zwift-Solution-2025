from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

from power_curve_formulae import sprint_formula
from sprint_curve_dto import SprintCurveDTO

DENOMINATOR_FOR_RMSE_PERCENT_SECONDS = 15.0


@dataclass
class SprintCurveItem:
    zwiftID: str = ""
    rider_name: str = ""
    p_max_watts: float = 0.0
    p_vo2max_watts: float = 0.0
    tau_seconds: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    isRecommended: bool = False
    actual_and_predicted_watts: dict[int, tuple[float, float]] = field(default_factory=dict)

    def p_n_second_watts(self, seconds: float) -> float:
        """The power the fitted curve predicts at the given duration, in watts. Duration must be at least 1 second.
        Zero if the curve is not fitted."""
        if self.tau_seconds <= 0.0:
            return 0.0
        duration_seconds = np.array([seconds], dtype=float)
        return float(sprint_formula(duration_seconds, self.p_max_watts, self.p_vo2max_watts, self.tau_seconds)[0])

    @property
    def p_15_seconds_watts(self) -> float:
        """The power the fitted curve predicts at 15 seconds, in watts. Zero if the curve is not fitted."""
        return self.p_n_second_watts(DENOMINATOR_FOR_RMSE_PERCENT_SECONDS)

    @property
    def rmse_percent_of_p_15_seconds_watts(self) -> float:
        """The RMSE as a percentage of the power at 15 seconds, so fits of riders with very different powers can be compared."""
        p_15_seconds_watts = self.p_15_seconds_watts
        if p_15_seconds_watts <= 0.0:
            return 0.0
        return self.rmse / p_15_seconds_watts * 100.0

    @staticmethod
    def to_dataTransferObject(item: "SprintCurveItem | None") -> SprintCurveDTO:
        if item is None:
            return SprintCurveDTO()
        return SprintCurveDTO(
            zwift_id=item.zwiftID,
            rider_name=item.rider_name,
            p_max_watts=item.p_max_watts,
            p_vo2max_watts=item.p_vo2max_watts,
            tau_seconds=item.tau_seconds,
            r2=item.r2,
            rmse=item.rmse,
            rmse_percent_of_p_15_seconds_watts=item.rmse_percent_of_p_15_seconds_watts,
            isRecommended=item.isRecommended,
            actual_and_predicted_watts=dict(item.actual_and_predicted_watts),
        )

    @staticmethod
    def to_dataTransferObjects(
        items: Sequence["SprintCurveItem | None"] | None,
    ) -> list[SprintCurveDTO]:
        if items is None:
            return []
        return [SprintCurveItem.to_dataTransferObject(item) for item in items if item is not None]

    @staticmethod
    def from_dataTransferObject(dto: "SprintCurveDTO | None") -> "SprintCurveItem":
        if dto is None:
            return SprintCurveItem()
        return SprintCurveItem(
            zwiftID=dto.zwift_id,
            rider_name=dto.rider_name,
            p_max_watts=dto.p_max_watts,
            p_vo2max_watts=dto.p_vo2max_watts,
            tau_seconds=dto.tau_seconds,
            r2=dto.r2,
            rmse=dto.rmse,
            isRecommended=dto.isRecommended,
            actual_and_predicted_watts=dict(dto.actual_and_predicted_watts),
        )

    @staticmethod
    def from_dataTransferObjects(
        dtos: Sequence[SprintCurveDTO | None] | None,
    ) -> list["SprintCurveItem"]:
        if dtos is None:
            return []
        return [SprintCurveItem.from_dataTransferObject(dto) for dto in dtos if dto is not None]
