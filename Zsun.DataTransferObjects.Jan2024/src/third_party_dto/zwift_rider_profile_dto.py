from typing import Any, cast

from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, Field, field_validator

from text_helpers import sanitize_string

VALIDATION_ALIAS_CHOICES_MAP_ZWIFT_DTO: dict[str, AliasChoices] = {
    "zwift_id": AliasChoices("zwift_id", "id"),
    "first_name": AliasChoices("first_name", "firstName"),
    "last_name": AliasChoices("last_name", "lastName"),
    "country_code3": AliasChoices("country_code3", "countryAlpha3"),
    "is_male": AliasChoices("is_male", "male"),
    "age_years": AliasChoices("age_years", "age"),
    "height_mm": AliasChoices("height_mm", "height"),
    "weight_grams": AliasChoices("weight_grams", "weight"),
    "ftp_on_zwift": AliasChoices("ftp_on_zwift", "ftp"),
    "achievement_level": AliasChoices("achievement_level", "achievementLevel"),
    "competition_metrics": AliasChoices("competition_metrics", "competitionMetrics"),
}

VALIDATION_ALIAS_CHOICES_MAP_COMPETITION_METRICS_DTO: dict[str, AliasChoices] = {
    "zwift_racing_score": AliasChoices("zwift_racing_score", "racingScore"),
    "zwift_category_open": AliasChoices("zwift_category_open", "category"),
    "zwift_category_women": AliasChoices("zwift_category_women", "categoryWomen"),
}

VALIDATION_ALIAS_CHOICES_MAP_CONSOLIDATED: dict[str, AliasChoices] = {
    **VALIDATION_ALIAS_CHOICES_MAP_ZWIFT_DTO,
    **VALIDATION_ALIAS_CHOICES_MAP_COMPETITION_METRICS_DTO,
}


DTO_MODEL_CONFIG = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None,
        validation_alias=lambda field_name: VALIDATION_ALIAS_CHOICES_MAP_CONSOLIDATED.get(field_name, field_name),
    )
)


class CompetitionMetricsDto(BaseModel):
    model_config = DTO_MODEL_CONFIG
    zwift_racing_score: float | None = 0.0
    zwift_category_open: str | None = ""
    zwift_category_women: str | None = ""


class ZwiftRiderProfileDto(BaseModel):
    model_config = DTO_MODEL_CONFIG
    zwift_id: str = ""  # Zwift ID of the rider
    first_name: str | None = ""  # First name of the rider
    last_name: str | None = ""  # Last name of the rider
    country_code3: str | None = ""  # eg USA, GBR, AUS
    is_male: bool | None = True  # Gender of the rider (True for male, False for female)
    age_years: float | None = 0  # Age of the rider
    height_mm: float | None = 0  # Height in millimeters
    weight_grams: float | None = 0  # Weight in grams
    ftp_on_zwift: float | None = (
        0  # This is not zFTP, it is FTP which is a meaningless number because it's whatever the account holder types manually into his account settings. It is not used in any calculations, but is included here for completeness.
    )
    achievement_level: int | None = (
        0  # Zwift achievement level. Note: what we think of as level 100, has two extra places in the Zwift json i.e. 100 == 10_000. so will need to divide by 100 and round down eventually to get the level we are familiar with.
    )
    competition_metrics: CompetitionMetricsDto | None = Field(default_factory=CompetitionMetricsDto)

    # Validator for zwift_id to convert int to string
    @field_validator("zwift_id", mode="before")
    @classmethod
    def convert_int_to_str(cls, value: Any) -> str:
        if isinstance(value, int):
            return str(value)
        return cast(str, value)

    # Validator for string fields
    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def sanitize_string_field(cls, value: Any) -> str:
        if value is None:
            return ""
        return sanitize_string(value)
