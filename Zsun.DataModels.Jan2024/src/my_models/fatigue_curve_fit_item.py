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
    rmse_exponential: float = 0.0
    actual_and_predicted_watts: dict[int, tuple[float, float]] = field(default_factory=dict)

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
            rmse_exponential=item.rmse_exponential,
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
            rmse_exponential=dto.rmse_exponential,
        )

    @staticmethod
    def from_dataTransferObjects(dtos: Sequence[FatigueCurveFitDTO | None] | None) -> list["FatigueCurveFitItem"]:
        if dtos is None:
            return []
        return [FatigueCurveFitItem.from_dataTransferObject(dto) for dto in dtos if dto is not None]
