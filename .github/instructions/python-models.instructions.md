---
applyTo: "Zsun.DataModels.Jan2024/**/*.py"
---

# Domain models (Python)

Applies only to the domain-model project (`Zsun.DataModels.Jan2024`); `python.instructions.md` applies too.

- A domain model is a `@dataclass` named `<Name>Item` with defaulted, fully typed fields.
- Each item that has a DTO exposes four static converters: `to_data_transfer_object` / `from_data_transfer_object`, and
  the plural `to_data_transfer_objects` / `from_data_transfer_objects` for a whole sequence. The singular converters
  accept `None` and return a default-constructed result instead of raising; the plurals accept a `None` sequence
  (returning `[]`) and skip `None` entries.
  See `first_party_models/team_member_item.py` for the pattern.
- Items depend on DTOs (import the `*Dto` class); DTOs never import items.
- Keep conversion logic in the converters; do not put I/O or Azure calls in models.
- Models may import only from `Thon.CommonUtilities.Jan2025`, `Zsun.DataTransferObjects.Jan2024` and `Zsun.Foundation.Dec2026`,
  never from `Zsun.RiderDataPreparation.Dec2026` or any `ZsunApp.*` project. Code that assembles several items (for example
  `Zsun.RiderDataPreparation.Dec2026/src/builders/rider_stats_builder.py`) or
  calls solvers belongs in a layer above, not in a model. Do not use `TYPE_CHECKING` or function-level imports to hide a
  cycle; `Thon.SolutionTools.Nov2026/tests/test_project_layering.py` fails on both layering breaches and cycles.
