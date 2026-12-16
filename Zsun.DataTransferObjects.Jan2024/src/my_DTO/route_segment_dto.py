from pydantic import BaseModel, RootModel

# this class belongs to me, so I don't need the paraphenalia
# for pydantic validation_alias_choices_map, etc


class RouteSegmentDTO(BaseModel):
    segment_description: str = ""
    segment_length_km: float = 0.0
    segment_slope_pc: float = 0.0
    calculated_segment_elevation_m: float = 0.0
    calculated_segment_watts: float = 0.0
    calculated_segment_speed_kph: float = 0.0
    calculated_segment_duration_sec: float = 0.0


class RouteSegmentDTODictModel(RootModel[dict[str, RouteSegmentDTO]]):
    pass


class RouteSegmentDTOListModel(RootModel[list[RouteSegmentDTO]]):
    pass
