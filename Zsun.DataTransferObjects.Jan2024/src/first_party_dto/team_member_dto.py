from typing import Any, cast

from pydantic import AliasChoices, AliasGenerator, BaseModel, ConfigDict, field_validator

VALIDATION_ALIAS_CHOICES_MAP: dict[str, AliasChoices] = {
    "row": AliasChoices("row"),
    "zwift_id": AliasChoices("zwift_id", "zwiftId"),
    "rider_name": AliasChoices("rider_name"),
    "team_name": AliasChoices("team_name"),
}

DTO_MODEL_CONFIG = ConfigDict(
    alias_generator=AliasGenerator(
        alias=None, validation_alias=lambda field_name: VALIDATION_ALIAS_CHOICES_MAP.get(field_name, field_name)
    )
)


class TeamMemberDto(BaseModel):
    model_config = DTO_MODEL_CONFIG
    row: int = 0
    zwift_id: str = ""
    rider_name: str = ""
    team_name: str = ""

    # Validator for zwift_id to convert int to string
    @field_validator("zwift_id", mode="before")
    @classmethod
    def convert_int_to_str(cls, value: Any) -> str:
        if isinstance(value, int):
            return str(value)
        return cast(str, value)
