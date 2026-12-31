from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict

VALIDATION_ALIAS_CHOICES_MAP: dict[str, AliasChoices] = {
    "segment_slope_percent": AliasChoices("segment_slope_percent", "segment_slope_pc"),
}

DTO_MODEL_CONFIG = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None, validation_alias=lambda field_name: VALIDATION_ALIAS_CHOICES_MAP.get(field_name, field_name)
    )
)


class RouteSegmentDto(BaseModel):
    model_config = DTO_MODEL_CONFIG
    segment_description: str = ""
    segment_length_km: float = 0.0
    segment_slope_percent: float = 0.0
    calculated_segment_elevation_m: float = 0.0
    calculated_segment_watts: float = 0.0
    calculated_segment_speed_kph: float = 0.0
    calculated_segment_duration_sec: float = 0.0
