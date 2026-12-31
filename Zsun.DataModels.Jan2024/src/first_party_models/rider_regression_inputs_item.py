from collections.abc import Sequence
from dataclasses import dataclass

from rider_regression_inputs_dto import RiderRegressionInputsDTO
from zwift_id_base import ZwiftIdBase


@dataclass
class RiderRegressionInputsItem(ZwiftIdBase):
    name: str = ""  # Name of the rider
    gender: str = ""  # Gender of the rider
    weight_kg: float = 0.0
    height_cm: float = 0.0
    age_years: float = 0.0  # Age of the rider in years
    zwift_racing_score: float = 0.0  # Zwift racing score
    zwift_cat_open: str = ""  # A+, A, B, C, D, E
    zwift_ftp_watts: float = 0.0
    curvefit_60_min_watts: float = 0.0
    curvefit_40_min_watts: float = 0.0
    zwiftpower_ftp_watts: float = 0.0
    velo_rating_30_days: float = 0.0  # Velo score typically over 1000
    velo_cat_num_30_days: int = 0  # Velo rating 1 to 10
    velo_cat_name_30_days: str = ""  # Copper, Silver, Gold etc
    best_power_5s_watts: float = 0.0
    best_power_15s_watts: float = 0.0
    best_power_30s_watts: float = 0.0
    best_power_60s_watts: float = 0.0
    best_power_180s_watts: float = 0.0
    best_power_300s_watts: float = 0.0
    best_power_600s_watts: float = 0.0
    best_power_720s_watts: float = 0.0
    best_power_900s_watts: float = 0.0
    best_power_1200s_watts: float = 0.0
    best_power_1800s_watts: float = 0.0
    best_power_2400s_watts: float = 0.0
    endurance_curve_coefficient: float = 0.0
    endurance_curve_exponent: float = 0.0

    @staticmethod
    def from_data_transfer_object(dto: RiderRegressionInputsDTO) -> "RiderRegressionInputsItem":
        # fmt: off
        return RiderRegressionInputsItem(
            zwift_id                        = dto.zwift_id or "",
            name                            = dto.name or "",
            gender                          = dto.gender or "",
            weight_kg                       = dto.weight_kg or 0.0,
            height_cm                       = dto.height_cm or 0.0,
            age_years                       = dto.age_years or 0.0,
            zwift_racing_score              = dto.zwift_racing_score or 0.0,
            zwift_cat_open                  = dto.zwift_cat_open or "",
            zwift_ftp_watts                 = dto.zwift_ftp_watts or 0.0,
            curvefit_60_min_watts           = dto.curvefit_60_min_watts or 0.0,
            curvefit_40_min_watts           = dto.curvefit_40_min_watts or 0.0,
            zwiftpower_ftp_watts            = dto.zwiftpower_ftp_watts or 0.0,
            velo_rating_30_days             = dto.velo_rating_30_days or 0.0,
            velo_cat_num_30_days            = dto.velo_cat_num_30_days or 0,
            velo_cat_name_30_days           = dto.velo_cat_name_30_days or "",
            best_power_5s_watts             = dto.best_power_5s_watts or 0.0,
            best_power_15s_watts            = dto.best_power_15s_watts or 0.0,
            best_power_30s_watts            = dto.best_power_30s_watts or 0.0,
            best_power_60s_watts            = dto.best_power_60s_watts or 0.0,
            best_power_180s_watts           = dto.best_power_180s_watts or 0.0,
            best_power_300s_watts           = dto.best_power_300s_watts or 0.0,
            best_power_600s_watts           = dto.best_power_600s_watts or 0.0,
            best_power_720s_watts           = dto.best_power_720s_watts or 0.0,
            best_power_900s_watts           = dto.best_power_900s_watts or 0.0,
            best_power_1200s_watts          = dto.best_power_1200s_watts or 0.0,
            best_power_1800s_watts          = dto.best_power_1800s_watts or 0.0,
            best_power_2400s_watts          = dto.best_power_2400s_watts or 0.0,
            endurance_curve_coefficient = dto.endurance_curve_coefficient or 0.0,
            endurance_curve_exponent    = dto.endurance_curve_exponent or 0.0,
        )
        # fmt: on

    @staticmethod
    def from_data_transfer_objects(
        dtos: Sequence[RiderRegressionInputsDTO | None] | None,
    ) -> list["RiderRegressionInputsItem"]:
        if dtos is None:
            return []
        return [RiderRegressionInputsItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]

    @staticmethod
    def to_data_transfer_object(item: "RiderRegressionInputsItem") -> RiderRegressionInputsDTO:
        # fmt: off
        return RiderRegressionInputsDTO(
            zwift_id                        = item.zwift_id,
            name                            = item.name,
            gender                          = item.gender,
            weight_kg                       = item.weight_kg,
            height_cm                       = item.height_cm,
            age_years                       = item.age_years,
            zwift_racing_score              = item.zwift_racing_score,
            zwift_cat_open                  = item.zwift_cat_open,
            zwift_ftp_watts                 = item.zwift_ftp_watts,
            curvefit_60_min_watts           = item.curvefit_60_min_watts,
            curvefit_40_min_watts           = item.curvefit_40_min_watts,
            zwiftpower_ftp_watts            = item.zwiftpower_ftp_watts,
            velo_rating_30_days             = item.velo_rating_30_days,
            velo_cat_num_30_days            = item.velo_cat_num_30_days,
            velo_cat_name_30_days           = item.velo_cat_name_30_days,
            best_power_5s_watts             = item.best_power_5s_watts,
            best_power_15s_watts            = item.best_power_15s_watts,
            best_power_30s_watts            = item.best_power_30s_watts,
            best_power_60s_watts            = item.best_power_60s_watts,
            best_power_180s_watts           = item.best_power_180s_watts,
            best_power_300s_watts           = item.best_power_300s_watts,
            best_power_600s_watts           = item.best_power_600s_watts,
            best_power_720s_watts           = item.best_power_720s_watts,
            best_power_900s_watts           = item.best_power_900s_watts,
            best_power_1200s_watts          = item.best_power_1200s_watts,
            best_power_1800s_watts          = item.best_power_1800s_watts,
            best_power_2400s_watts          = item.best_power_2400s_watts,
            endurance_curve_coefficient = item.endurance_curve_coefficient,
            endurance_curve_exponent    = item.endurance_curve_exponent,
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(
        items: Sequence["RiderRegressionInputsItem | None"] | None,
    ) -> list[RiderRegressionInputsDTO]:
        if items is None:
            return []
        return [RiderRegressionInputsItem.to_data_transfer_object(item) for item in items if item is not None]
