from types import UnionType
from typing import Any, Union, cast, get_args, get_origin

from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, Field, field_validator

from text_helpers import sanitize_string

VALIDATION_ALIAS_CHOICES_MAP_ZWIFT_RACING_APP_DTO: dict[str, AliasChoices] = {
    "zwift_id": AliasChoices("zwift_id", "riderId"),
    "full_name": AliasChoices("full_name", "name"),
    "gender_code": AliasChoices("gender_code", "gender"),
    "country_code2": AliasChoices("country_code2", "country"),
    "age_group": AliasChoices("age_group", "age"),
    "height_cm": AliasChoices("height_cm", "height"),
    "weight_kg": AliasChoices("weight_kg", "weight"),
    "zwiftpower_race_category": AliasChoices("zwiftpower_race_category", "zp_race_category", "zpCategory"),
    "zwiftpower_ftp_watts": AliasChoices("zwiftpower_ftp_watts", "zp_ftp", "zp_FTP", "zpFTP"),
    "power_profile": AliasChoices("power_profile", "power_obj", "power"),
    "race_max_ratings": AliasChoices("race_max_ratings", "race_obj", "race"),
    "velo_max_ratings": AliasChoices("velo_max_ratings", "velo_obj", "velo"),
    "timestamp": AliasChoices("timestamp", "timestamp"),
    "status": AliasChoices("status", "status"),
}
VALIDATION_ALIAS_CHOICES_MAP_POWER_PROFILE_DTO: dict[str, AliasChoices] = {
    "wkg_5s": AliasChoices("wkg_5s", "wkg5"),
    "wkg_15s": AliasChoices("wkg_15s", "wkg15"),
    "wkg_30s": AliasChoices("wkg_30s", "wkg30"),
    "wkg_60s": AliasChoices("wkg_60s", "wkg60"),
    "wkg_120s": AliasChoices("wkg_120s", "wkg120"),
    "wkg_300s": AliasChoices("wkg_300s", "wkg300"),
    "wkg_1200s": AliasChoices("wkg_1200s", "wkg1200"),
    "w_5s": AliasChoices("w_5s", "w5"),
    "w_15s": AliasChoices("w_15s", "w15"),
    "w_30s": AliasChoices("w_30s", "w30"),
    "w_60s": AliasChoices("w_60s", "w60"),
    "w_120s": AliasChoices("w_120s", "w120"),
    "w_300s": AliasChoices("w_300s", "w300"),
    "w_1200s": AliasChoices("w_1200s", "w1200"),
    "w_cp": AliasChoices("w_cp", "w_CP", "CP"),
    "kj_awc": AliasChoices("kj_awc", "kJ_AWC", "AWC"),
}
VALIDATION_ALIAS_CHOICES_MAP_MAX_RATINGS_DTO: dict[str, AliasChoices] = {
    "max_rating_30_days": AliasChoices("max_rating_30_days", "racing_score_max30_obj", "max30"),
    "max_rating_90_days": AliasChoices("max_rating_90_days", "racing_score_max90_obj", "max90"),
}
VALIDATION_ALIAS_CHOICES_MAP_RATING_WITH_CATEGORY_DTO: dict[str, AliasChoices] = {
    "velo_rating": AliasChoices("velo_rating", "rating"),
    "velo_category": AliasChoices("velo_category", "mixed_things_obj", "mixed", "open"),
}
VALIDATION_ALIAS_CHOICES_MAP_VELO_CATEGORY_DTO: dict[str, AliasChoices] = {
    "velo_cat_name": AliasChoices("velo_cat_name", "category", "name"),
    "velo_cat_num": AliasChoices("velo_cat_num", "number"),
}

# Combine all alias maps into one consolidated map
VALIDATION_ALIAS_CHOICES_MAP_CONSOLIDATED: dict[str, AliasChoices] = {
    **VALIDATION_ALIAS_CHOICES_MAP_ZWIFT_RACING_APP_DTO,
    **VALIDATION_ALIAS_CHOICES_MAP_POWER_PROFILE_DTO,
    **VALIDATION_ALIAS_CHOICES_MAP_MAX_RATINGS_DTO,
    **VALIDATION_ALIAS_CHOICES_MAP_RATING_WITH_CATEGORY_DTO,
    **VALIDATION_ALIAS_CHOICES_MAP_VELO_CATEGORY_DTO,
}

DTO_MODEL_CONFIG = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None,
        validation_alias=lambda field_name: VALIDATION_ALIAS_CHOICES_MAP_CONSOLIDATED.get(field_name, field_name),
    )
)


class VeloCategoryDto(BaseModel):
    model_config = DTO_MODEL_CONFIG
    velo_cat_name: str | None = ""
    velo_cat_num: int | None = 0


class RatingWithCategoryDto(BaseModel):
    model_config = DTO_MODEL_CONFIG
    velo_rating: float | None = 0.0
    velo_category: VeloCategoryDto | None = Field(default_factory=VeloCategoryDto)


class MaxRatingsDto(BaseModel):
    model_config = DTO_MODEL_CONFIG
    max_rating_30_days: RatingWithCategoryDto | None = Field(default_factory=RatingWithCategoryDto)
    max_rating_90_days: RatingWithCategoryDto | None = Field(default_factory=RatingWithCategoryDto)


def _is_optional_float_annotation(field_type: Any) -> bool:
    """True if the annotation is `float | None`. PowerProfileDto uses it to pick the fields its validator coerces."""
    origin: object = get_origin(field_type)
    return origin in (Union, UnionType) and float in get_args(field_type) and type(None) in get_args(field_type)


class PowerProfileDto(BaseModel):
    model_config = DTO_MODEL_CONFIG
    wkg_5s: float | None = 0.0
    wkg_15s: float | None = 0.0
    wkg_30s: float | None = 0.0
    wkg_60s: float | None = 0.0
    wkg_120s: float | None = 0.0
    wkg_300s: float | None = 0.0
    wkg_1200s: float | None = 0.0
    w_5s: float | None = 0.0
    w_15s: float | None = 0.0
    w_30s: float | None = 0.0
    w_60s: float | None = 0.0
    w_120s: float | None = 0.0
    w_300s: float | None = 0.0
    w_1200s: float | None = 0.0
    w_cp: float | None = 0.0  # Critical Power
    kj_awc: float | None = 0.0  # Anaerobic Work Capacity

    @field_validator(
        *[field for field, field_type in __annotations__.items() if _is_optional_float_annotation(field_type)],
    )
    @classmethod
    def validate_float_fields(cls, value: Any) -> float | None:
        if value is None:
            return None
        try:
            # Check if the value is numeric and can be cast to a float
            return float(value)
        except (ValueError, TypeError):
            # Return None for non-float values
            return None


class ZwiftRacingAppDto(BaseModel):
    model_config = DTO_MODEL_CONFIG
    zwift_id: str = ""  # Zwift ID of the rider
    full_name: str | None = ""  # Name of the rider
    gender_code: str | None = ""  # Gender of the rider "M" or "F"
    country_code2: str | None = ""  # Country of the rider
    age_group: str | None = ""  # Age category of the rider eg 50+
    height_cm: float | None = 0.0  # Height of the rider in centimeters
    weight_kg: float | None = 0.0  # Weight of the rider in kilograms
    zwiftpower_race_category: str | None = ""  # ZwiftPower category, such as C or D
    zwiftpower_ftp_watts: float | None = 0.0  # ZwiftPower FTP (Functional Threshold Power)
    power_profile: PowerProfileDto | None = Field(default_factory=PowerProfileDto)  # Power data of the rider
    race_max_ratings: MaxRatingsDto | None = Field(default_factory=MaxRatingsDto)  # Race data of the rider
    velo_max_ratings: MaxRatingsDto | None = Field(default_factory=MaxRatingsDto)  # Velo2 data of the rider
    timestamp: str | None = ""  # Date when the Zwift Racing App data for the rider was last updated

    # Validator for zwift_id to convert int to string
    @field_validator("zwift_id", mode="before")
    @classmethod
    def convert_int_to_str(cls, value: Any) -> str:
        if isinstance(value, int):
            return str(value)
        return cast(str, value)

    # Validator for string fields - get rid of
    @field_validator("full_name", mode="before")
    @classmethod
    def sanitize_string_field(cls, value: Any) -> str:
        if value is None:
            return ""
        return sanitize_string(value)
