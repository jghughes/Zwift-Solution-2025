from typing import Any, cast

from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, Field, field_validator

validation_alias_choices_map_zwiftpower_graph_watts_dto: dict[str, AliasChoices] = {
    "zwift_id": AliasChoices("zwift_id", "zwiftId"),
    "efforts_by_window_key": AliasChoices("efforts_by_window_key", "efforts_obj", "efforts"),
}

validation_alias_choices_map_effort_dto: dict[str, AliasChoices] = {
    "x_seconds": AliasChoices("x_seconds", "x_ordinate_seconds", "x"),
    "y_watts": AliasChoices("y_watts", "y_ordinate_watts", "y"),
}

validation_alias_choices_map_consolidated: dict[str, AliasChoices] = {
    **validation_alias_choices_map_effort_dto,
    **validation_alias_choices_map_zwiftpower_graph_watts_dto,
}

config_dict_v1 = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None,
        validation_alias=lambda field_name: validation_alias_choices_map_consolidated.get(field_name, field_name),
    )
)

preferred_config_dict = config_dict_v1


class EffortDTO(BaseModel):
    model_config = preferred_config_dict
    x_seconds: int = 0
    y_watts: int = 0


class ZwiftPowerGraphWattsDTO(BaseModel):
    model_config = preferred_config_dict
    zwift_id: str = ""
    efforts_by_window_key: dict[str, list[EffortDTO]] | None = Field(
        default_factory=dict[str, list[EffortDTO]]
    )  # Efforts dictionary

    # Validator for zwift_id to convert int to string
    @field_validator("zwift_id", mode="before")
    def convert_int_to_str(cls, value: Any) -> str:
        if isinstance(value, int):
            return str(value)
        return cast(str, value)
