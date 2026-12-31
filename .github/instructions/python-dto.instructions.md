---
applyTo: "Zsun.DataTransferObjects.Jan2024/**/*.py"
---

# Data transfer objects (Python)

Applies only to the DTO project. The repository-wide rules in `copilot-instructions.md` still apply.

- A DTO is a Pydantic v2 `BaseModel` named `<Name>Dto` (for example `RiderStatsDto`; write the acronym as `Dto`, not `DTO`), holding plain serializable fields with defaults.
- Accept alternative incoming field names with `AliasChoices` through the module's
  `validation_alias_choices_map` and `AliasGenerator`; keep the Python field name first in each `AliasChoices`.
  See `first_party_dto/team_member_dto.py` for the pattern.
- Do not define wrapper classes for collections of DTOs. To read or write a JSON list or dictionary of DTOs, use a
  Pydantic `TypeAdapter`, for example `TypeAdapter(list[RiderStatsDto]).validate_python(data, strict=True)`; see
  `rider_data_file_io/rider_data_file_reading_and_writing.py`.
- Use `@field_validator(..., mode="before")` for input coercion (for example int to str) and annotate the value as `Any`.
- DTOs must not import from the domain-model project (`Zsun.DataModels.Jan2024`); the dependency points the other way.
- Renaming a field is a cross-project change: update the matching `*Item` class and its
  `to_data_transfer_object` / `from_data_transfer_object` converters in the same change.
