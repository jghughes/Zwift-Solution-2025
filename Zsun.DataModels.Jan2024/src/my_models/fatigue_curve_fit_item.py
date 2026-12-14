from collections.abc import Sequence
from dataclasses import dataclass, field

from fatigue_curve_fit_dto import FatigueCurveFitDTO


@dataclass
class FatigueCurveFitItem:
    zwiftID: str = ""
    rider_name: str = ""
    p_max_watts: float = 0.0
    p_vo2max_watts: float = 0.0
    tau_seconds: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    actual_and_predicted_watts: dict[int, tuple[float, float]] = field(default_factory=dict)

    @property
    def rmse_percent_of_p_max(self) -> float:
        """The RMSE as a percentage of P_max, so fits of riders with very different powers can be compared."""
        if self.p_max_watts <= 0.0:
            return 0.0
        return self.rmse / self.p_max_watts * 100.0

    @staticmethod
    def to_dataTransferObject(item: "FatigueCurveFitItem | None") -> FatigueCurveFitDTO:
        if item is None:
            return FatigueCurveFitDTO()
        return FatigueCurveFitDTO(
            zwift_id=item.zwiftID,
            rider_name=item.rider_name,
            p_max_watts=item.p_max_watts,
            p_vo2max_watts=item.p_vo2max_watts,
            tau_seconds=item.tau_seconds,
            r2=item.r2,
            rmse=item.rmse,
            rmse_percent_of_p_max=item.rmse_percent_of_p_max,
            actual_and_predicted_watts=dict(item.actual_and_predicted_watts),
        )

    @staticmethod
    def to_dataTransferObjects(items: Sequence["FatigueCurveFitItem | None"] | None) -> list[FatigueCurveFitDTO]:
        if items is None:
            return []
        return [FatigueCurveFitItem.to_dataTransferObject(item) for item in items if item is not None]

    @staticmethod
    def from_dataTransferObject(dto: "FatigueCurveFitDTO | None") -> "FatigueCurveFitItem":
        if dto is None:
            return FatigueCurveFitItem()
        return FatigueCurveFitItem(
            zwiftID=dto.zwift_id,
            rider_name=dto.rider_name,
            p_max_watts=dto.p_max_watts,
            p_vo2max_watts=dto.p_vo2max_watts,
            tau_seconds=dto.tau_seconds,
            r2=dto.r2,
            rmse=dto.rmse,
            actual_and_predicted_watts=dict(dto.actual_and_predicted_watts),
        )

    @staticmethod
    def from_dataTransferObjects(dtos: Sequence[FatigueCurveFitDTO | None] | None) -> list["FatigueCurveFitItem"]:
        if dtos is None:
            return []
        return [FatigueCurveFitItem.from_dataTransferObject(dto) for dto in dtos if dto is not None]
