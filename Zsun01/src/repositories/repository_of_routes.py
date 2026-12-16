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
        get_RouteItems_as_dict():
            Returns a deep copy of the dictionary of all routes.
        get_RouteItem(name_as_key):
            Returns a deep copy of the RouteItem for the given route name, or raises ValueError if not found.
    """

    _routes_as_dict: ClassVar[dict[str, RouteItem]] = {
        "Template": RouteItem(
            route_name="name",
            zwift_world_name="world",
            route_description="description",
            route_length_km=0.0,
            route_elevation_m=0,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(
                    segment_description="minus 16% segment", segment_length_km=0.0, segment_slope_pc=-16.0
                ),
                RouteSegmentItem(
                    segment_description="minus 15% segment", segment_length_km=0.0, segment_slope_pc=-15.0
                ),
                RouteSegmentItem(
                    segment_description="minus 14% segment", segment_length_km=0.0, segment_slope_pc=-14.0
                ),
                RouteSegmentItem(
                    segment_description="minus 13% segment", segment_length_km=0.0, segment_slope_pc=-13.0
                ),
                RouteSegmentItem(
                    segment_description="minus 12% segment", segment_length_km=0.0, segment_slope_pc=-12.0
                ),
                RouteSegmentItem(
                    segment_description="minus 11% segment", segment_length_km=0.0, segment_slope_pc=-11.0
                ),
                RouteSegmentItem(
                    segment_description="minus 10% segment", segment_length_km=0.0, segment_slope_pc=-10.0
                ),
                RouteSegmentItem(segment_description="minus 9% segment", segment_length_km=0.0, segment_slope_pc=-9.0),
                RouteSegmentItem(segment_description="minus 8% segment", segment_length_km=0.0, segment_slope_pc=-8.0),
                RouteSegmentItem(segment_description="minus 7% segment", segment_length_km=0.0, segment_slope_pc=-7.0),
                RouteSegmentItem(segment_description="minus 6% segment", segment_length_km=0.0, segment_slope_pc=-6.0),
                RouteSegmentItem(segment_description="minus 5% segment", segment_length_km=0.0, segment_slope_pc=-5.0),
                RouteSegmentItem(segment_description="minus 4% segment", segment_length_km=0.0, segment_slope_pc=-4.0),
                RouteSegmentItem(segment_description="minus 3% segment", segment_length_km=0.0, segment_slope_pc=-3.0),
                RouteSegmentItem(segment_description="minus 2% segment", segment_length_km=0.0, segment_slope_pc=-2.0),
                RouteSegmentItem(segment_description="minus 1% segment", segment_length_km=0.0, segment_slope_pc=-1.0),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=0.0, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.0, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.0, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.0, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.0, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.0, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=0.0, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=0.0, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=0.0, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=0.0, segment_slope_pc=9.0),
                RouteSegmentItem(segment_description="plus 10% segment", segment_length_km=0.0, segment_slope_pc=10.0),
                RouteSegmentItem(segment_description="plus 11% segment", segment_length_km=0.0, segment_slope_pc=11.0),
                RouteSegmentItem(segment_description="plus 12% segment", segment_length_km=0.0, segment_slope_pc=12.0),
                RouteSegmentItem(segment_description="plus 13% segment", segment_length_km=0.0, segment_slope_pc=13.0),
                RouteSegmentItem(segment_description="plus 14% segment", segment_length_km=0.0, segment_slope_pc=14.0),
                RouteSegmentItem(segment_description="plus 15% segment", segment_length_km=0.0, segment_slope_pc=15.0),
                RouteSegmentItem(segment_description="plus 16% segment", segment_length_km=0.0, segment_slope_pc=16.0),
            ],
        ),
        "jwb_sprint": RouteItem(
            route_name="JWB_ Sprint",
            zwift_world_name="Watopia",
            route_description="360m sprint",
            route_length_km=0.36,
            route_elevation_m=0,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(segment_description="sprint", segment_length_km=0.36, segment_slope_pc=-0.0),
            ],
        ),
        "champions_sprint": RouteItem(
            route_name="Champions_ Sprint",
            zwift_world_name="Scotland",
            route_description="200m sprint",
            route_length_km=0.2,
            route_elevation_m=0,
            route_lead_in_km=0.0,
            route_segments=[
                # RouteSegmentItem(segment_description="lead-in", segment_length_km=0.250, segment_slope_pc=-0.0),
                RouteSegmentItem(segment_description="sprint", segment_length_km=0.200, segment_slope_pc=-0.4),
            ],
        ),
        "montmartre": RouteItem(
            route_name="Montmartre",
            zwift_world_name="Paris",
            route_description="KOM",
            route_length_km=1.2,
            route_elevation_m=0,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(segment_description="segment 3", segment_length_km=0.3, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="segment 4", segment_length_km=0.5, segment_slope_pc=7.0),
            ],
        ),
        "royal_pump_room": RouteItem(
            route_name="Royal Pump Room 8",
            zwift_world_name="Yorkshire",
            route_description="Puncheur",
            route_length_km=27.5,
            route_elevation_m=0,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(segment_description="Yorkshire sprint", segment_length_km=0.400, segment_slope_pc=2.4),
                RouteSegmentItem(
                    segment_description="Yorkshire KOM forward", segment_length_km=1.2, segment_slope_pc=5.5
                ),
                RouteSegmentItem(
                    segment_description="Yorkshire KOM reverse", segment_length_km=1.2, segment_slope_pc=4.0
                ),
            ],
        ),
        "crepe_escape02": RouteItem(
            route_name="Crepe Escape02",
            zwift_world_name="Paris",
            route_description="one lap",
            route_length_km=13.9,
            route_elevation_m=125,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(segment_description="Montmartre KOM", segment_length_km=1.2, segment_slope_pc=4.2),
            ],
        ),
        "crepe_escape": RouteItem(
            route_name="Crepe Escape",
            zwift_world_name="Paris",
            route_description="one lap (per VeloViewer histogram)",
            route_length_km=13.9,
            route_elevation_m=125,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(
                    segment_description="minus 6% segment", segment_length_km=0.127, segment_slope_pc=-6.0
                ),
                RouteSegmentItem(
                    segment_description="minus 5% segment", segment_length_km=0.278, segment_slope_pc=-5.0
                ),
                RouteSegmentItem(
                    segment_description="minus 4% segment", segment_length_km=0.361, segment_slope_pc=-4.0
                ),
                RouteSegmentItem(
                    segment_description="minus 3% segment", segment_length_km=0.621, segment_slope_pc=-3.0
                ),
                RouteSegmentItem(
                    segment_description="minus 2% segment", segment_length_km=1.227, segment_slope_pc=-2.0
                ),
                RouteSegmentItem(
                    segment_description="minus 1% segment", segment_length_km=2.227, segment_slope_pc=-1.0
                ),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=7.257, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=2.041, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.840, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.600, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.136, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.149, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=0.231, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=0.272, segment_slope_pc=7.0),
            ],
        ),
        "avon_flyer": RouteItem(
            route_name="Avon Flyer",
            zwift_world_name="New York",
            route_description="four laps",
            route_length_km=13.36,
            route_elevation_m=58,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(
                    segment_description="minus 2% segment", segment_length_km=0.725, segment_slope_pc=-2.0
                ),
                RouteSegmentItem(
                    segment_description="minus 1% segment", segment_length_km=0.601, segment_slope_pc=-1.0
                ),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=1.048, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.351, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.067, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.079, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.295, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.72, segment_slope_pc=5.0),
                RouteSegmentItem(
                    segment_description="minus 2% segment", segment_length_km=0.725, segment_slope_pc=-2.0
                ),
                RouteSegmentItem(
                    segment_description="minus 1% segment", segment_length_km=0.601, segment_slope_pc=-1.0
                ),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=1.048, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.351, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.067, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.079, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.295, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.72, segment_slope_pc=5.0),
                RouteSegmentItem(
                    segment_description="minus 2% segment", segment_length_km=0.725, segment_slope_pc=-2.0
                ),
                RouteSegmentItem(
                    segment_description="minus 1% segment", segment_length_km=0.601, segment_slope_pc=-1.0
                ),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=1.048, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.351, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.067, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.079, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.295, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.72, segment_slope_pc=5.0),
            ],
        ),
        "fuego_flats_sprint_reverse": RouteItem(
            route_name="Fuego Flats",
            zwift_world_name="Watopia",
            route_description="sprint segment",
            route_length_km=7.1,
            route_elevation_m=0,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=7.1, segment_slope_pc=0.0),
            ],
        ),
        "three_sisters": RouteItem(
            route_name="Three Sisters",
            zwift_world_name="Watopia",
            route_description="hilly KOM, Epic KOM, and Radio Tower KOM",
            route_length_km=21.30,
            route_elevation_m=769,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(segment_description="minus 1% segment", segment_length_km=0.0, segment_slope_pc=-1.0),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=0.021, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.023, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.038, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.142, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.036, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.063, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=0.221, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=0.256, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=0.100, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=0.0, segment_slope_pc=9.0),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=8.00, segment_slope_pc=0.0),
                RouteSegmentItem(
                    segment_description="minus 9% segment", segment_length_km=0.103, segment_slope_pc=-9.0
                ),
                RouteSegmentItem(
                    segment_description="minus 8% segment", segment_length_km=0.123, segment_slope_pc=-8.0
                ),
                RouteSegmentItem(
                    segment_description="minus 7% segment", segment_length_km=0.090, segment_slope_pc=-7.0
                ),
                RouteSegmentItem(
                    segment_description="minus 6% segment", segment_length_km=0.049, segment_slope_pc=-6.0
                ),
                RouteSegmentItem(
                    segment_description="minus 5% segment", segment_length_km=0.043, segment_slope_pc=-5.0
                ),
                RouteSegmentItem(
                    segment_description="minus 4% segment", segment_length_km=0.114, segment_slope_pc=-4.0
                ),
                RouteSegmentItem(
                    segment_description="minus 3% segment", segment_length_km=0.109, segment_slope_pc=-3.0
                ),
                RouteSegmentItem(
                    segment_description="minus 2% segment", segment_length_km=0.090, segment_slope_pc=-2.0
                ),
                RouteSegmentItem(
                    segment_description="minus 1% segment", segment_length_km=0.090, segment_slope_pc=-1.0
                ),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=0.439, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.173, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.311, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=1.635, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.830, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=1.143, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=2.766, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=1.099, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=0.207, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=0.0, segment_slope_pc=9.0),
                RouteSegmentItem(segment_description="minus 2% segment", segment_length_km=0.0, segment_slope_pc=-2.0),
                RouteSegmentItem(segment_description="minus 1% segment", segment_length_km=0.0, segment_slope_pc=-1.0),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=0.0, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.0, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.028, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.006, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.019, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.012, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=0.009, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=0.015, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=0.014, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=0.013, segment_slope_pc=9.0),
                RouteSegmentItem(
                    segment_description="plus 10% segment", segment_length_km=0.025, segment_slope_pc=10.0
                ),
                RouteSegmentItem(
                    segment_description="plus 11% segment", segment_length_km=0.031, segment_slope_pc=11.0
                ),
                RouteSegmentItem(
                    segment_description="plus 12% segment", segment_length_km=0.109, segment_slope_pc=12.0
                ),
                RouteSegmentItem(
                    segment_description="plus 13% segment", segment_length_km=0.159, segment_slope_pc=13.0
                ),
                RouteSegmentItem(
                    segment_description="plus 14% segment", segment_length_km=0.428, segment_slope_pc=14.0
                ),
                RouteSegmentItem(
                    segment_description="plus 15% segment", segment_length_km=0.194, segment_slope_pc=15.0
                ),
                RouteSegmentItem(
                    segment_description="plus 16% segment", segment_length_km=0.079, segment_slope_pc=16.0
                ),
            ],
        ),
        "hilly_kom": RouteItem(
            route_name="Hilly KOM",
            zwift_world_name="Watopia",
            route_description="Zwift",
            route_length_km=0.9,
            route_elevation_m=50,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(segment_description="minus 1% segment", segment_length_km=0.0, segment_slope_pc=-1.0),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=0.021, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.023, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.038, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.142, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.036, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.063, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=0.221, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=0.256, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=0.100, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=0.0, segment_slope_pc=9.0),
            ],
        ),
        "three_sisters_flat_section": RouteItem(
            route_name="Three Sisters Flat Section",
            zwift_world_name="Watopia",
            route_description="Zwift",
            route_length_km=8.00,
            route_elevation_m=0.0,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=8.00, segment_slope_pc=0.0),
            ],
        ),
        "epic_kom": RouteItem(
            route_name="Epic KOM",
            zwift_world_name="Watopia",
            route_description="ZWIFT",
            route_length_km=9.4,
            route_elevation_m=415,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(
                    segment_description="minus 9% segment", segment_length_km=0.103, segment_slope_pc=-9.0
                ),
                RouteSegmentItem(
                    segment_description="minus 8% segment", segment_length_km=0.123, segment_slope_pc=-8.0
                ),
                RouteSegmentItem(
                    segment_description="minus 7% segment", segment_length_km=0.090, segment_slope_pc=-7.0
                ),
                RouteSegmentItem(
                    segment_description="minus 6% segment", segment_length_km=0.049, segment_slope_pc=-6.0
                ),
                RouteSegmentItem(
                    segment_description="minus 5% segment", segment_length_km=0.043, segment_slope_pc=-5.0
                ),
                RouteSegmentItem(
                    segment_description="minus 4% segment", segment_length_km=0.114, segment_slope_pc=-4.0
                ),
                RouteSegmentItem(
                    segment_description="minus 3% segment", segment_length_km=0.109, segment_slope_pc=-3.0
                ),
                RouteSegmentItem(
                    segment_description="minus 2% segment", segment_length_km=0.090, segment_slope_pc=-2.0
                ),
                RouteSegmentItem(
                    segment_description="minus 1% segment", segment_length_km=0.090, segment_slope_pc=-1.0
                ),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=0.439, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.173, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.311, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=1.635, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.830, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=1.143, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=2.766, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=1.099, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=0.207, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=0.0, segment_slope_pc=9.0),
            ],
        ),
        "radio_tower": RouteItem(
            route_name="Radio Tower KOM",
            zwift_world_name="Watopia",
            route_description="Zwift",
            route_length_km=1.2,
            route_elevation_m=150,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(segment_description="minus 2% segment", segment_length_km=0.0, segment_slope_pc=-2.0),
                RouteSegmentItem(segment_description="minus 1% segment", segment_length_km=0.0, segment_slope_pc=-1.0),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=0.0, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.0, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.028, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.006, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.019, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.012, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=0.009, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=0.015, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=0.014, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=0.013, segment_slope_pc=9.0),
                RouteSegmentItem(
                    segment_description="plus 10% segment", segment_length_km=0.025, segment_slope_pc=10.0
                ),
                RouteSegmentItem(
                    segment_description="plus 11% segment", segment_length_km=0.031, segment_slope_pc=11.0
                ),
                RouteSegmentItem(
                    segment_description="plus 12% segment", segment_length_km=0.109, segment_slope_pc=12.0
                ),
                RouteSegmentItem(
                    segment_description="plus 13% segment", segment_length_km=0.159, segment_slope_pc=13.0
                ),
                RouteSegmentItem(
                    segment_description="plus 14% segment", segment_length_km=0.428, segment_slope_pc=14.0
                ),
                RouteSegmentItem(
                    segment_description="plus 15% segment", segment_length_km=0.194, segment_slope_pc=15.0
                ),
                RouteSegmentItem(
                    segment_description="plus 16% segment", segment_length_km=0.079, segment_slope_pc=16.0
                ),
            ],
        ),
        "Alpe_d_huez": RouteItem(
            route_name="Alpe d'Huez",
            zwift_world_name="Watopia",
            route_description="Alpe du Zwift KOM",
            route_length_km=12.2,
            route_elevation_m=1035.0,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.05, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.12, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.57, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=0.70, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=1.26, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=2.47, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=3.69, segment_slope_pc=9.0),
                RouteSegmentItem(segment_description="plus 10% segment", segment_length_km=1.94, segment_slope_pc=10.0),
                RouteSegmentItem(segment_description="plus 11% segment", segment_length_km=1.24, segment_slope_pc=11.0),
                RouteSegmentItem(segment_description="plus 12% segment", segment_length_km=0.08, segment_slope_pc=12.0),
            ],
        ),
        "Croix_de_fer": RouteItem(
            route_name="Col de la Croix de Fer",
            zwift_world_name="climb portal",
            route_description="description",
            route_length_km=27.9,
            route_elevation_m=1459.0,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(
                    segment_description="minus 15% segment", segment_length_km=0.104, segment_slope_pc=-15.0
                ),
                RouteSegmentItem(
                    segment_description="minus 14% segment", segment_length_km=0.070, segment_slope_pc=-14.0
                ),
                RouteSegmentItem(
                    segment_description="minus 13% segment", segment_length_km=0.066, segment_slope_pc=-13.0
                ),
                RouteSegmentItem(
                    segment_description="minus 12% segment", segment_length_km=0.145, segment_slope_pc=-12.0
                ),
                RouteSegmentItem(
                    segment_description="minus 11% segment", segment_length_km=0.205, segment_slope_pc=-11.0
                ),
                RouteSegmentItem(
                    segment_description="minus 10% segment", segment_length_km=0.150, segment_slope_pc=-10.0
                ),
                RouteSegmentItem(
                    segment_description="minus 9% segment", segment_length_km=0.145, segment_slope_pc=-9.0
                ),
                RouteSegmentItem(
                    segment_description="minus 8% segment", segment_length_km=0.158, segment_slope_pc=-8.0
                ),
                RouteSegmentItem(
                    segment_description="minus 7% segment", segment_length_km=0.421, segment_slope_pc=-7.0
                ),
                RouteSegmentItem(
                    segment_description="minus 6% segment", segment_length_km=0.381, segment_slope_pc=-6.0
                ),
                RouteSegmentItem(
                    segment_description="minus 5% segment", segment_length_km=0.537, segment_slope_pc=-5.0
                ),
                RouteSegmentItem(
                    segment_description="minus 4% segment", segment_length_km=0.635, segment_slope_pc=-4.0
                ),
                RouteSegmentItem(
                    segment_description="minus 3% segment", segment_length_km=0.547, segment_slope_pc=-3.0
                ),
                RouteSegmentItem(
                    segment_description="minus 2% segment", segment_length_km=0.461, segment_slope_pc=-2.0
                ),
                RouteSegmentItem(
                    segment_description="minus 1% segment", segment_length_km=0.797, segment_slope_pc=-1.0
                ),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=1.224, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.970, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.626, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.860, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=1.279, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=1.546, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=2.624, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=3.430, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=2.893, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=2.817, segment_slope_pc=9.0),
                RouteSegmentItem(
                    segment_description="plus 10% segment", segment_length_km=2.440, segment_slope_pc=10.0
                ),
                RouteSegmentItem(
                    segment_description="plus 11% segment", segment_length_km=1.071, segment_slope_pc=11.0
                ),
                RouteSegmentItem(
                    segment_description="plus 12% segment", segment_length_km=0.600, segment_slope_pc=12.0
                ),
                RouteSegmentItem(
                    segment_description="plus 13% segment", segment_length_km=0.407, segment_slope_pc=13.0
                ),
            ],
        ),
        "Glandon": RouteItem(
            route_name="Col du Glandon",
            zwift_world_name="n/a",
            route_description="Col du Glandon from La Chambre",
            route_length_km=20.9,
            route_elevation_m=1474,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=20.9, segment_slope_pc=7.0),
            ],
        ),
        "Telegraphe": RouteItem(
            route_name="Col du Telegraphe",
            zwift_world_name="climb portal",
            route_description="description",
            route_length_km=12.0,
            route_elevation_m=634,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(
                    segment_description="minus 1% segment", segment_length_km=0.048, segment_slope_pc=-1.0
                ),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=0.082, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.00, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.063, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.128, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.613, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=1.151, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=2.686, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=2.893, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=2.670, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=1.383, segment_slope_pc=9.0),
                RouteSegmentItem(
                    segment_description="plus 10% segment", segment_length_km=0.284, segment_slope_pc=10.0
                ),
                RouteSegmentItem(
                    segment_description="plus 11% segment", segment_length_km=0.108, segment_slope_pc=11.0
                ),
            ],
        ),
        "Galibier_valloire": RouteItem(
            route_name="Galibier Valloire",
            zwift_world_name="climb portal",
            route_description="Galibier from summit of Telegraphe",
            route_length_km=18.4,
            route_elevation_m=1247,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(
                    segment_description="minus 1% segment", segment_length_km=0.056, segment_slope_pc=-1.0
                ),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=0.339, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.466, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.788, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=1.026, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=1.355, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=1.263, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=1.541, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=3.198, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=3.751, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=2.474, segment_slope_pc=9.0),
                RouteSegmentItem(
                    segment_description="plus 10% segment", segment_length_km=1.880, segment_slope_pc=10.0
                ),
                RouteSegmentItem(
                    segment_description="plus 11% segment", segment_length_km=0.177, segment_slope_pc=11.0
                ),
                RouteSegmentItem(
                    segment_description="plus 12% segment", segment_length_km=0.063, segment_slope_pc=12.0
                ),
            ],
        ),
        "Galibier_lauteret": RouteItem(
            route_name="Galibier",
            zwift_world_name="climb portal",
            route_description="Col du Galibier from Col du Lauteret (south side)",
            route_length_km=8.6,
            route_elevation_m=578,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.259, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.285, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=1.20, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=2.27, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=2.08, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=1.84, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=0.43, segment_slope_pc=9.0),
                RouteSegmentItem(segment_description="plus 10% segment", segment_length_km=0.19, segment_slope_pc=10.0),
                RouteSegmentItem(
                    segment_description="plus 11% segment", segment_length_km=0.134, segment_slope_pc=11.0
                ),
            ],
        ),
        "Madeleine": RouteItem(
            route_name="Col de la Madeleine",
            zwift_world_name="climb portal",
            route_description="Col de la Madeleine climb",
            route_length_km=14.3,
            route_elevation_m=1118.0,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.062, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.078, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.071, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.069, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.364, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=1.293, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=2.830, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=5.329, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=3.229, segment_slope_pc=9.0),
                RouteSegmentItem(
                    segment_description="plus 10% segment", segment_length_km=0.915, segment_slope_pc=10.0
                ),
            ],
        ),
        "Dummy_Descent": RouteItem(
            route_name="dummy descent",
            zwift_world_name="fantasy",
            route_description="4k descent @ -16%",
            route_length_km=4.0,
            route_elevation_m=-200.0,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(
                    segment_description="minus 16% segment", segment_length_km=4.0, segment_slope_pc=-16.0
                ),
            ],
        ),
        "Tempus_Fugit": RouteItem(
            route_name="Tempus Fugit",
            zwift_world_name="Watopia",
            route_description="A flat, fast route. Ideal for TT efforts.",
            route_length_km=17.3,
            route_elevation_m=103.0,
            route_lead_in_km=2.3,
            route_segments=[
                RouteSegmentItem(
                    segment_description="minus 2% segment", segment_length_km=0.129, segment_slope_pc=-2.0
                ),
                RouteSegmentItem(
                    segment_description="minus 1% segment", segment_length_km=1.520, segment_slope_pc=-1.0
                ),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=14.0, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=1.484, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.15, segment_slope_pc=2.0),
            ],
        ),
        "The_Grade_KOM": RouteItem(
            route_name="The Grade KOM",
            zwift_world_name="Watopia",
            route_description="The Grade KOM (for FTP testing)",
            route_length_km=3.52,
            route_elevation_m=305,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(
                    segment_description="minus 1% segment", segment_length_km=0.010, segment_slope_pc=-1.0
                ),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=0.156, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.054, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.053, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.047, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.075, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.096, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=0.187, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=0.213, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=0.195, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=0.451, segment_slope_pc=9.0),
                RouteSegmentItem(segment_description="plus 10% segment", segment_length_km=1.25, segment_slope_pc=10.0),
                RouteSegmentItem(
                    segment_description="plus 11% segment", segment_length_km=0.528, segment_slope_pc=11.0
                ),
                RouteSegmentItem(
                    segment_description="plus 12% segment", segment_length_km=0.112, segment_slope_pc=12.0
                ),
                RouteSegmentItem(
                    segment_description="plus 13% segment", segment_length_km=0.093, segment_slope_pc=13.0
                ),
            ],
        ),
        "The_Grade_KOM_v2": RouteItem(
            route_name="The Grade KOM v2",
            zwift_world_name="Watopia",
            route_description="steady climb",
            route_length_km=3.52,
            route_elevation_m=305,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(
                    segment_description="minus 1% segment", segment_length_km=0.010, segment_slope_pc=-1.0
                ),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=0.156, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.054, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.053, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.047, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.075, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.096, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=0.187, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=0.213, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=0.195, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=0.451, segment_slope_pc=9.0),
                RouteSegmentItem(segment_description="plus 10% segment", segment_length_km=1.25, segment_slope_pc=10.0),
                RouteSegmentItem(
                    segment_description="plus 11% segment", segment_length_km=0.528, segment_slope_pc=11.0
                ),
                RouteSegmentItem(
                    segment_description="plus 12% segment", segment_length_km=0.112, segment_slope_pc=12.0
                ),
                RouteSegmentItem(
                    segment_description="plus 13% segment", segment_length_km=0.093, segment_slope_pc=13.0
                ),
            ],
        ),
        "Alto_de_Patios": RouteItem(
            route_name="Alto de Patios",
            zwift_world_name="Climb Portal",
            route_description="Alto de Patios",
            route_length_km=5.9,
            route_elevation_m=377,
            route_lead_in_km=0.0,
            route_segments=[
                RouteSegmentItem(
                    segment_description="minus 8% segment", segment_length_km=0.032, segment_slope_pc=-8.0
                ),
                RouteSegmentItem(
                    segment_description="minus 7% segment", segment_length_km=0.025, segment_slope_pc=-7.0
                ),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.109, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.205, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.226, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.801, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=1.727, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=1.480, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=0.623, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=0.132, segment_slope_pc=9.0),
            ],
        ),
        "Oh_Hill_No": RouteItem(
            route_name="Oh Hill No",
            zwift_world_name="Watopia",
            route_description="Oh Hill No (for FTP testing)",
            route_length_km=7.9,
            route_elevation_m=306,
            route_lead_in_km=0.2,
            route_segments=[
                RouteSegmentItem(
                    segment_description="minus 12% segment", segment_length_km=0.356, segment_slope_pc=-12.0
                ),
                RouteSegmentItem(
                    segment_description="minus 11% segment", segment_length_km=0.185, segment_slope_pc=-11.0
                ),
                RouteSegmentItem(
                    segment_description="minus 10% segment", segment_length_km=1.575, segment_slope_pc=-10.0
                ),
                RouteSegmentItem(
                    segment_description="minus 9% segment", segment_length_km=0.266, segment_slope_pc=-9.0
                ),
                RouteSegmentItem(
                    segment_description="minus 8% segment", segment_length_km=0.176, segment_slope_pc=-8.0
                ),
                RouteSegmentItem(
                    segment_description="minus 7% segment", segment_length_km=0.328, segment_slope_pc=-7.0
                ),
                RouteSegmentItem(
                    segment_description="minus 6% segment", segment_length_km=0.137, segment_slope_pc=-6.0
                ),
                RouteSegmentItem(
                    segment_description="minus 5% segment", segment_length_km=0.127, segment_slope_pc=-5.0
                ),
                RouteSegmentItem(
                    segment_description="minus 4% segment", segment_length_km=0.052, segment_slope_pc=-4.0
                ),
                RouteSegmentItem(
                    segment_description="minus 3% segment", segment_length_km=0.055, segment_slope_pc=-3.0
                ),
                RouteSegmentItem(
                    segment_description="minus 2% segment", segment_length_km=0.066, segment_slope_pc=-2.0
                ),
                RouteSegmentItem(
                    segment_description="minus 1% segment", segment_length_km=0.106, segment_slope_pc=-1.0
                ),
                RouteSegmentItem(segment_description="level 0% segment", segment_length_km=0.954, segment_slope_pc=0.0),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=0.084, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=0.062, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.055, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=0.071, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.113, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=0.183, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=0.204, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=0.201, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=0.455, segment_slope_pc=9.0),
                RouteSegmentItem(
                    segment_description="plus 10% segment", segment_length_km=1.240, segment_slope_pc=10.0
                ),
                RouteSegmentItem(
                    segment_description="plus 11% segment", segment_length_km=0.533, segment_slope_pc=11.0
                ),
                RouteSegmentItem(
                    segment_description="plus 12% segment", segment_length_km=0.114, segment_slope_pc=12.0
                ),
                RouteSegmentItem(
                    segment_description="plus 13% segment", segment_length_km=0.088, segment_slope_pc=13.0
                ),
            ],
        ),
        "Accelerate_to_Elevate": RouteItem(
            route_name="Accelerate to Elevate",
            zwift_world_name="Watopia",
            route_description="Alpe du Zwift and return",
            route_length_km=41.0,
            route_elevation_m=1153,
            route_lead_in_km=2.3,
            route_segments=[
                RouteSegmentItem(
                    segment_description="minus 3% segment", segment_length_km=0.734, segment_slope_pc=-3.0
                ),
                RouteSegmentItem(
                    segment_description="minus 2% segment", segment_length_km=1.786, segment_slope_pc=-2.0
                ),
                RouteSegmentItem(
                    segment_description="minus 1% segment", segment_length_km=4.282, segment_slope_pc=-1.0
                ),
                RouteSegmentItem(
                    segment_description="level 0% segment", segment_length_km=15.962, segment_slope_pc=0.0
                ),
                RouteSegmentItem(segment_description="plus 1% segment", segment_length_km=3.170, segment_slope_pc=1.0),
                RouteSegmentItem(segment_description="plus 2% segment", segment_length_km=1.856, segment_slope_pc=2.0),
                RouteSegmentItem(segment_description="plus 3% segment", segment_length_km=0.728, segment_slope_pc=3.0),
                RouteSegmentItem(segment_description="plus 4% segment", segment_length_km=1.40, segment_slope_pc=4.0),
                RouteSegmentItem(segment_description="plus 5% segment", segment_length_km=0.629, segment_slope_pc=5.0),
                RouteSegmentItem(segment_description="plus 6% segment", segment_length_km=0.703, segment_slope_pc=6.0),
                RouteSegmentItem(segment_description="plus 7% segment", segment_length_km=1.045, segment_slope_pc=7.0),
                RouteSegmentItem(segment_description="plus 8% segment", segment_length_km=2.697, segment_slope_pc=8.0),
                RouteSegmentItem(segment_description="plus 9% segment", segment_length_km=3.566, segment_slope_pc=9.0),
                RouteSegmentItem(
                    segment_description="plus 10% segment", segment_length_km=1.956, segment_slope_pc=10.0
                ),
                RouteSegmentItem(
                    segment_description="plus 11% segment", segment_length_km=1.220, segment_slope_pc=11.0
                ),
                RouteSegmentItem(
                    segment_description="plus 12% segment", segment_length_km=0.106, segment_slope_pc=12.0
                ),
            ],
        ),
    }

    @staticmethod
    def get_RouteItems_as_dict() -> dict[str, RouteItem]:
        return deepcopy(RepositoryOfRoutes._routes_as_dict)

    @staticmethod
    def get_RouteItem(name_as_key: str) -> RouteItem:
        if name_as_key in RepositoryOfRoutes._routes_as_dict:
            return deepcopy(RepositoryOfRoutes._routes_as_dict[name_as_key])
        else:
            raise ValueError(
                f"Route '{name_as_key}' not found. Available routes: {list(RepositoryOfRoutes._routes_as_dict.keys())}"
            )
