from collections.abc import Sequence
from dataclasses import dataclass, field

from route_dto import RouteDto
from route_segment_item import RouteSegmentItem


@dataclass()
class RouteItem:
    route_name: str = ""
    zwift_world_name: str = ""
    route_description: str = ""
    route_lead_in_km: float = 0.0
    route_length_km: float = 0.0
    route_elevation_m: float = 0.0
    route_segments: list[RouteSegmentItem] = field(default_factory=list)

    @staticmethod
    def from_data_transfer_object(dto: RouteDto | None) -> "RouteItem":
        if dto is None:
            return RouteItem()
        # fmt: off
        return RouteItem(
            route_name        = dto.route_name,
            zwift_world_name  = dto.zwift_world_name,
            route_description = dto.route_description,
            route_lead_in_km  = dto.route_lead_in_km,
            route_length_km   = dto.route_length_km,
            route_elevation_m = dto.route_elevation_m,
            route_segments    = RouteSegmentItem.from_data_transfer_objects(dto.route_segments),
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_object(item: "RouteItem | None") -> RouteDto:
        if item is None:
            return RouteDto()
        # fmt: off
        return RouteDto(
            route_name        = item.route_name,
            zwift_world_name  = item.zwift_world_name,
            route_description = item.route_description,
            route_lead_in_km  = item.route_lead_in_km,
            route_length_km   = item.route_length_km,
            route_elevation_m = item.route_elevation_m,
            route_segments    = RouteSegmentItem.to_data_transfer_objects(item.route_segments),
        )
        # fmt: on

    @staticmethod
    def to_data_transfer_objects(items: Sequence["RouteItem | None"] | None) -> list[RouteDto]:
        if items is None:
            return []
        return [RouteItem.to_data_transfer_object(item) for item in items if item is not None]

    @staticmethod
    def from_data_transfer_objects(dtos: Sequence[RouteDto | None] | None) -> list["RouteItem"]:
        if dtos is None:
            return []
        return [RouteItem.from_data_transfer_object(dto) for dto in dtos if dto is not None]
