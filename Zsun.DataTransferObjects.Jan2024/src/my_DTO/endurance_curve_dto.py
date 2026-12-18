from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, Field, RootModel

validation_alias_choices_map: dict[str, AliasChoices] = {
    "zwiftID": AliasChoices("zwiftID"),
    "rider_name": AliasChoices("rider_name"),
    "coefficient": AliasChoices("coefficient"),
    "exponent": AliasChoices("exponent"),
    "r2": AliasChoices("r2"),
    "rmse": AliasChoices("rmse"),
    "one_hour_power_watts": AliasChoices("one_hour_power_watts"),
    "rmse_percent_of_one_hour_power_watts": AliasChoices("rmse_percent_of_one_hour_power_watts"),
    "isRecommended": AliasChoices("isRecommended"),
    "actual_and_predicted_watts": AliasChoices("actual_and_predicted_watts"),
}

configdictV1 = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None, validation_alias=lambda field_name: validation_alias_choices_map.get(field_name, field_name)
    )
)

preferred_config_dict = configdictV1


class EnduranceCurveDTO(BaseModel):
    model_config = preferred_config_dict
    zwiftID: str = ""
    rider_name: str = ""
    coefficient: float = 0.0
    exponent: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    one_hour_power_watts: float = 0.0
    rmse_percent_of_one_hour_power_watts: float = 0.0
    isRecommended: bool = False
    actual_and_predicted_watts: dict[int, tuple[float, float]] = Field(default_factory=dict)


class EnduranceCurveDtoDictModel(RootModel[dict[str, EnduranceCurveDTO]]):
    pass


class EnduranceCurveDtoListModel(RootModel[list[EnduranceCurveDTO]]):
    pass
