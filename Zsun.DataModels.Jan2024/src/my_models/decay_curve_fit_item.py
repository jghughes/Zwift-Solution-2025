from collections.abc import Sequence
from dataclasses import dataclass, field

from decay_curve_fit_dto import DecayCurveFitDTO


@dataclass
class DecayCurveFitItem:
    coefficient: float = 0.0
    exponent: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    actual_and_predicted_watts: dict[int, tuple[float, float]] = field(default_factory=dict)

    # @property
    # def rmse_percent_of_one_hour_power(self) -> float:
    #     """The RMSE as a percentage of one_hour_power, so fits of riders with very different powers can be compared."""
    #     one_hour_power =
    #     if one_hour_power <= 0.0:
    #         return 0.0
    #     return self.rmse / self.one_hour_power * 100.0

    @staticmethod
    def to_dataTransferObject(item: "DecayCurveFitItem | None") -> DecayCurveFitDTO:
        if item is None:
            return DecayCurveFitDTO()
        return DecayCurveFitDTO(
            coefficient=item.coefficient,
            exponent=item.exponent,
            r2=item.r2,
            rmse=item.rmse,
            # rmse_percent_of_one_hour_watts=
            actual_and_predicted_watts=dict(item.actual_and_predicted_watts),
        )

    @staticmethod
    def to_dataTransferObjects(items: Sequence["DecayCurveFitItem | None"] | None) -> list[DecayCurveFitDTO]:
        if items is None:
            return []
        return [DecayCurveFitItem.to_dataTransferObject(item) for item in items if item is not None]

    @staticmethod
    def from_dataTransferObject(dto: "DecayCurveFitDTO | None") -> "DecayCurveFitItem":
        if dto is None:
            return DecayCurveFitItem()
        return DecayCurveFitItem(
            coefficient=dto.coefficient,
            exponent=dto.exponent,
            r2=dto.r2,
            rmse=dto.rmse,
            actual_and_predicted_watts=dict(dto.actual_and_predicted_watts),
        )

    @staticmethod
    def from_dataTransferObjects(dtos: Sequence[DecayCurveFitDTO | None] | None) -> list["DecayCurveFitItem"]:
        if dtos is None:
            return []
        return [DecayCurveFitItem.from_dataTransferObject(dto) for dto in dtos if dto is not None]
