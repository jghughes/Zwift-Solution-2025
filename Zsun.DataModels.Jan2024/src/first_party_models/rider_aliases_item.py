from collections.abc import Sequence
from dataclasses import dataclass

from rider_aliases_dto import RiderAliasesDto
from zwift_id_base import ZwiftIdBase


@dataclass
class RiderAliasesItem(ZwiftIdBase):
    alias_rider_stats_item: str = ""
    alias_rider_compute_item: str = ""
    zwift_country_code3: str = ""
    alias_zwift_first_name: str = ""
    alias_zwift_last_name: str = ""
    alias_zwiftpower: str = ""
    alias_zwiftracing_app: str = ""

    @staticmethod
    def to_data_transfer_object(item: "RiderAliasesItem | None") -> RiderAliasesDto:
        if item is None:
            return RiderAliasesDto()
        # fmt: off
        return RiderAliasesDto(
            zwift_id                 = item.zwift_id,
            alias_rider_stats_item   = item.alias_rider_stats_item,
            alias_rider_compute_item = item.alias_rider_compute_item,
            zwift_country_code3      = item.zwift_country_code3,
            alias_zwift_first_name   = item.alias_zwift_first_name,
            alias_zwift_last_name    = item.alias_zwift_last_name,
            alias_zwiftpower         = item.alias_zwiftpower,
            alias_zwiftracing_app    = item.alias_zwiftracing_app,
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(items: Sequence["RiderAliasesItem | None"] | None) -> list[RiderAliasesDto]:
        if items is None:
            return []
        return [RiderAliasesItem.to_data_transfer_object(item) for item in items if item is not None]

    @staticmethod
    def from_data_transfer_object(dto: "RiderAliasesDto | None") -> "RiderAliasesItem":
        if dto is None:
            return RiderAliasesItem()
        item = RiderAliasesItem()
        # fmt: off
        item.zwift_id                 = dto.zwift_id
        item.alias_rider_stats_item   = dto.alias_rider_stats_item
        item.alias_rider_compute_item = dto.alias_rider_compute_item
        item.zwift_country_code3      = dto.zwift_country_code3
        item.alias_zwift_first_name   = dto.alias_zwift_first_name
        item.alias_zwift_last_name    = dto.alias_zwift_last_name
        item.alias_zwiftpower         = dto.alias_zwiftpower
        item.alias_zwiftracing_app    = dto.alias_zwiftracing_app
        # fmt: on
        return item

    @staticmethod
    def from_data_transfer_objects(dtos: Sequence[RiderAliasesDto | None] | None) -> list["RiderAliasesItem"]:
        if dtos is None:
            return []
        return [RiderAliasesItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]
