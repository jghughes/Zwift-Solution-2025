from collections.abc import Sequence
from dataclasses import dataclass, field

from cp_wprime_curve_dto import CpWprimeCurveDTO


@dataclass
class CpWprimeCurveItem:
    zwiftID: str = ""
    rider_name: str = ""
    critical_power_watts: float = 0.0
    work_capacity_joules: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    isRecommended: bool = False
    actual_and_predicted_watts: dict[int, tuple[float, float]] = field(default_factory=dict)

    @property
    def rmse_percent_of_cp(self) -> float:
        """The RMSE as a percentage of critical_power_watts, so fits of riders with very different powers can be compared."""
        if self.critical_power_watts <= 0.0:
            return 0.0
        return self.rmse / self.critical_power_watts * 100.0

    @staticmethod
    def to_dataTransferObject(item: "CpWprimeCurveItem | None") -> CpWprimeCurveDTO:
        if item is None:
            return CpWprimeCurveDTO()
        return CpWprimeCurveDTO(
            zwiftID=item.zwiftID,
            rider_name=item.rider_name,
            critical_power_watts=item.critical_power_watts,
            work_capacity_joules=item.work_capacity_joules,
            r2=item.r2,
            rmse=item.rmse,
            rmse_percent_of_cp_watts=item.rmse_percent_of_cp,
            isRecommended=item.isRecommended,
            actual_and_predicted_watts=dict(item.actual_and_predicted_watts),
        )

    @staticmethod
    def to_dataTransferObjects(
        items: Sequence["CpWprimeCurveItem | None"] | None,
    ) -> list[CpWprimeCurveDTO]:
        if items is None:
            return []
        return [CpWprimeCurveItem.to_dataTransferObject(item) for item in items if item is not None]

    @staticmethod
    def from_dataTransferObject(dto: "CpWprimeCurveDTO | None") -> "CpWprimeCurveItem":
        if dto is None:
            return CpWprimeCurveItem()
        return CpWprimeCurveItem(
            zwiftID=dto.zwiftID,
            rider_name=dto.rider_name,
            critical_power_watts=dto.critical_power_watts,
            work_capacity_joules=dto.work_capacity_joules,
            r2=dto.r2,
            rmse=dto.rmse,
            isRecommended=dto.isRecommended,
            actual_and_predicted_watts=dict(dto.actual_and_predicted_watts),
        )

    @staticmethod
    def from_dataTransferObjects(
        dtos: Sequence[CpWprimeCurveDTO | None] | None,
    ) -> list["CpWprimeCurveItem"]:
        if dtos is None:
            return []
        return [CpWprimeCurveItem.from_dataTransferObject(dto) for dto in dtos if dto is not None]
