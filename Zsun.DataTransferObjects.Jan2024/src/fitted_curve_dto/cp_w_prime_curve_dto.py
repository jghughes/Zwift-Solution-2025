from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, Field

VALIDATION_ALIAS_CHOICES_MAP: dict[str, AliasChoices] = {
    "zwift_id": AliasChoices("zwift_id"),
    "rider_name": AliasChoices("rider_name"),
    "critical_power_watts": AliasChoices("critical_power_watts"),
    "w_prime_joules": AliasChoices("w_prime_joules"),
    "r2": AliasChoices("r2"),
    "rmse": AliasChoices("rmse"),
    "rmse_percent_of_p_5_minute_watts": AliasChoices("rmse_percent_of_p_5_minute_watts"),
    "is_recommended": AliasChoices("is_recommended"),
    "actual_and_predicted_watts": AliasChoices("actual_and_predicted_watts"),
}

DTO_MODEL_CONFIG = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None, validation_alias=lambda field_name: VALIDATION_ALIAS_CHOICES_MAP.get(field_name, field_name)
    )
)


class CpWPrimeCurveDto(BaseModel):
    model_config = DTO_MODEL_CONFIG
    zwift_id: str = ""
    rider_name: str = ""
    critical_power_watts: float = 0.0
    w_prime_joules: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    is_recommended: bool = False
    rmse_percent_of_p_5_minute_watts: float = 0.0
    actual_and_predicted_watts: dict[int, tuple[float, float]] = Field(default_factory=dict)
