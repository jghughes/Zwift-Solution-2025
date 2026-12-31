from typing import Any, cast

from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, field_validator

VALIDATION_ALIAS_CHOICES_MAP: dict[str, AliasChoices] = {
    "row": AliasChoices("row"),
    "zwift_id": AliasChoices("zwift_id", "zwiftId"),
    "alias_rider_stats_item": AliasChoices("alias_rider_stats_item"),
    "alias_rider_compute_item": AliasChoices("alias_rider_compute_item"),
    "zwift_country_code3": AliasChoices("zwift_country_code3"),
    "alias_zwift_first_name": AliasChoices("alias_zwift_first_name"),
    "alias_zwift_last_name": AliasChoices("alias_zwift_last_name"),
    "alias_zwiftpower": AliasChoices("alias_zwiftpower"),
    "alias_zwiftracing_app": AliasChoices("alias_zwiftracing_app"),
}

DTO_MODEL_CONFIG = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None, validation_alias=lambda field_name: VALIDATION_ALIAS_CHOICES_MAP.get(field_name, field_name)
    )
)


class RiderAliasesDto(BaseModel):
    model_config = DTO_MODEL_CONFIG
    row: int = 0
    zwift_id: str = ""
    alias_rider_stats_item: str = ""
    alias_rider_compute_item: str = ""
    zwift_country_code3: str = ""
    alias_zwift_first_name: str = ""
    alias_zwift_last_name: str = ""
    alias_zwiftpower: str = ""
    alias_zwiftracing_app: str = ""

    # Validator for zwift_id to convert int to string
    @field_validator("zwift_id", mode="before")
    @classmethod
    def convert_int_to_str(cls, value: Any) -> str:
        if isinstance(value, int):
            return str(value)
        return cast(str, value)
