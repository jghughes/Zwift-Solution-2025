from collections.abc import Sequence
from dataclasses import dataclass, field

from endurance_decay_curve_fit_dto import EnduranceDecayCurveFitDTO


@dataclass
class EnduranceDecayCurveFitItem:
    zwiftID: str = ""
    rider_name: str = ""
    coefficient: float = 0.0
    exponent: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    one_hour_power_watts: float = 0.0
    rmse_percent_of_one_hour_power_watts: float = 0.0
    actual_and_predicted_watts: dict[int, tuple[float, float]] = field(default_factory=dict)

    @staticmethod
    def to_dataTransferObject(item: "EnduranceDecayCurveFitItem | None") -> EnduranceDecayCurveFitDTO:
        if item is None:
            return EnduranceDecayCurveFitDTO()
        return EnduranceDecayCurveFitDTO(
            zwiftID=item.zwiftID,
            rider_name=item.rider_name,
            coefficient=item.coefficient,
            exponent=item.exponent,
            r2=item.r2,
            rmse=item.rmse,
            one_hour_power_watts=item.one_hour_power_watts,
            rmse_percent_of_one_hour_power_watts=item.rmse_percent_of_one_hour_power_watts,
            actual_and_predicted_watts=dict(item.actual_and_predicted_watts),
        )

    @staticmethod
    def to_dataTransferObjects(
        items: Sequence["EnduranceDecayCurveFitItem | None"] | None,
    ) -> list[EnduranceDecayCurveFitDTO]:
        if items is None:
            return []
        return [EnduranceDecayCurveFitItem.to_dataTransferObject(item) for item in items if item is not None]

    @staticmethod
    def from_dataTransferObject(dto: "EnduranceDecayCurveFitDTO | None") -> "EnduranceDecayCurveFitItem":
        if dto is None:
            return EnduranceDecayCurveFitItem()
        return EnduranceDecayCurveFitItem(
            zwiftID=dto.zwiftID,
            rider_name=dto.rider_name,
            coefficient=dto.coefficient,
            exponent=dto.exponent,
            r2=dto.r2,
            rmse=dto.rmse,
            one_hour_power_watts=dto.one_hour_power_watts,
            rmse_percent_of_one_hour_power_watts=dto.rmse_percent_of_one_hour_power_watts,
            actual_and_predicted_watts=dict(dto.actual_and_predicted_watts),
        )

    @staticmethod
    def from_dataTransferObjects(
        dtos: Sequence[EnduranceDecayCurveFitDTO | None] | None,
    ) -> list["EnduranceDecayCurveFitItem"]:
        if dtos is None:
            return []
        return [EnduranceDecayCurveFitItem.from_dataTransferObject(dto) for dto in dtos if dto is not None]
