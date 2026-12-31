from collections.abc import Sequence
from dataclasses import dataclass, field

from zwift_id_base import ZwiftIdBase
from zwift_rider_profile_dto import CompetitionMetricsDTO, ZwiftRiderProfileDTO


@dataclass
class CompetitionMetricsItem:
    zwift_racing_score: float = 0.0  # Racing score of the rider
    zwift_category_open: str = ""  # Zwift racing category in the open (mixed) class, e.g. A, B, C, D
    zwift_category_women: str = ""  # Zwift racing category in the women's class

    @staticmethod
    def from_data_transfer_object(dto: CompetitionMetricsDTO | None) -> "CompetitionMetricsItem":
        if dto is None:
            return CompetitionMetricsItem()
        # fmt: off
        return CompetitionMetricsItem(
            zwift_racing_score   = dto.zwift_racing_score or 0.0,
            zwift_category_open  = dto.zwift_category_open or "",
            zwift_category_women = dto.zwift_category_women or "",
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_object(item: "CompetitionMetricsItem | None") -> CompetitionMetricsDTO:
        if item is None:
            return CompetitionMetricsDTO()
        # fmt: off
        return CompetitionMetricsDTO(
            zwift_racing_score   = item.zwift_racing_score,
            zwift_category_open  = item.zwift_category_open,
            zwift_category_women = item.zwift_category_women,
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(
        items: Sequence["CompetitionMetricsItem | None"] | None,
    ) -> list[CompetitionMetricsDTO]:
        if items is None:
            return []
        return [CompetitionMetricsItem.to_data_transfer_object(item) for item in items if item is not None]

    @staticmethod
    def from_data_transfer_objects(
        dtos: Sequence[CompetitionMetricsDTO | None] | None,
    ) -> list["CompetitionMetricsItem"]:
        if dtos is None:
            return []
        return [CompetitionMetricsItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]


@dataclass
class ZwiftRiderProfileItem(ZwiftIdBase):
    first_name: str = ""
    last_name: str = ""
    country_code3: str = ""
    is_male: bool = False
    age_years: float = 0.0
    height_mm: float = 0.0
    weight_grams: float = 0.0
    ftp_on_zwift: float = 0.0
    achievement_level: int = 0
    competition_metrics: CompetitionMetricsItem = field(default_factory=CompetitionMetricsItem)

    @staticmethod
    def from_data_transfer_object(dto: ZwiftRiderProfileDTO | None) -> "ZwiftRiderProfileItem":
        if dto is None:
            return ZwiftRiderProfileItem()

        # fmt: off
        return ZwiftRiderProfileItem(
            zwift_id            = dto.zwift_id or "",
            first_name          = dto.first_name or "",
            last_name           = dto.last_name or "",
            country_code3       = dto.country_code3 or "",
            is_male             = dto.is_male if dto.is_male is not None else False,
            age_years           = dto.age_years or 0.0,
            height_mm           = dto.height_mm or 0.0,
            weight_grams        = dto.weight_grams or 0.0,
            ftp_on_zwift        = dto.ftp_on_zwift or 0.0,
            achievement_level   = dto.achievement_level or 0,
            competition_metrics = CompetitionMetricsItem.from_data_transfer_object(dto.competition_metrics),
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_object(item: "ZwiftRiderProfileItem | None") -> ZwiftRiderProfileDTO:
        if item is None:
            return ZwiftRiderProfileDTO()
        # fmt: off
        return ZwiftRiderProfileDTO(
            zwift_id            = item.zwift_id,
            first_name          = item.first_name,
            last_name           = item.last_name,
            country_code3       = item.country_code3,
            is_male             = item.is_male,
            age_years           = item.age_years,
            height_mm           = item.height_mm,
            weight_grams        = item.weight_grams,
            ftp_on_zwift        = item.ftp_on_zwift,
            achievement_level   = item.achievement_level,
            competition_metrics = CompetitionMetricsItem.to_data_transfer_object(item.competition_metrics),
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(items: Sequence["ZwiftRiderProfileItem | None"] | None) -> list[ZwiftRiderProfileDTO]:
        if items is None:
            return []
        return [ZwiftRiderProfileItem.to_data_transfer_object(item) for item in items if item is not None]

    @staticmethod
    def from_data_transfer_objects(dtos: Sequence[ZwiftRiderProfileDTO | None] | None) -> list["ZwiftRiderProfileItem"]:
        if dtos is None:
            return []
        return [ZwiftRiderProfileItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]
