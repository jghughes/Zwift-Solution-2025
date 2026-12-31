from typing import Any, cast

from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, RootModel, field_validator

validation_alias_choices_map: dict[str, AliasChoices] = {
    "row": AliasChoices("row"),
    "zwift_id": AliasChoices("zwift_id", "zwiftId"),
    "full_name": AliasChoices("full_name"),
    "zwift_country_code3": AliasChoices("zwift_country_code3"),
    "age_years": AliasChoices("age_years"),
    "height_cm": AliasChoices("height_cm"),
    "weight_kg": AliasChoices("weight_kg"),
    "gender_code": AliasChoices("gender_code"),
    "cat_open": AliasChoices("cat_open"),
    "cat_women": AliasChoices("cat_women"),
    "level": AliasChoices("level"),
    "team_names": AliasChoices("team_names"),
    "zwift_racing_score": AliasChoices("zwift_racing_score"),
    "zwift_ftp_w": AliasChoices("zwift_ftp_w"),
    "zwift_zftp_w": AliasChoices("zwift_zftp_w"),
    "zwift_zftp_wkg": AliasChoices("zwift_zftp_wkg"),
    "zwift_cat_label": AliasChoices("zwift_cat_label"),
    "velo_age_group": AliasChoices("velo_age_group"),
    "velo_cat_num_30_days": AliasChoices("velo_cat_num_30_days"),
    "velo_cat_name_30_days": AliasChoices("velo_cat_name_30_days"),
    "velo_rating_30_days": AliasChoices("velo_rating_30_days"),
    "velo_cat_label": AliasChoices("velo_cat_label"),
    "wkg_05sec": AliasChoices("wkg_05sec"),
    "wkg_15sec": AliasChoices("wkg_15sec"),
    "wkg_30sec": AliasChoices("wkg_30sec"),
    "wkg_01min": AliasChoices("wkg_01min"),
    "wkg_02min": AliasChoices("wkg_02min"),
    "wkg_03min": AliasChoices("wkg_03min"),
    "wkg_05min": AliasChoices("wkg_05min"),
    "wkg_10min": AliasChoices("wkg_10min"),
    "wkg_12min": AliasChoices("wkg_12min"),
    "wkg_15min": AliasChoices("wkg_15min"),
    "wkg_20min": AliasChoices("wkg_20min"),
    "wkg_30min": AliasChoices("wkg_30min"),
    "wkg_40min": AliasChoices("wkg_40min"),
    "wkg_60min_curvefit": AliasChoices("wkg_60min_curvefit"),
    "w_05sec": AliasChoices("w_05sec"),
    "w_15sec": AliasChoices("w_15sec"),
    "w_30sec": AliasChoices("w_30sec"),
    "w_01min": AliasChoices("w_01min"),
    "w_02min": AliasChoices("w_02min"),
    "w_03min": AliasChoices("w_03min"),
    "w_05min": AliasChoices("w_05min"),
    "w_10min": AliasChoices("w_10min"),
    "w_12min": AliasChoices("w_12min"),
    "w_15min": AliasChoices("w_15min"),
    "w_20min": AliasChoices("w_20min"),
    "w_30min": AliasChoices("w_30min"),
    "w_40min": AliasChoices("w_40min"),
    "w_60min_curvefit": AliasChoices("w_60min_curvefit"),
    "route_name": AliasChoices("route_name"),
    "route_zwift_world_name": AliasChoices("route_zwift_world_name"),
    "route_description": AliasChoices("route_description"),
    "route_lead_in_km": AliasChoices("route_lead_in_km"),
    "route_length_km": AliasChoices("route_length_km"),
    "route_elevation_m": AliasChoices("route_elevation_m"),
    "route_intensity_factor_limit": AliasChoices("route_intensity_factor_limit"),
    "route_sec": AliasChoices("route_sec"),
    "route_time_for_display": AliasChoices("route_time_for_display"),
    "route_watts": AliasChoices("route_watts"),
    "route_wkg": AliasChoices("route_wkg"),
    "route_kph": AliasChoices("route_kph"),
    "timestamp": AliasChoices("timestamp"),
}

config_dict_v1 = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None, validation_alias=lambda field_name: validation_alias_choices_map.get(field_name, field_name)
    )
)

preferred_config_dict = config_dict_v1


class RiderStatsDTO(BaseModel):
    model_config = preferred_config_dict
    row: int = 0
    zwift_id: str = ""
    full_name: str = ""
    zwift_country_code3: str = ""
    age_years: float = 0.0
    height_cm: float = 0.0
    weight_kg: float = 0.0
    gender_code: str = ""
    cat_open: str = ""
    cat_women: str = ""
    level: int = 0
    team_names: str = ""
    zwift_racing_score: float = 0.0
    zwift_ftp_w: float = 0.0
    zwift_zftp_w: float = 0.0
    zwift_zftp_wkg: float = 0.0
    zwift_cat_label: str = ""
    velo_age_group: str = ""
    velo_cat_num_30_days: int = 0
    velo_cat_name_30_days: str = ""
    velo_rating_30_days: float = 0.0
    velo_cat_label: str = ""
    wkg_05sec: float = 0.0
    wkg_15sec: float = 0.0
    wkg_30sec: float = 0.0
    wkg_01min: float = 0.0
    wkg_02min: float = 0.0
    wkg_03min: float = 0.0
    wkg_05min: float = 0.0
    wkg_10min: float = 0.0
    wkg_12min: float = 0.0
    wkg_15min: float = 0.0
    wkg_20min: float = 0.0
    wkg_30min: float = 0.0
    wkg_40min: float = 0.0
    wkg_60min_curvefit: float = 0.0
    w_05sec: float = 0.0
    w_15sec: float = 0.0
    w_30sec: float = 0.0
    w_01min: float = 0.0
    w_02min: float = 0.0
    w_03min: float = 0.0
    w_05min: float = 0.0
    w_10min: float = 0.0
    w_12min: float = 0.0
    w_15min: float = 0.0
    w_20min: float = 0.0
    w_30min: float = 0.0
    w_40min: float = 0.0
    w_60min_curvefit: float = 0.0
    route_name: str = ""
    route_zwift_world_name: str = ""
    route_description: str = ""
    route_lead_in_km: float = 0.0
    route_length_km: float = 0.0
    route_elevation_m: float = 0.0
    route_intensity_factor_limit: float = 0.0
    route_sec: float = 0.0
    route_time_for_display: str = ""
    route_watts: float = 0.0
    route_wkg: float = 0.0
    route_kph: float = 0.0
    timestamp: str = ""

    # Validator for zwift_id to convert int to string
    @field_validator("zwift_id", mode="before")
    def convert_int_to_str(cls, value: Any) -> str:
        if isinstance(value, int):
            return str(value)
        return cast(str, value)


class RiderStatsDtoDictModel(RootModel[dict[str, RiderStatsDTO]]):
    pass


class RiderStatsDtoListModel(RootModel[list[RiderStatsDTO]]):
    pass
