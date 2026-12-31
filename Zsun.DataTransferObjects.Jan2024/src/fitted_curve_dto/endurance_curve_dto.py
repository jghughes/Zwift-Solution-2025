from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, Field

VALIDATION_ALIAS_CHOICES_MAP: dict[str, AliasChoices] = {
    "zwift_id": AliasChoices("zwift_id"),
    "rider_name": AliasChoices("rider_name"),
    "coefficient": AliasChoices("coefficient"),
    "exponent": AliasChoices("exponent"),
    "r2": AliasChoices("r2"),
    "rmse": AliasChoices("rmse"),
    "one_hour_power_watts": AliasChoices("one_hour_power_watts"),
    "rmse_percent_of_40_minute_power": AliasChoices("rmse_percent_of_40_minute_power"),
    "is_recommended": AliasChoices("is_recommended"),
    "actual_and_predicted_watts": AliasChoices("actual_and_predicted_watts"),
}

DTO_MODEL_CONFIG = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None, validation_alias=lambda field_name: VALIDATION_ALIAS_CHOICES_MAP.get(field_name, field_name)
    )
)


class EnduranceCurveDto(BaseModel):
    model_config = DTO_MODEL_CONFIG
    zwift_id: str = ""
    rider_name: str = ""
    coefficient: float = 0.0
    exponent: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    one_hour_power_watts: float = 0.0
    rmse_percent_of_40_minute_power: float = 0.0
    is_recommended: bool = False
    actual_and_predicted_watts: dict[int, tuple[float, float]] = Field(default_factory=dict)
