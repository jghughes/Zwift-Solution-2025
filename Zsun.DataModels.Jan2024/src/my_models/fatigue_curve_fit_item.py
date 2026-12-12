from dataclasses import dataclass

from fatigue_curve_fit_dto import FatigueCurveFitDTO


@dataclass
class FatigueCurveFitItem:
    zwiftID: str = ""
    rider_name: str = ""
    p_max_watts: float = 0.0
    p_vo2max_watts: float = 0.0
    fatigue_time_constant_seconds: float = 0.0
    r2: float = 0.0
    rmse_exponential: float = 0.0

    @staticmethod
    def to_dataTransferObject(item: "FatigueCurveFitItem | None") -> FatigueCurveFitDTO:
        if item is None:
            return FatigueCurveFitDTO()
        return FatigueCurveFitDTO(
            zwift_id=item.zwiftID,
            rider_name=item.rider_name,
            p_max_watts=item.p_max_watts,
            p_vo2max_watts=item.p_vo2max_watts,
            fatigue_time_constant_seconds=item.fatigue_time_constant_seconds,
            r2=item.r2,
            rmse_exponential=item.rmse_exponential,
        )

    @staticmethod
    def from_dataTransferObject(dto: "FatigueCurveFitDTO | None") -> "FatigueCurveFitItem":
        if dto is None:
            return FatigueCurveFitItem()
        return FatigueCurveFitItem(
            zwiftID=dto.zwift_id,
            rider_name=dto.rider_name,
            p_max_watts=dto.p_max_watts,
            p_vo2max_watts=dto.p_vo2max_watts,
            fatigue_time_constant_seconds=dto.fatigue_time_constant_seconds,
            r2=dto.r2,
            rmse_exponential=dto.rmse_exponential,
        )
