import math
from collections.abc import Sequence
from dataclasses import dataclass, field

from sprint_curve_dto import SprintCurveDTO

REFERENCE_DURATION_FOR_RMSE_PERCENT_SECONDS = 10.0


@dataclass
class SprintCurveFitItem:
    zwiftID: str = ""
    rider_name: str = ""
    p_max_watts: float = 0.0
    p_vo2max_watts: float = 0.0
    tau_seconds: float = 0.0
    tau_is_clamped_to_search_limit: bool = (
        False  # tau is at a limit of the range explored, so the true tau may lie beyond
    )
    r2: float = 0.0
    rmse: float = 0.0
    intersection_with_cp_wprime_curve_seconds: float = (
        0.0  # 0 means the curves do not intersect or it was not calculated
    )
    isRecommended: bool = False
    actual_and_predicted_watts: dict[int, tuple[float, float]] = field(default_factory=dict)

    @property
    def p_10_seconds_watts(self) -> float:
        """The power the fitted curve predicts at 10 seconds, in watts. Zero if the curve is not fitted."""
        if self.tau_seconds <= 0.0:
            return 0.0
        return (self.p_max_watts - self.p_vo2max_watts) * math.exp(
            -REFERENCE_DURATION_FOR_RMSE_PERCENT_SECONDS / self.tau_seconds
        ) + self.p_vo2max_watts

    @property
    def rmse_percent_of_p_10_seconds_watts(self) -> float:
        """The RMSE as a percentage of the power at 10 seconds, so fits of riders with very different powers can be compared."""
        p_10_seconds_watts = self.p_10_seconds_watts
        if p_10_seconds_watts <= 0.0:
            return 0.0
        return self.rmse / p_10_seconds_watts * 100.0

    @staticmethod
    def to_dataTransferObject(item: "SprintCurveFitItem | None") -> SprintCurveDTO:
        if item is None:
            return SprintCurveDTO()
        return SprintCurveDTO(
            zwift_id=item.zwiftID,
            rider_name=item.rider_name,
            p_max_watts=item.p_max_watts,
            p_vo2max_watts=item.p_vo2max_watts,
            tau_seconds=item.tau_seconds,
            tau_is_clamped_to_search_limit=item.tau_is_clamped_to_search_limit,
            r2=item.r2,
            rmse=item.rmse,
            rmse_percent_of_p_10_seconds_watts=item.rmse_percent_of_p_10_seconds_watts,
            intersection_with_cp_wprime_curve_seconds=item.intersection_with_cp_wprime_curve_seconds,
            isRecommended=item.isRecommended,
            actual_and_predicted_watts=dict(item.actual_and_predicted_watts),
        )

    @staticmethod
    def to_dataTransferObjects(
        items: Sequence["SprintCurveFitItem | None"] | None,
    ) -> list[SprintCurveDTO]:
        if items is None:
            return []
        return [SprintCurveFitItem.to_dataTransferObject(item) for item in items if item is not None]

    @staticmethod
    def from_dataTransferObject(dto: "SprintCurveDTO | None") -> "SprintCurveFitItem":
        if dto is None:
            return SprintCurveFitItem()
        return SprintCurveFitItem(
            zwiftID=dto.zwift_id,
            rider_name=dto.rider_name,
            p_max_watts=dto.p_max_watts,
            p_vo2max_watts=dto.p_vo2max_watts,
            tau_seconds=dto.tau_seconds,
            tau_is_clamped_to_search_limit=dto.tau_is_clamped_to_search_limit,
            r2=dto.r2,
            rmse=dto.rmse,
            intersection_with_cp_wprime_curve_seconds=dto.intersection_with_cp_wprime_curve_seconds,
            isRecommended=dto.isRecommended,
            actual_and_predicted_watts=dict(dto.actual_and_predicted_watts),
        )

    @staticmethod
    def from_dataTransferObjects(
        dtos: Sequence[SprintCurveDTO | None] | None,
    ) -> list["SprintCurveFitItem"]:
        if dtos is None:
            return []
        return [SprintCurveFitItem.from_dataTransferObject(dto) for dto in dtos if dto is not None]
