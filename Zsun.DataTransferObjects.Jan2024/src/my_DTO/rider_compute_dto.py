from typing import Any, cast

from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, RootModel, field_validator

validation_alias_choices_map: dict[str, AliasChoices] = {
    "row": AliasChoices("row"),
    "zwift_id": AliasChoices("zwift_id", "zwiftId"),
    "rider_name": AliasChoices("rider_name", "name_racingapp"),
    "zwift_country_code3": AliasChoices("zwift_country_code3"),
    "zwift_age_years": AliasChoices("zwift_age_years"),
    "zwift_height_cm": AliasChoices("zwift_height_cm"),
    "zwift_weight_kg": AliasChoices("zwift_weight_kg"),
    "zwift_gender": AliasChoices("zwift_gender"),
    "zwift_cat_open": AliasChoices("zwift_cat_open"),
    "zwift_cat_women": AliasChoices("zwift_cat_women"),
    "zwift_racing_score": AliasChoices("zwift_racing_score"),
    "zwift_ftp_watts": AliasChoices("zwift_ftp_watts", "zwift_FTP_watts"),
    "zwiftpower_ftp_watts": AliasChoices("zwiftpower_ftp_watts", "zwiftracingapp_zftp_watts"),
    "velo_cat_num_30_days": AliasChoices("velo_cat_num_30_days"),
    "velo_rating_30_days": AliasChoices("velo_rating_30_days"),
    "velo_cat_name_30_days": AliasChoices("velo_cat_name_30_days"),
    "velo_age_group": AliasChoices("velo_age_group"),
    "curvefit_60_min_watts": AliasChoices("curvefit_60_min_watts", "jgh_60_min_watts"),
    "curvefit_60_min_km_on_0_percent_slope": AliasChoices(
        "curvefit_60_min_km_on_0_percent_slope", "jgh_60_min_km_0pc_slope"
    ),
    "curvefit_60_min_km_on_2_percent_slope": AliasChoices(
        "curvefit_60_min_km_on_2_percent_slope", "jgh_60_min_km_2pc_slope"
    ),
    "curvefit_60_min_km_on_4_percent_slope": AliasChoices(
        "curvefit_60_min_km_on_4_percent_slope", "jgh_60_min_km_4pc_slope"
    ),
    "curvefit_60_min_km_on_8_percent_slope": AliasChoices(
        "curvefit_60_min_km_on_8_percent_slope", "jgh_60_min_km_8pc_slope"
    ),
    "sprint_curve_p_max_watts": AliasChoices("sprint_curve_p_max_watts", "jgh_sprint_curve_p_max_watts"),
    "sprint_curve_p_vo2max_watts": AliasChoices("sprint_curve_p_vo2max_watts"),
    "sprint_curve_tau_seconds": AliasChoices("sprint_curve_tau_seconds"),
    "sprint_curve_fit_r_squared": AliasChoices("sprint_curve_fit_r_squared"),
    "cp_w_prime_curve_critical_power_watts": AliasChoices("cp_w_prime_curve_critical_power_watts"),
    "cp_w_prime_curve_w_prime_joules": AliasChoices("cp_w_prime_curve_w_prime_joules"),
    "cp_w_prime_curve_fit_r_squared": AliasChoices("cp_w_prime_curve_fit_r_squared"),
    "endurance_curve_coefficient": AliasChoices("endurance_curve_coefficient"),
    "endurance_curve_exponent": AliasChoices("endurance_curve_exponent"),
    "endurance_curve_fit_r_squared": AliasChoices("endurance_curve_fit_r_squared"),
    "sprint_curve_is_recommended": AliasChoices("sprint_curve_is_recommended"),
    "cp_w_prime_curve_is_recommended": AliasChoices("cp_w_prime_curve_is_recommended"),
    "endurance_curve_is_recommended": AliasChoices("endurance_curve_is_recommended"),
    "paceline_repeat_entry_index": AliasChoices("paceline_repeat_entry_index", "ttt_paceline_slot"),
    "when_curves_fitted": AliasChoices("when_curves_fitted"),
}

config_dict_v1 = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None, validation_alias=lambda field_name: validation_alias_choices_map.get(field_name, field_name)
    )
)

preferred_config_dict = config_dict_v1


class RiderComputeDTO(BaseModel):
    model_config = preferred_config_dict
    row: int = 0
    zwift_id: str = ""
    rider_name: str = ""
    zwift_country_code3: str = ""
    zwift_age_years: float = 0.0
    zwift_height_cm: float = 0.0
    zwift_weight_kg: float = 0.0
    zwift_gender: str = ""
    zwift_cat_open: str = ""
    zwift_cat_women: str = ""
    zwift_racing_score: float = 0.0
    zwift_ftp_watts: float = 0.0
    zwiftpower_ftp_watts: float = 0.0  # ZwiftPower FTP, as reported by the Zwift Racing App
    velo_cat_num_30_days: int = 0
    velo_rating_30_days: float = 0.0
    velo_cat_name_30_days: str = ""
    velo_age_group: str = ""
    curvefit_60_min_watts: float = 0.0
    curvefit_60_min_km_on_0_percent_slope: float = 0.0
    curvefit_60_min_km_on_2_percent_slope: float = 0.0
    curvefit_60_min_km_on_4_percent_slope: float = 0.0
    curvefit_60_min_km_on_8_percent_slope: float = 0.0
    sprint_curve_p_max_watts: float = 0.0
    sprint_curve_p_vo2max_watts: float = 0.0
    sprint_curve_tau_seconds: float = 0.0
    sprint_curve_fit_r_squared: float = 0.0
    cp_w_prime_curve_critical_power_watts: float = 0.0  # CP in watts
    cp_w_prime_curve_w_prime_joules: float = 0.0  # W' in joules (not kilojoules)
    cp_w_prime_curve_fit_r_squared: float = 0.0
    endurance_curve_coefficient: float = 0.0
    endurance_curve_exponent: float = 0.0
    endurance_curve_fit_r_squared: float = 0.0
    paceline_repeat_entry_index: int = 0  # Distinguishes repeat entries of the same rider filling more than one slot in a team time trial paceline. 0 for a rider's first entry
    sprint_curve_is_recommended: bool = False
    cp_w_prime_curve_is_recommended: bool = False
    endurance_curve_is_recommended: bool = False
    when_curves_fitted: str = ""

    # Validator for zwift_id to convert int to string
    @field_validator("zwift_id", mode="before")
    def convert_int_to_str(cls, value: Any) -> str:
        if isinstance(value, int):
            return str(value)
        return cast(str, value)


class RiderComputeDtoDictModel(RootModel[dict[str, RiderComputeDTO]]):
    pass


class RiderComputeDtoListModel(RootModel[list[RiderComputeDTO]]):
    pass
