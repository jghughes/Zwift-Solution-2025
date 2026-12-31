from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, RootModel

validation_alias_choices_map: dict[str, AliasChoices] = {
    "segment_slope_percent": AliasChoices("segment_slope_percent", "segment_slope_pc"),
}

config_dict_v1 = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None, validation_alias=lambda field_name: validation_alias_choices_map.get(field_name, field_name)
    )
)

preferred_config_dict = config_dict_v1


class RouteSegmentDTO(BaseModel):
    model_config = preferred_config_dict
    segment_description: str = ""
    segment_length_km: float = 0.0
    segment_slope_percent: float = 0.0
    calculated_segment_elevation_m: float = 0.0
    calculated_segment_watts: float = 0.0
    calculated_segment_speed_kph: float = 0.0
    calculated_segment_duration_sec: float = 0.0


class RouteSegmentDtoDictModel(RootModel[dict[str, RouteSegmentDTO]]):
    pass


class RouteSegmentDtoListModel(RootModel[list[RouteSegmentDTO]]):
    pass
