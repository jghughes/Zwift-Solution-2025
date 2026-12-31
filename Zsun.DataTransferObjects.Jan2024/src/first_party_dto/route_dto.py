from pydantic import BaseModel, Field

from route_segment_dto import RouteSegmentDto

# this class belongs to me, so I don't need the paraphenalia
# for pydantic VALIDATION_ALIAS_CHOICES_MAP, etc


class RouteDto(BaseModel):
    route_name: str = ""
    zwift_world_name: str = ""
    route_description: str = ""
    route_length_km: float = 0.0
    route_elevation_m: float = 0.0
    route_lead_in_km: float = 0.0
    # imposed_intensity_factor : float = 0.0
    route_segments: list[RouteSegmentDto] = Field(default_factory=list)
