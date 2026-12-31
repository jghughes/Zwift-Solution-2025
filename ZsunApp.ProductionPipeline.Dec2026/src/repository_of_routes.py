from copy import deepcopy
from typing import ClassVar

from route_item import RouteItem
from route_segment_item import RouteSegmentItem


class RepositoryOfRoutes:
    """
    Static repository of hardcoded Zwift RouteItems, keyed by route name.

    Attributes:
        _routes_as_dict (dict[str, RouteItem]):
            Maps route names to their corresponding RouteItem.

    Methods:
        get_route_items_by_route_name():
            Returns a deep copy of the dictionary of all routes.
        get_route_item(route_name):
            Returns a deep copy of the RouteItem for the given route name, or raises ValueError if not found.
    """

    # fmt: off
    _routes_as_dict: ClassVar[dict[str, RouteItem]] = {
        "Template": RouteItem(
            route_name        = "name",
            zwift_world_name  = "world",
            route_description = "description",
            route_length_km   = 0.0,
            route_elevation_m = 0,
            route_lead_in_km  = 0.0,
            route_segments    = [
                RouteSegmentItem(
                    segment_description="minus 16% segment", segment_length_km=0.0, segment_slope_percent=-16.0
                ),
                RouteSegmentItem(
                    segment_description="minus 15% segment", segment_length_km=0.0, segment_slope_percent=-15.0
                ),
                RouteSegmentItem(
                    segment_description="minus 14% segment", segment_length_km=0.0, segment_slope_percent=-14.0
                ),
                RouteSegmentItem(
                    segment_description="minus 13% segment", segment_length_km=0.0, segment_slope_percent=-13.0
                ),
                RouteSegmentItem(
                    segment_description="minus 12% segment", segment_length_km=0.0, segment_slope_percent=-12.0
                ),
                RouteSegmentItem(
                    segment_description="minus 11% segment", segment_length_km=0.0, segment_slope_percent=-11.0
                ),
                RouteSegmentItem(
                    segment_description="minus 10% segment", segment_length_km=0.0, segment_slope_percent=-10.0
                ),
                RouteSegmentItem(segment_description="minus 9% segment", segment_length_km=0.0, segment_slope_percent=-9.0),
                RouteSegmentItem(segment_description="minus 8% segment", segment_length_km=0.0, segment_slope_percent=-8.0),
                RouteSegmentItem(segment_description="minus 7% segment", segment_length_km=0.0, segment_slope_percent=-7.0),
                RouteSegmentItem(segment_description="minus 6% segment", segment_length_km=0.0, segment_slope_percent=-6.0),
                RouteSegmentItem(segment_description="minus 5% segment", segment_length_km=0.0, segment_slope_percent=-5.0),
                RouteSegmentItem(segment_description="minus 4% segment", segment_length_km=0.0, segment_slope_percent=-4.0),
                RouteSegmentItem(segment_description="minus 3% segment", segment_length_km=0.0, segment_slope_percent=-3.0),
                RouteSegmentItem(segment_description="minus 2% segment", segment_length_km=0.0, segment_slope_percent=-2.0),
                RouteSegmentItem(segment_description="minus 1% segment", segment_length_km=0.0, segment_slope_percent=-1.0),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=0.0, segment_slope_percent=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.0, segment_slope_percent=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.0, segment_slope_percent=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.0, segment_slope_percent=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.0, segment_slope_percent=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.0, segment_slope_percent=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=0.0, segment_slope_percent=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=0.0, segment_slope_percent=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=0.0, segment_slope_percent=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=0.0, segment_slope_percent=9.0),
                RouteSegmentItem(segment_description="plus 10% segment", segment_length_km=0.0, segment_slope_percent=10.0),
                RouteSegmentItem(segment_description="plus 11% segment", segment_length_km=0.0, segment_slope_percent=11.0),
                RouteSegmentItem(segment_description="plus 12% segment", segment_length_km=0.0, segment_slope_percent=12.0),
                RouteSegmentItem(segment_description="plus 13% segment", segment_length_km=0.0, segment_slope_percent=13.0),
                RouteSegmentItem(segment_description="plus 14% segment", segment_length_km=0.0, segment_slope_percent=14.0),
                RouteSegmentItem(segment_description="plus 15% segment", segment_length_km=0.0, segment_slope_percent=15.0),
                RouteSegmentItem(segment_description="plus 16% segment", segment_length_km=0.0, segment_slope_percent=16.0),
            ],
        ),
        "castle_park_sprint": RouteItem(
            route_name        = "Castle Park Sprint",
            zwift_world_name  = "Watopia",
            route_description = "220m sprint",
            route_length_km   = 0.22,
            route_elevation_m = 0,
            route_lead_in_km  = 0.0,
            route_segments    = [
                RouteSegmentItem(segment_description="sprint", segment_length_km=0.220, segment_slope_percent=-0.4),
            ],
        ),
        "champions_sprint": RouteItem(
            route_name        = "Champions Sprint",
            zwift_world_name  = "Scotland",
            route_description = "200m sprint",
            route_length_km   = 0.2,
            route_elevation_m = 0,
            route_lead_in_km  = 0.0,
            route_segments    = [
                RouteSegmentItem(segment_description="sprint", segment_length_km=0.200, segment_slope_percent=-0.4),
            ],
        ),
        "royal_pump_room": RouteItem(
            route_name        = "Royal Pump Room 8",
            zwift_world_name  = "Yorkshire",
            route_description = "Puncheur",
            route_length_km   = 27.5,
            route_elevation_m = 0,
            route_lead_in_km  = 0.0,
            route_segments    = [
                RouteSegmentItem(segment_description="Yorkshire sprint", segment_length_km=0.400, segment_slope_percent=2.4),
                RouteSegmentItem(
                    segment_description="Yorkshire KOM forward", segment_length_km=1.2, segment_slope_percent=5.5
                ),
                RouteSegmentItem(
                    segment_description="Yorkshire KOM reverse", segment_length_km=1.2, segment_slope_percent=4.0
                ),
            ],
        ),
        "crepe_escape": RouteItem(
            route_name        = "Crepe Escape02",
            zwift_world_name  = "Paris",
            route_description = "one lap",
            route_length_km   = 13.9,
            route_elevation_m = 125,
            route_lead_in_km  = 0.0,
            route_segments    = [
                RouteSegmentItem(segment_description="Montmartre KOM", segment_length_km=1.2, segment_slope_percent=4.2),
            ],
        ),
    }
    # fmt: on

    @staticmethod
    def get_route_items_by_route_name() -> dict[str, RouteItem]:
        return deepcopy(RepositoryOfRoutes._routes_as_dict)

    @staticmethod
    def get_route_item(route_name: str) -> RouteItem:
        if route_name in RepositoryOfRoutes._routes_as_dict:
            return deepcopy(RepositoryOfRoutes._routes_as_dict[route_name])
        else:
            raise ValueError(
                f"Route '{route_name}' not found. Available routes: {list(RepositoryOfRoutes._routes_as_dict.keys())}"
            )
