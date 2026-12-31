from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, RootModel

validation_alias_choices_map: dict[str, AliasChoices] = {
    "curvefit_60_min_watts": AliasChoices("curvefit_60_min_watts", "jgh_60_min_watts"),
    "curvefit_40_min_watts": AliasChoices("curvefit_40_min_watts", "jgh_40_minute_watts"),
    "zwiftpower_ftp_watts": AliasChoices("zwiftpower_ftp_watts", "velo_zpftp_watts"),
}


def _validation_alias(field_name: str) -> AliasChoices | str:
    # best_power_<N>s_watts also accepts the compact legacy name bp_<N>
    if field_name.startswith("best_power_") and field_name.endswith("s_watts"):
        seconds = field_name.removeprefix("best_power_").removesuffix("s_watts")
        return AliasChoices(field_name, f"bp_{seconds}")
    return validation_alias_choices_map.get(field_name, field_name)


config_dict_v1 = ConfigDict(alias_generator=AliasGenerator(alias=None, validation_alias=_validation_alias))

preferred_config_dict = config_dict_v1


class RiderRegressionInputsDTO(BaseModel):
    model_config = preferred_config_dict
    zwift_id: str = ""
    name: str = ""  # Name of the rider
    gender: str = ""  # Gender of the rider
    weight_kg: float = 0.0
    height_cm: float = 0.0
    age_years: float = 0.0  # Age of the rider in years
    zwift_racing_score: float = 0.0  # Zwift racing score
    zwift_cat_open: str = ""  # A+, A, B, C, D, E
    zwift_ftp_watts: float = 0.0
    curvefit_60_min_watts: float = 0.0
    curvefit_40_min_watts: float = 0.0
    zwiftpower_ftp_watts: float = 0.0
    velo_rating_30_days: float = 0.0  # Velo score typically over 1000
    velo_cat_num_30_days: int = 0  # Velo rating 1 to 10
    velo_cat_name_30_days: str = ""  # Copper, Silver, Gold etc
    best_power_5s_watts: float = 0.0
    best_power_15s_watts: float = 0.0
    best_power_30s_watts: float = 0.0
    best_power_60s_watts: float = 0.0
    best_power_180s_watts: float = 0.0
    best_power_300s_watts: float = 0.0
    best_power_600s_watts: float = 0.0
    best_power_720s_watts: float = 0.0
    best_power_900s_watts: float = 0.0
    best_power_1200s_watts: float = 0.0
    best_power_1800s_watts: float = 0.0
    best_power_2400s_watts: float = 0.0
    endurance_curve_coefficient: float = 0.0
    endurance_curve_exponent: float = 0.0


class RiderRegressionInputsDtoDictModel(RootModel[dict[str, RiderRegressionInputsDTO]]):
    pass


class RiderRegressionInputsDtoListModel(RootModel[list[RiderRegressionInputsDTO]]):
    pass
