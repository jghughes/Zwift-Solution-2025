from typing import Any, cast

from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, Field, RootModel, field_validator

validation_alias_choices_map: dict[str, AliasChoices] = {
    "zwift_id": AliasChoices("zwift_id", "zwiftID", "zwiftId"),
    "rider_name": AliasChoices("rider_name"),
    "p_max_watts": AliasChoices("p_max_watts"),
    "p_vo2max_watts": AliasChoices("p_vo2max_watts"),
    "tau_seconds": AliasChoices("tau_seconds"),
    "r2": AliasChoices("r2"),
    "rmse": AliasChoices("rmse"),
    "rmse_percent_of_p_15_seconds_watts": AliasChoices("rmse_percent_of_p_15_seconds_watts"),
    "is_recommended": AliasChoices("is_recommended"),
    "actual_and_predicted_watts": AliasChoices("actual_and_predicted_watts"),
}

config_dict_v1 = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None, validation_alias=lambda field_name: validation_alias_choices_map.get(field_name, field_name)
    )
)

preferred_config_dict = config_dict_v1


class SprintCurveDTO(BaseModel):
    model_config = preferred_config_dict
    zwift_id: str = ""
    rider_name: str = ""
    p_max_watts: float = 0.0
    p_vo2max_watts: float = 0.0
    tau_seconds: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    rmse_percent_of_p_15_seconds_watts: float = 0.0
    is_recommended: bool = False
    actual_and_predicted_watts: dict[int, tuple[float, float]] = Field(default_factory=dict)

    # Validator for zwift_id to convert int to string
    @field_validator("zwift_id", mode="before")
    def convert_int_to_str(cls, value: Any) -> str:
        if isinstance(value, int):
            return str(value)
        return cast(str, value)


class SprintCurveDtoDictModel(RootModel[dict[str, SprintCurveDTO]]):
    pass


class SprintCurveDtoListModel(RootModel[list[SprintCurveDTO]]):
    pass
