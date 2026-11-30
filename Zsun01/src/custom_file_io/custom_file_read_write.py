import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import pandas as pd

from jgh_list import JghList
from jgh_listdictionary import JghListDictionary
from jgh_path_helpers import throw_if_file_path_ingredients_invalid_or_not_exists
from jgh_read_write import (
    list_filePaths_recursive,
    read_text,
    write_dataframe_as_csv_file,
    write_dataframe_as_xlsx_file,
    write_text_with_json_file_extension,
)
from regression_modelling_dto import RegressionModellingDTO, RegressionModellingDTODictModel
from regression_modelling_item import RegressionModellingItem
from rider_compute_dto import RiderComputeDtoDictModel, RiderComputeDtoListModel
from rider_compute_item import RiderComputeItem
from rider_stats_dto import RiderStatsDTO, RiderStatsDtoListModel
from rider_stats_item import RiderStatsItem
from team_member_dto import TeamMemberDTO, TeamMemberDtoListModel
from team_member_item import TeamMemberItem
from zwiftpower_flattened_90_day_watts_dto import ZwiftPower90DayWattsDTODictModel, ZwiftPowerFlattened90DayWattsDTO
from zwiftpower_flattened_90_day_watts_item import ZwiftPowerFlattened90dayWattsItem


def read_rider_compute_dict_from_json(dirpath: Path, filename: str) -> dict[str, RiderComputeItem]:
    """
    Reads a JSON file and deserializes its contents into a dictionary of RiderComputeItem domain objects.

    Args:
        dirpath: Directory path containing the target file.
        filename: Name of the JSON file (without extension).

    Returns:
        A defaultdict of RiderComputeItem instances keyed by rider ID string,
        defaulting to an empty RiderComputeItem for missing keys.

    Raises:
        ValueError: If the directory or file path is invalid or the file does not exist.
    """

    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=True, validate_dir_and_extension_only=False
    )
    text = read_text(dirpath, filename)
    something = json.loads(text)
    answer = RiderComputeDtoDictModel.model_validate(something, strict=True).root
    return defaultdict(
        RiderComputeItem, {key: RiderComputeItem.from_dataTransferObject(dto) for key, dto in answer.items()}
    )


def read_rider_compute_list_from_json(dirpath: Path, filename: str) -> list[RiderComputeItem]:
    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=True, validate_dir_and_extension_only=False
    )
    text = read_text(dirpath, filename)
    something = json.loads(text)
    answer = RiderComputeDtoListModel.model_validate(something, strict=True).root
    return JghList(answer).map(RiderComputeItem.from_dataTransferObject)


def read_rider_stats_list_from_json(dirpath: Path, filename: str) -> list[RiderStatsItem]:
    """
    Reads a JSON file and deserializes its contents into a list of RiderStatsItem domain objects.

    Args:
        dirpath: Directory path containing the target file.
        filename: Name of the JSON file (without extension).

    Returns:
        A list of RiderStatsItem instances populated from the JSON data.

    Raises:
        ValueError: If the directory or file path is invalid or the file does not exist.
    """
    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=True, validate_dir_and_extension_only=False
    )
    text = read_text(dirpath, filename)
    something = json.loads(text)
    answer = RiderStatsDtoListModel.model_validate(something, strict=True).root
    return JghList(answer).map(RiderStatsItem.from_dataTransferObject)


def read_team_member_list_from_json(dirpath: Path, filename: str) -> list[TeamMemberItem]:
    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=True, validate_dir_and_extension_only=False
    )
    text = read_text(dirpath, filename)
    something = json.loads(text)
    answer = TeamMemberDtoListModel.model_validate(something, strict=True).root
    return JghList(answer).map(TeamMemberItem.from_dataTransferObject)


def read_team_member_list_todict_from_json(dirpath: Path, filename: str) -> dict[str, TeamMemberItem]:
    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=True, validate_dir_and_extension_only=False
    )
    answer_as_list = read_team_member_list_from_json(dirpath, filename)
    return {z.zwift_id: z for z in answer_as_list}


def read_zwiftpower_90day_watts_dict_from_json(
    dirpath: Path, filename: str
) -> dict[str, ZwiftPowerFlattened90dayWattsItem]:
    """
    Reads a JSON file and deserializes its contents into a dictionary of ZwiftPowerFlattened90dayWattsItem domain objects.

    Args:
        dirpath: Directory path containing the target file.
        filename: Name of the JSON file (without extension).

    Returns:
        A defaultdict of ZwiftPowerFlattened90dayWattsItem instances keyed by rider ID string,
        defaulting to an empty ZwiftPowerFlattened90dayWattsItem for missing keys.

    Raises:
        ValueError: If the directory or file path is invalid or the file does not exist.
    """

    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=True, validate_dir_and_extension_only=False
    )
    text = read_text(dirpath, filename)
    something = json.loads(text)
    answer = ZwiftPower90DayWattsDTODictModel.model_validate(something, strict=True).root
    return defaultdict(
        ZwiftPowerFlattened90dayWattsItem,
        {key: ZwiftPowerFlattened90dayWattsItem.from_dataTransferObject(dto) for key, dto in answer.items()},
    )


def read_regression_modelling_dict_from_json(dirpath: Path, filename: str) -> dict[str, RegressionModellingItem]:
    """
    Reads a JSON file and deserializes its contents into a dictionary of RegressionModellingItem domain objects.

    Args:
        dirpath: Directory path containing the target file.
        filename: Name of the JSON file (without extension).

    Returns:
        A defaultdict of RegressionModellingItem instances keyed by rider ID string,
        defaulting to an empty RegressionModellingItem for missing keys.

    Raises:
        ValueError: If the directory or file path is invalid or the file does not exist.
    """

    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=True, validate_dir_and_extension_only=False
    )
    text = read_text(dirpath, filename)
    something = json.loads(text)
    answer = RegressionModellingDTODictModel.model_validate(something, strict=True).root
    return defaultdict(
        RegressionModellingItem,
        {key: RegressionModellingItem.from_dataTransferObject(dto) for key, dto in answer.items()},
    )


def write_zwiftpower_90day_watts_dict_to_json(
    dirpath: Path, filename: str, data: dict[str, ZwiftPowerFlattened90dayWattsItem]
) -> None:
    """
    Serializes and writes a dictionary of ZwiftPowerFlattened90dayWattsItem domain objects to a JSON file.

    Args:
        dirpath: Directory path where the output file will be written.
        filename: Name of the JSON file (without extension).
        data: Dictionary of ZwiftPowerFlattened90dayWattsItem instances keyed by rider ID string.

    Returns:
        None.

    Raises:
        ValueError: If the directory or file path is invalid.
    """

    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=False, validate_dir_and_extension_only=False
    )
    dataAsDictDTO: dict[str, ZwiftPowerFlattened90DayWattsDTO] = {
        rider_id: ZwiftPowerFlattened90dayWattsItem.to_dataTransferObject(item) for rider_id, item in data.items()
    }
    myObj = ZwiftPower90DayWattsDTODictModel(dataAsDictDTO)
    text = myObj.model_dump_json(exclude_none=False)
    write_text_with_json_file_extension(dirpath, filename, text)


def write_regression_modelling_dict_to_json(
    dirpath: Path, filename: str, data: dict[str, RegressionModellingItem]
) -> None:
    """
    Serializes and writes a dictionary of RegressionModellingItem domain objects to a JSON file.

    Args:
        dirpath: Directory path where the output file will be written.
        filename: Name of the JSON file (without extension).
        data: Dictionary of RegressionModellingItem instances keyed by rider ID string.

    Returns:
        None.

    Raises:
        ValueError: If the directory or file path is invalid.
    """

    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=False, validate_dir_and_extension_only=False
    )
    dataAsDictDTO: dict[str, RegressionModellingDTO] = {
        rider_id: RegressionModellingItem.to_dataTransferObject(item) for rider_id, item in data.items()
    }
    myObj = RegressionModellingDTODictModel(dataAsDictDTO)
    text = myObj.model_dump_json(exclude_none=False)
    write_text_with_json_file_extension(dirpath, filename, text)


def write_rider_stats_list_to_json(dirpath: Path, filename: str, data: list[RiderStatsItem]) -> None:
    """
    Serializes and writes a list of RiderStatsItem domain objects to a JSON file.
    Args:
        dirpath: Directory path where the output file will be written.
        filename: Name of the JSON file (without extension).
        data: List of RiderStatsItem instances.

    Returns:
        None.

    Raises:
        ValueError: If the directory or file path is invalid.
    """

    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=False, validate_dir_and_extension_only=False
    )
    dataAsListDTO: list[RiderStatsDTO] = JghList(data).map(RiderStatsItem.to_dataTransferObject)
    myObj = RiderStatsDtoListModel(dataAsListDTO)
    text = myObj.model_dump_json(exclude_none=False)
    write_text_with_json_file_extension(dirpath, filename, text)


def write_team_member_list_to_json(dirpath: Path, filename: str, data: list[TeamMemberItem]) -> None:
    """
    Serializes and writes a list of TeamMemberItem domain objects to a JSON file.
    Args:
        dirpath: Directory path where the output file will be written.
        filename: Name of the JSON file (without extension).
        data: List of TeamMemberItem instances.

    Returns:
        None.

    Raises:
        ValueError: If the directory or file path is invalid.
    """

    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=False, validate_dir_and_extension_only=False
    )
    dataAsListDTO: list[TeamMemberDTO] = JghList(data).map(TeamMemberItem.to_dataTransferObject)
    myObj = TeamMemberDtoListModel(dataAsListDTO)
    text = myObj.model_dump_json(exclude_none=False)
    write_text_with_json_file_extension(dirpath, filename, text)


def read_rider_list_from_single_event(dirpath: Path, filename: str) -> list[TeamMemberItem]:
    """
    Reads a JSON file and deserializes its contents into a list of TeamMemberItem domain objects.

    Args:
        dirpath: Directory path containing the target file.
        filename: Name of the JSON file (without extension).

    Returns:
        A list of TeamMemberItem instances populated from the JSON data.

    Raises:
        ValueError: If the directory or file path is invalid or the file does not exist.
    """
    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=True, validate_dir_and_extension_only=False
    )
    text = read_text(dirpath, filename)
    something = json.loads(text)
    answer_as_dto = TeamMemberDtoListModel.model_validate(something, strict=True).root
    answer_as_item = JghList(answer_as_dto).map(TeamMemberItem.from_dataTransferObject)
    return answer_as_item


def read_universe_of_riders_from_multiple_events_by_zwift_id(dirpath: Path) -> JghListDictionary[str, TeamMemberItem]:
    """
    Reads every JSON event-result file in a directory and builds a lookup of
    the distinct team names associated with each rider across all events.

    Args:
        dirpath: Directory containing the event-result JSON files.

    Returns:
        A JghListDictionary mapping each rider's zwift_id to a list of the
        distinct team names that rider appears under.

    Raises:
        ValueError: If the directory or any file path is invalid or a file does not exist.
    """
    file_paths: list[Path] = list_filePaths_recursive(dirpath, "*.json")

    answer_as_list_dict: JghListDictionary[str, TeamMemberItem] = JghListDictionary()

    for file_path in file_paths:
        file_name = file_path.name
        rider_items = read_rider_list_from_single_event(dirpath, file_name)
        for item in rider_items:
            answer_as_list_dict.append_value_to_list(item.zwift_id, item)

    answer_as_list_dict.deduplicate_values_per_list()

    return answer_as_list_dict


def read_universe_of_riders_from_multiple_events_by_rider_name(dirpath: Path) -> JghListDictionary[str, TeamMemberItem]:
    """
    Reads every JSON event-result file in a directory and builds a lookup of
    the distinct team names associated with each rider across all events.

    Args:
        dirpath: Directory containing the event-result JSON files.

    Returns:
        A JghListDictionary mapping each rider's name to a list of the
        distinct team names that rider appears under.

    Raises:
        ValueError: If the directory or any file path is invalid or a file does not exist.
    """
    file_paths: list[Path] = list_filePaths_recursive(dirpath, "*.json")

    answer_as_list_dict: JghListDictionary[str, TeamMemberItem] = JghListDictionary()

    for file_path in file_paths:
        file_name = file_path.name
        rider_items = read_rider_list_from_single_event(dirpath, file_name)
        for item in rider_items:
            answer_as_list_dict.append_value_to_list(item.rider_name, item)

    answer_as_list_dict.deduplicate_values_per_list()

    return answer_as_list_dict


def read_json_list_and_export_tabular(
    input_dirpath: Path,
    input_filename: str,
    list_model_class: type[Any],
    output_dirpath: Path,
) -> pd.DataFrame:
    """
    Reads a JSON list file, validates it with a Pydantic list-root model,
    and writes the validated DTOs to both a CSV and an XLSX file.
    Output files are written to output_dirpath using the same stem as
    input_filename, with .csv and .xlsx extensions respectively.

    Args:
        input_dirpath:   Directory containing the source JSON file.
        input_filename:  Filename of the JSON list file (with extension).
        list_model_class:  A Pydantic list-root model class whose .root is list[DTO].
        output_dirpath:  Directory where the CSV and XLSX files will be written.

    Returns:
        A pandas DataFrame representing the validated DTO list, with columns
        ordered according to the DTO's model_fields declaration.

    Raises:
        ValueError:      If any path or filename argument is invalid, or the
                         JSON list is empty after validation.
        ValidationError: If the JSON does not conform to the list model schema.
        IOError:         If reading or writing any file fails.
    """
    stem = Path(input_filename).stem

    raw_text = read_text(input_dirpath, input_filename)
    raw_data = json.loads(raw_text)

    validated_list = list_model_class.model_validate(raw_data, strict=True).root

    if not validated_list:
        raise ValueError(f"No DTOs found after validating '{input_filename}'.")

    column_order = list(validated_list[0].model_fields.keys())
    rows = JghList(validated_list).map(lambda dto: dto.model_dump(exclude_none=False))
    dataframe = pd.DataFrame(rows, columns=column_order)

    write_dataframe_as_csv_file(output_dirpath, f"{stem}.csv", dataframe)
    write_dataframe_as_xlsx_file(output_dirpath, f"{stem}.xlsx", dataframe)

    return dataframe
