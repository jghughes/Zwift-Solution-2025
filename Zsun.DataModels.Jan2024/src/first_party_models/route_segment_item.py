from collections.abc import Sequence
from dataclasses import dataclass

from route_segment_dto import RouteSegmentDTO


@dataclass()
class RouteSegmentItem:
    segment_description: str = ""
    segment_length_km: float = 0.0
    segment_slope_percent: float = 0.0
    calculated_segment_elevation_m: float = 0.0
    calculated_segment_watts: float = 0.0
    calculated_segment_speed_kph: float = 0.0
    calculated_segment_duration_sec: float = float("inf")

    @staticmethod
    def from_data_transfer_object(dto: RouteSegmentDTO | None) -> "RouteSegmentItem":
        if dto is None:
            return RouteSegmentItem()
        # fmt: off
        return RouteSegmentItem(
            segment_description             = dto.segment_description,
            segment_length_km               = dto.segment_length_km,
            segment_slope_percent           = dto.segment_slope_percent,
            calculated_segment_elevation_m  = dto.calculated_segment_elevation_m,
            calculated_segment_watts        = dto.calculated_segment_watts,
            calculated_segment_speed_kph    = dto.calculated_segment_speed_kph,
            calculated_segment_duration_sec = dto.calculated_segment_duration_sec,
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_object(item: "RouteSegmentItem | None") -> RouteSegmentDTO:
        if item is None:
            return RouteSegmentDTO()
        # fmt: off
        return RouteSegmentDTO(
            segment_description             = item.segment_description,
            segment_length_km               = item.segment_length_km,
            segment_slope_percent           = item.segment_slope_percent,
            calculated_segment_elevation_m  = item.calculated_segment_elevation_m,
            calculated_segment_watts        = item.calculated_segment_watts,
            calculated_segment_speed_kph    = item.calculated_segment_speed_kph,
            calculated_segment_duration_sec = item.calculated_segment_duration_sec,
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(items: Sequence["RouteSegmentItem | None"] | None) -> list[RouteSegmentDTO]:
        if items is None:
            return []
        return [RouteSegmentItem.to_data_transfer_object(item) for item in items if item is not None]

    @staticmethod
    def from_data_transfer_objects(dtos: Sequence[RouteSegmentDTO | None] | None) -> list["RouteSegmentItem"]:
        if dtos is None:
            return []
        return [RouteSegmentItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]
