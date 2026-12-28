from collections.abc import Sequence
from dataclasses import dataclass, field

from rider_stats_item import RiderStatsItem
from route_dto import RouteDTO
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
    def from_dataTransferObject(dto: RouteDTO | None) -> "RouteItem":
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
            route_segments    = RouteSegmentItem.from_dataTransferObjects(dto.route_segments),
        )
        # fmt: on

    @staticmethod
    def to_dataTransferObject(item: "RouteItem | None") -> RouteDTO:
        if item is None:
            return RouteDTO()
        # fmt: off
        return RouteDTO(
            route_name        = item.route_name,
            zwift_world_name  = item.zwift_world_name,
            route_description = item.route_description,
            route_lead_in_km  = item.route_lead_in_km,
            route_length_km   = item.route_length_km,
            route_elevation_m = item.route_elevation_m,
            route_segments    = RouteSegmentItem.to_dataTransferObjects(item.route_segments),
        )
        # fmt: on

    @staticmethod
    def to_dataTransferObjects(items: Sequence["RouteItem | None"] | None) -> list[RouteDTO]:
        if items is None:
            return []
        return [RouteItem.to_dataTransferObject(item) for item in items if item is not None]

    @staticmethod
    def from_dataTransferObjects(dtos: Sequence[RouteDTO | None] | None) -> list["RouteItem"]:
        if dtos is None:
            return []
        return [RouteItem.from_dataTransferObject(dto) for dto in dtos if dto is not None]

    @staticmethod
    def populate_riderStatsItem_with_routeItem(
        route_item: "RouteItem", rider_stats_item: RiderStatsItem
    ) -> RiderStatsItem:
        # fmt: off
        rider_stats_item.route_name             = route_item.route_name
        rider_stats_item.route_zwift_world_name = route_item.zwift_world_name
        rider_stats_item.route_description      = route_item.route_description
        rider_stats_item.route_lead_in_km       = route_item.route_lead_in_km
        rider_stats_item.route_length_km        = route_item.route_length_km
        rider_stats_item.route_elevation_m      = route_item.route_elevation_m
        # fmt: on
        return rider_stats_item
