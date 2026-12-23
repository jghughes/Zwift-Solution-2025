from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, Field, RootModel

validation_alias_choices_map: dict[str, AliasChoices] = {
    "zwiftID": AliasChoices("zwiftID"),
    "rider_name": AliasChoices("rider_name"),
    "critical_power_watts": AliasChoices("critical_power_watts"),
    "work_capacity_joules": AliasChoices("work_capacity_joules"),
    "r2": AliasChoices("r2"),
    "rmse": AliasChoices("rmse"),
    "rmse_percent_of_p_5_minute_watts": AliasChoices("rmse_percent_of_p_5_minute_watts"),
    "isRecommended": AliasChoices("isRecommended"),
    "actual_and_predicted_watts": AliasChoices("actual_and_predicted_watts"),
}

configdictV1 = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None, validation_alias=lambda field_name: validation_alias_choices_map.get(field_name, field_name)
    )
)

preferred_config_dict = configdictV1


class CpWprimeCurveDTO(BaseModel):
    model_config = preferred_config_dict
    zwiftID: str = ""
    rider_name: str = ""
    critical_power_watts: float = 0.0
    work_capacity_joules: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    isRecommended: bool = False
    rmse_percent_of_p_5_minute_watts: float = 0.0

    actual_and_predicted_watts: dict[int, tuple[float, float]] = Field(default_factory=dict)


class CpWprimeCurveDtoDictModel(RootModel[dict[str, CpWprimeCurveDTO]]):
    pass


class CpWprimeCurveDtoListModel(RootModel[list[CpWprimeCurveDTO]]):
    pass
