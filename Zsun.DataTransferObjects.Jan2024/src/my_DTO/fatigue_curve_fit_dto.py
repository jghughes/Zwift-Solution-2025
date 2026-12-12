from typing import Any, cast

from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, RootModel, field_validator

validation_alias_choices_map: dict[str, AliasChoices] = {
    "zwift_id": AliasChoices("zwift_id", "zwiftID", "zwiftId"),
    "rider_name": AliasChoices("rider_name", "rider", "rider-name"),
    "p_max_watts": AliasChoices("p_max_watts", "pmax_watts"),
    "p_vo2max_watts": AliasChoices("p_vo2max_watts", "pvo2max_watts"),
    "fatigue_time_constant_seconds": AliasChoices("fatigue_time_constant_seconds", "tau_seconds"),
    "rmse_exponential": AliasChoices("rmse_exponential", "rmse"),
}

configdictV1 = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None, validation_alias=lambda field_name: validation_alias_choices_map.get(field_name, field_name)
    )
)

preferred_config_dict = configdictV1


class FatigueCurveFitDTO(BaseModel):
    model_config = preferred_config_dict
    zwift_id: str = ""
    rider_name: str = ""
    p_max_watts: float = 0.0
    p_vo2max_watts: float = 0.0
    fatigue_time_constant_seconds: float = 0.0
    r2: float = 0.0
    rmse_exponential: float = 0.0

    # Validator for zwift_id to convert int to string
    @field_validator("zwift_id", mode="before")
    def convert_int_to_str(cls, value: Any) -> str:
        if isinstance(value, int):
            return str(value)
        return cast(str, value)


class FatigueCurveFitDtoDictModel(RootModel[dict[str, FatigueCurveFitDTO]]):
    pass


class FatigueCurveFitDtoListModel(RootModel[list[FatigueCurveFitDTO]]):
    pass
