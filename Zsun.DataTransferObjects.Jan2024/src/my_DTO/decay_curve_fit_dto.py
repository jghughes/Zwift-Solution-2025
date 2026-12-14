from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, Field, RootModel

validation_alias_choices_map: dict[str, AliasChoices] = {
    "coefficient": AliasChoices("coefficient"),
    "exponent": AliasChoices("exponent"),
    "r2": AliasChoices("r2"),
    "rmse": AliasChoices("rmse"),
    "one_hour_watts": AliasChoices("one_hour_watts"),
    "rmse_percent_of_one_hour_watts": AliasChoices("rmse_percent_of_one_hour_watts"),
    "actual_and_predicted_watts": AliasChoices("actual_and_predicted_watts"),
}

configdictV1 = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None, validation_alias=lambda field_name: validation_alias_choices_map.get(field_name, field_name)
    )
)

preferred_config_dict = configdictV1


class DecayCurveFitDTO(BaseModel):
    model_config = preferred_config_dict
    coefficient: float = 0.0
    exponent: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    one_hour_watts: float = 0.0
    rmse_percent_of_one_hour_watts: float = 0.0
    actual_and_predicted_watts: dict[int, tuple[float, float]] = Field(default_factory=dict)


class DecayCurveFitDtoDictModel(RootModel[dict[str, DecayCurveFitDTO]]):
    pass


class DecayCurveFitDtoListModel(RootModel[list[DecayCurveFitDTO]]):
    pass
