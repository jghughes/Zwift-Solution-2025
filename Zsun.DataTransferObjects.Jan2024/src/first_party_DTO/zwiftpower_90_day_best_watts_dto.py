from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, RootModel

# this class belongs to me. It is read from and written to JSON files (see rider_data_file_reading_and_writing.py).
# The fields are named best_power_<N>s_watts. Files written before the rename use bp_<N>, so each
# field also accepts that old name on input; the alias generator below supplies it for all fields.


def _best_power_validation_alias(field_name: str) -> AliasChoices | str:
    if field_name.startswith("best_power_") and field_name.endswith("s_watts"):
        seconds = field_name.removeprefix("best_power_").removesuffix("s_watts")
        return AliasChoices(field_name, f"bp_{seconds}")
    return field_name


config_dict_v1 = ConfigDict(alias_generator=AliasGenerator(alias=None, validation_alias=_best_power_validation_alias))

preferred_config_dict = config_dict_v1


class ZwiftPower90DayBestWattsDTO(BaseModel):
    model_config = preferred_config_dict
    zwift_id: str = ""
    best_power_1s_watts: float = 0.0
    best_power_2s_watts: float = 0.0
    best_power_3s_watts: float = 0.0
    best_power_4s_watts: float = 0.0
    best_power_5s_watts: float = 0.0
    best_power_6s_watts: float = 0.0
    best_power_7s_watts: float = 0.0
    best_power_8s_watts: float = 0.0
    best_power_9s_watts: float = 0.0
    best_power_10s_watts: float = 0.0
    best_power_11s_watts: float = 0.0
    best_power_12s_watts: float = 0.0
    best_power_13s_watts: float = 0.0
    best_power_14s_watts: float = 0.0
    best_power_15s_watts: float = 0.0
    best_power_16s_watts: float = 0.0
    best_power_17s_watts: float = 0.0
    best_power_18s_watts: float = 0.0
    best_power_19s_watts: float = 0.0
    best_power_20s_watts: float = 0.0
    best_power_21s_watts: float = 0.0
    best_power_22s_watts: float = 0.0
    best_power_23s_watts: float = 0.0
    best_power_24s_watts: float = 0.0
    best_power_25s_watts: float = 0.0
    best_power_26s_watts: float = 0.0
    best_power_27s_watts: float = 0.0
    best_power_28s_watts: float = 0.0
    best_power_29s_watts: float = 0.0
    best_power_30s_watts: float = 0.0
    best_power_35s_watts: float = 0.0
    best_power_40s_watts: float = 0.0
    best_power_45s_watts: float = 0.0
    best_power_50s_watts: float = 0.0
    best_power_55s_watts: float = 0.0
    best_power_60s_watts: float = 0.0
    best_power_70s_watts: float = 0.0
    best_power_80s_watts: float = 0.0
    best_power_90s_watts: float = 0.0
    best_power_100s_watts: float = 0.0
    best_power_110s_watts: float = 0.0
    best_power_120s_watts: float = 0.0
    best_power_150s_watts: float = 0.0
    best_power_180s_watts: float = 0.0
    best_power_210s_watts: float = 0.0
    best_power_240s_watts: float = 0.0
    best_power_270s_watts: float = 0.0
    best_power_300s_watts: float = 0.0
    best_power_330s_watts: float = 0.0
    best_power_360s_watts: float = 0.0
    best_power_390s_watts: float = 0.0
    best_power_420s_watts: float = 0.0
    best_power_450s_watts: float = 0.0
    best_power_480s_watts: float = 0.0
    best_power_510s_watts: float = 0.0
    best_power_540s_watts: float = 0.0
    best_power_570s_watts: float = 0.0
    best_power_600s_watts: float = 0.0
    best_power_660s_watts: float = 0.0
    best_power_720s_watts: float = 0.0
    best_power_780s_watts: float = 0.0
    best_power_840s_watts: float = 0.0
    best_power_900s_watts: float = 0.0
    best_power_960s_watts: float = 0.0
    best_power_1020s_watts: float = 0.0
    best_power_1080s_watts: float = 0.0
    best_power_1140s_watts: float = 0.0
    best_power_1200s_watts: float = 0.0
    best_power_1320s_watts: float = 0.0
    best_power_1440s_watts: float = 0.0
    best_power_1560s_watts: float = 0.0
    best_power_1680s_watts: float = 0.0
    best_power_1800s_watts: float = 0.0
    best_power_1920s_watts: float = 0.0
    best_power_2040s_watts: float = 0.0
    best_power_2160s_watts: float = 0.0
    best_power_2280s_watts: float = 0.0
    best_power_2400s_watts: float = 0.0
    best_power_2520s_watts: float = 0.0
    best_power_2640s_watts: float = 0.0
    best_power_2760s_watts: float = 0.0
    best_power_2880s_watts: float = 0.0
    best_power_3000s_watts: float = 0.0
    best_power_3120s_watts: float = 0.0
    best_power_3240s_watts: float = 0.0
    best_power_3360s_watts: float = 0.0
    best_power_3480s_watts: float = 0.0
    best_power_3600s_watts: float = 0.0
    best_power_3900s_watts: float = 0.0
    best_power_4200s_watts: float = 0.0
    best_power_4500s_watts: float = 0.0
    best_power_4800s_watts: float = 0.0
    best_power_5100s_watts: float = 0.0
    best_power_5400s_watts: float = 0.0
    best_power_5700s_watts: float = 0.0
    best_power_6000s_watts: float = 0.0
    best_power_6300s_watts: float = 0.0
    best_power_6600s_watts: float = 0.0
    best_power_7200s_watts: float = 0.0


class ZwiftPower90DayBestWattsDtoDictModel(RootModel[dict[str, ZwiftPower90DayBestWattsDTO]]):
    pass


class ZwiftPower90DayBestWattsDtoListModel(RootModel[list[ZwiftPower90DayBestWattsDTO]]):
    pass
