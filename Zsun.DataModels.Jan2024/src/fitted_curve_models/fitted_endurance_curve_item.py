from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

from endurance_curve_dto import EnduranceCurveDto
from zwiftpower_90_day_best_curve_fitting_formulae import endurance_formula


@dataclass
class FittedEnduranceCurveItem:
    zwift_id: str = ""
    rider_name: str = ""
    coefficient: float = 0.0
    exponent: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    one_hour_power_watts: float = 0.0
    is_recommended: bool = False
    actual_and_predicted_watts: dict[int, tuple[float, float]] = field(default_factory=dict)

    def get_predicted_watts(self, seconds: float) -> float:
        """The power the fitted curve predicts at the given duration, in watts. Duration must be at least 1 second."""
        duration_seconds = np.array([seconds], dtype=float)
        return float(endurance_formula(duration_seconds, self.coefficient, self.exponent)[0])

    @property
    def rmse_percent_of_40_minute_power(self) -> float:
        """The RMSE as a percentage of the power at 40 minutes"""
        p_40_minute_watts = self.get_predicted_watts(2400)
        if p_40_minute_watts <= 0.0:
            return 0.0
        return self.rmse / p_40_minute_watts * 100.0

    @staticmethod
    def to_data_transfer_object(item: "FittedEnduranceCurveItem | None") -> EnduranceCurveDto:
        if item is None:
            return EnduranceCurveDto()
        # fmt: off
        return EnduranceCurveDto(
            zwift_id                        = item.zwift_id,
            rider_name                      = item.rider_name,
            coefficient                     = item.coefficient,
            exponent                        = item.exponent,
            r2                              = item.r2,
            rmse                            = item.rmse,
            one_hour_power_watts            = item.one_hour_power_watts,
            rmse_percent_of_40_minute_power = item.rmse_percent_of_40_minute_power,
            is_recommended                  = item.is_recommended,
            actual_and_predicted_watts      = dict(item.actual_and_predicted_watts),
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(
        items: Sequence["FittedEnduranceCurveItem | None"] | None,
    ) -> list[EnduranceCurveDto]:
        if items is None:
            return []
        return [FittedEnduranceCurveItem.to_data_transfer_object(item) for item in items if item is not None]

    @staticmethod
    def from_data_transfer_object(dto: "EnduranceCurveDto | None") -> "FittedEnduranceCurveItem":
        if dto is None:
            return FittedEnduranceCurveItem()
        # fmt: off
        return FittedEnduranceCurveItem(
            zwift_id                   = dto.zwift_id,
            rider_name                 = dto.rider_name,
            coefficient                = dto.coefficient,
            exponent                   = dto.exponent,
            r2                         = dto.r2,
            rmse                       = dto.rmse,
            one_hour_power_watts       = dto.one_hour_power_watts,
            is_recommended             = dto.is_recommended,
            actual_and_predicted_watts = dict(dto.actual_and_predicted_watts),
        )
        # fmt: on

    @staticmethod
    def from_data_transfer_objects(
        dtos: Sequence[EnduranceCurveDto | None] | None,
    ) -> list["FittedEnduranceCurveItem"]:
        if dtos is None:
            return []
        return [FittedEnduranceCurveItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]
