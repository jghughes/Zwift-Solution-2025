from typing import Any, cast

from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, Field, field_validator

VALIDATION_ALIAS_CHOICES_MAP_ZWIFTPOWER_GRAPH_WATTS_DTO: dict[str, AliasChoices] = {
    "zwift_id": AliasChoices("zwift_id", "zwiftId"),
    "efforts_by_window_key": AliasChoices("efforts_by_window_key", "efforts_obj", "efforts"),
}

VALIDATION_ALIAS_CHOICES_MAP_EFFORT_DTO: dict[str, AliasChoices] = {
    "x_seconds": AliasChoices("x_seconds", "x_ordinate_seconds", "x"),
    "y_watts": AliasChoices("y_watts", "y_ordinate_watts", "y"),
}

VALIDATION_ALIAS_CHOICES_MAP_CONSOLIDATED: dict[str, AliasChoices] = {
    **VALIDATION_ALIAS_CHOICES_MAP_EFFORT_DTO,
    **VALIDATION_ALIAS_CHOICES_MAP_ZWIFTPOWER_GRAPH_WATTS_DTO,
}

DTO_MODEL_CONFIG = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None,
        validation_alias=lambda field_name: VALIDATION_ALIAS_CHOICES_MAP_CONSOLIDATED.get(field_name, field_name),
    )
)


class EffortDto(BaseModel):
    model_config = DTO_MODEL_CONFIG
    x_seconds: int = 0
    y_watts: int = 0


class ZwiftPowerGraphWattsDto(BaseModel):
    model_config = DTO_MODEL_CONFIG
    zwift_id: str = ""
    efforts_by_window_key: dict[str, list[EffortDto]] | None = Field(
        default_factory=dict[str, list[EffortDto]]
    )  # Efforts dictionary

    # Validator for zwift_id to convert int to string
    @field_validator("zwift_id", mode="before")
    @classmethod
    def convert_int_to_str(cls, value: Any) -> str:
        if isinstance(value, int):
            return str(value)
        return cast(str, value)
