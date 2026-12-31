import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import pandas as pd
from pydantic import TypeAdapter

from chainable_dictionary import ChainableDictionary
from chainable_list import ChainableList
from file_path_validation import throw_if_file_path_ingredients_invalid_or_not_exists
from file_reading_and_writing import (
    list_file_paths_recursive,
    read_text,
    write_dataframe_as_csv_file,
    write_dataframe_as_xlsx_file,
    write_text_with_json_file_extension,
)
from multimap import Multimap
from rider_compute_dto import RiderComputeDTO
from rider_compute_item import RiderComputeItem
from rider_regression_inputs_dto import RiderRegressionInputsDTO
from rider_regression_inputs_item import RiderRegressionInputsItem
from rider_stats_dto import RiderStatsDTO
from rider_stats_item import RiderStatsItem
from team_member_dto import TeamMemberDTO
from team_member_item import TeamMemberItem
from zwiftpower_90_day_best_watts_dto import ZwiftPower90DayBestWattsDTO
from zwiftpower_90_day_best_watts_item import ZwiftPower90DayBestWattsItem

# A JSON file holds either a list of DTOs or a dictionary of DTOs keyed by id. These adapters validate and serialize those
# top-level shapes.
_RIDER_COMPUTE_DTO_DICT_ADAPTER: TypeAdapter[dict[str, RiderComputeDTO]] = TypeAdapter(dict[str, RiderComputeDTO])
_RIDER_COMPUTE_DTO_LIST_ADAPTER: TypeAdapter[list[RiderComputeDTO]] = TypeAdapter(list[RiderComputeDTO])
_RIDER_STATS_DTO_LIST_ADAPTER: TypeAdapter[list[RiderStatsDTO]] = TypeAdapter(list[RiderStatsDTO])
_TEAM_MEMBER_DTO_LIST_ADAPTER: TypeAdapter[list[TeamMemberDTO]] = TypeAdapter(list[TeamMemberDTO])
_ZWIFTPOWER_90_DAY_BEST_WATTS_DTO_DICT_ADAPTER: TypeAdapter[dict[str, ZwiftPower90DayBestWattsDTO]] = TypeAdapter(
    dict[str, ZwiftPower90DayBestWattsDTO]
)
_RIDER_REGRESSION_INPUTS_DTO_DICT_ADAPTER: TypeAdapter[dict[str, RiderRegressionInputsDTO]] = TypeAdapter(
    dict[str, RiderRegressionInputsDTO]
)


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
    answer = _RIDER_COMPUTE_DTO_DICT_ADAPTER.validate_python(something, strict=True)
    return defaultdict(
        RiderComputeItem, ChainableDictionary(answer).map_values(RiderComputeItem.from_data_transfer_object)
    )


def read_rider_compute_list_from_json(dirpath: Path, filename: str) -> list[RiderComputeItem]:
    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=True, validate_dir_and_extension_only=False
    )
    text = read_text(dirpath, filename)
    something = json.loads(text)
    answer = _RIDER_COMPUTE_DTO_LIST_ADAPTER.validate_python(something, strict=True)
    return RiderComputeItem.from_data_transfer_objects(answer)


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
    answer = _RIDER_STATS_DTO_LIST_ADAPTER.validate_python(something, strict=True)
    return RiderStatsItem.from_data_transfer_objects(answer)


def read_team_member_list_from_json(dirpath: Path, filename: str) -> list[TeamMemberItem]:
    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=True, validate_dir_and_extension_only=False
    )
    text = read_text(dirpath, filename)
    something = json.loads(text)
    answer = _TEAM_MEMBER_DTO_LIST_ADAPTER.validate_python(something, strict=True)
    return TeamMemberItem.from_data_transfer_objects(answer)


def read_team_member_dict_from_json(dirpath: Path, filename: str) -> dict[str, TeamMemberItem]:
    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=True, validate_dir_and_extension_only=False
    )
    answer_as_list = read_team_member_list_from_json(dirpath, filename)
    return {z.zwift_id: z for z in answer_as_list}


def read_zwiftpower_90_day_best_watts_dict_from_json(
    dirpath: Path, filename: str
) -> dict[str, ZwiftPower90DayBestWattsItem]:
    """
    Reads a JSON file and deserializes its contents into a dictionary of ZwiftPower90DayBestWattsItem domain objects.

    Args:
        dirpath: Directory path containing the target file.
        filename: Name of the JSON file (without extension).

    Returns:
        A defaultdict of ZwiftPower90DayBestWattsItem instances keyed by rider ID string,
        defaulting to an empty ZwiftPower90DayBestWattsItem for missing keys.

    Raises:
        ValueError: If the directory or file path is invalid or the file does not exist.
    """

    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=True, validate_dir_and_extension_only=False
    )
    text = read_text(dirpath, filename)
    something = json.loads(text)
    answer = _ZWIFTPOWER_90_DAY_BEST_WATTS_DTO_DICT_ADAPTER.validate_python(something, strict=True)
    return defaultdict(
        ZwiftPower90DayBestWattsItem,
        ChainableDictionary(answer).map_values(ZwiftPower90DayBestWattsItem.from_data_transfer_object),
    )


def read_rider_regression_inputs_dict_from_json(dirpath: Path, filename: str) -> dict[str, RiderRegressionInputsItem]:
    """
    Reads a JSON file and deserializes its contents into a dictionary of RiderRegressionInputsItem domain objects.

    Args:
        dirpath: Directory path containing the target file.
        filename: Name of the JSON file (without extension).

    Returns:
        A defaultdict of RiderRegressionInputsItem instances keyed by rider ID string,
        defaulting to an empty RiderRegressionInputsItem for missing keys.

    Raises:
        ValueError: If the directory or file path is invalid or the file does not exist.
    """

    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=True, validate_dir_and_extension_only=False
    )
    text = read_text(dirpath, filename)
    something = json.loads(text)
    answer = _RIDER_REGRESSION_INPUTS_DTO_DICT_ADAPTER.validate_python(something, strict=True)
    return defaultdict(
        RiderRegressionInputsItem,
        ChainableDictionary(answer).map_values(RiderRegressionInputsItem.from_data_transfer_object),
    )


def write_zwiftpower_90_day_best_watts_dict_to_json(
    dirpath: Path, filename: str, data: dict[str, ZwiftPower90DayBestWattsItem]
) -> None:
    """
    Serializes and writes a dictionary of ZwiftPower90DayBestWattsItem domain objects to a JSON file.

    Args:
        dirpath: Directory path where the output file will be written.
        filename: Name of the JSON file (without extension).
        data: Dictionary of ZwiftPower90DayBestWattsItem instances keyed by rider ID string.

    Returns:
        None.

    Raises:
        ValueError: If the directory or file path is invalid.
    """

    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=False, validate_dir_and_extension_only=False
    )
    data_as_dict_dto: ChainableDictionary[str, ZwiftPower90DayBestWattsDTO] = ChainableDictionary(data).map_values(
        ZwiftPower90DayBestWattsItem.to_data_transfer_object
    )
    text = _ZWIFTPOWER_90_DAY_BEST_WATTS_DTO_DICT_ADAPTER.dump_json(data_as_dict_dto, exclude_none=False).decode()
    write_text_with_json_file_extension(dirpath, filename, text)


def write_rider_regression_inputs_dict_to_json(
    dirpath: Path, filename: str, data: dict[str, RiderRegressionInputsItem]
) -> None:
    """
    Serializes and writes a dictionary of RiderRegressionInputsItem domain objects to a JSON file.

    Args:
        dirpath: Directory path where the output file will be written.
        filename: Name of the JSON file (without extension).
        data: Dictionary of RiderRegressionInputsItem instances keyed by rider ID string.

    Returns:
        None.

    Raises:
        ValueError: If the directory or file path is invalid.
    """

    throw_if_file_path_ingredients_invalid_or_not_exists(
        dirpath, filename, ".json", require_file_exists_for_read=False, validate_dir_and_extension_only=False
    )
    data_as_dict_dto: ChainableDictionary[str, RiderRegressionInputsDTO] = ChainableDictionary(data).map_values(
        RiderRegressionInputsItem.to_data_transfer_object
    )
    text = _RIDER_REGRESSION_INPUTS_DTO_DICT_ADAPTER.dump_json(data_as_dict_dto, exclude_none=False).decode()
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
    data_as_list_dto = RiderStatsItem.to_data_transfer_objects(data)
    text = _RIDER_STATS_DTO_LIST_ADAPTER.dump_json(data_as_list_dto, exclude_none=False).decode()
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
    data_as_list_dto = TeamMemberItem.to_data_transfer_objects(data)
    text = _TEAM_MEMBER_DTO_LIST_ADAPTER.dump_json(data_as_list_dto, exclude_none=False).decode()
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
    answer_as_dto = _TEAM_MEMBER_DTO_LIST_ADAPTER.validate_python(something, strict=True)
    return TeamMemberItem.from_data_transfer_objects(answer_as_dto)


def read_universe_of_riders_from_multiple_events_by_zwift_id(dirpath: Path) -> Multimap[str, TeamMemberItem]:
    """
    Reads every JSON event-result file in a directory and builds a lookup of
    the distinct team names associated with each rider across all events.

    Args:
        dirpath: Directory containing the event-result JSON files.

    Returns:
        A Multimap mapping each rider's zwift_id to a list of the
        distinct team names that rider appears under.

    Raises:
        ValueError: If the directory or any file path is invalid or a file does not exist.
    """
    file_paths: list[Path] = list_file_paths_recursive(dirpath, "*.json")

    answer_as_list_dict: Multimap[str, TeamMemberItem] = Multimap()

    for file_path in file_paths:
        file_name = file_path.name
        rider_items = read_rider_list_from_single_event(dirpath, file_name)
        for item in rider_items:
            answer_as_list_dict.add_value_to_list(item.zwift_id, item)

    answer_as_list_dict.deduplicate_values_per_list()

    return answer_as_list_dict


def read_universe_of_riders_from_multiple_events_by_rider_name(dirpath: Path) -> Multimap[str, TeamMemberItem]:
    """
    Reads every JSON event-result file in a directory and builds a lookup of
    the distinct team names associated with each rider across all events.

    Args:
        dirpath: Directory containing the event-result JSON files.

    Returns:
        A Multimap mapping each rider's name to a list of the
        distinct team names that rider appears under.

    Raises:
        ValueError: If the directory or any file path is invalid or a file does not exist.
    """
    file_paths: list[Path] = list_file_paths_recursive(dirpath, "*.json")

    answer_as_list_dict: Multimap[str, TeamMemberItem] = Multimap()

    for file_path in file_paths:
        file_name = file_path.name
        rider_items = read_rider_list_from_single_event(dirpath, file_name)
        for item in rider_items:
            answer_as_list_dict.add_value_to_list(item.rider_name, item)

    answer_as_list_dict.deduplicate_values_per_list()

    return answer_as_list_dict


def read_json_list_and_export_tabular(
    input_dirpath: Path,
    input_filename: str,
    list_adapter: TypeAdapter[list[Any]],
    output_dirpath: Path,
) -> pd.DataFrame:
    """
    Reads a JSON list file, validates it with a Pydantic TypeAdapter for a list of DTOs,
    and writes the validated DTOs to both a CSV and an XLSX file.
    Output files are written to output_dirpath using the same stem as
    input_filename, with .csv and .xlsx extensions respectively.

    Args:
        input_dirpath:   Directory containing the source JSON file.
        input_filename:  Filename of the JSON list file (with extension).
        list_adapter:    A Pydantic TypeAdapter that validates a list of DTOs.
        output_dirpath:  Directory where the CSV and XLSX files will be written.

    Returns:
        A pandas DataFrame representing the validated DTO list, with columns
        ordered according to the DTO's model_fields declaration.

    Raises:
        ValueError:      If any path or filename argument is invalid, or the
                         JSON list is empty after validation.
        ValidationError: If the JSON does not conform to the DTO list schema.
        IOError:         If reading or writing any file fails.
    """
    stem = Path(input_filename).stem

    raw_text = read_text(input_dirpath, input_filename)
    raw_data = json.loads(raw_text)

    validated_list = list_adapter.validate_python(raw_data, strict=True)

    if not validated_list:
        raise ValueError(f"No DTOs found after validating '{input_filename}'.")

    column_order = list(validated_list[0].model_fields.keys())
    rows = ChainableList(validated_list).map(lambda dto: dto.model_dump(exclude_none=False))
    dataframe = pd.DataFrame(rows, columns=column_order)

    write_dataframe_as_csv_file(output_dirpath, f"{stem}.csv", dataframe)
    write_dataframe_as_xlsx_file(output_dirpath, f"{stem}.xlsx", dataframe)

    return dataframe
