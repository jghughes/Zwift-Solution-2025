import json
import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from pydantic import BaseModel

from application_exceptions import AlertMessageError
from file_path_validation import find_all_file_paths_in_folder, throw_if_dirpath_invalid_or_not_exists
from file_reading_and_writing import read_text_from_path
from json_logging import log_event, setup_json_logging
from storage_config import DIRPATH_LOGGING
from zwift_id_base import HasZwiftId
from zwift_rider_profile_dto import ZwiftRiderProfileDTO
from zwift_rider_profile_item import ZwiftRiderProfileItem
from zwiftpower_90_day_best_watts_item import ZwiftPower90DayBestWattsItem
from zwiftpower_graph_watts_dto import ZwiftPowerGraphWattsDTO
from zwiftracingapp_dto import ZwiftRacingAppDTO
from zwiftracingapp_item import ZwiftRacingAppItem

setup_json_logging(DIRPATH_LOGGING)
logger = logging.getLogger()


def read_file_named_by_zwift_id_to_tuple_sync[T: HasZwiftId, DTO: BaseModel](
    file_path: str,
    data_transfer_class: type[DTO],
    function_to_translate_from_dto_to_corresponding_item: Callable[[DTO], T],
) -> tuple[str | None, T | None, str | None]:
    """
    Reads a JSON file whose filename (without extension) is a Zwift ID, validates and deserializes it into a DTO,
    then converts it to a domain item. The Zwift ID is extracted from the filename and assigned to the resulting item.

    Args:
        file_path (str): Path to the JSON file. The filename (without extension) must be the Zwift ID.
        data_transfer_class (type[DTO]): DTO class type for validation/deserialization.
        function_to_translate_from_dto_to_corresponding_item (Callable[[DTO], T]): Function to convert DTO to domain item.

    Returns:
        tuple:
            zwift_id (str | None): Zwift ID extracted from filename, or None if error.
            item (T | None): The constructed domain item with zwift_id set, or None if error.
            error_message (str | None): Error message if reading or validation fails, otherwise None.

    Notes:
        - If reading or validation fails, zwift_id and item are None and error_message contains details.
        - The function does not log errors; error handling is delegated to the caller.
    """
    file_name = Path(file_path).name
    try:
        inputjson = read_text_from_path(Path(file_path))
    except Exception as err:
        return None, None, f"Failed to read file: {file_name}. Error: {err}"

    try:
        something = json.loads(inputjson)
        dto = data_transfer_class.model_validate(something, strict=True)
        # dto = JghSerialization.validate(inputjson, data_transfer_class)
        # dto = cast(DTO, dto)
    except Exception as err:
        return None, None, f"Validation failed for file: {file_name}. Error: {err}"

    # Extract the Zwift ID from the filename by removing its extension.
    # For example, "1234567.json" yields zwift_id = "1234567".
    filename_fragment = Path(file_name).stem
    item = function_to_translate_from_dto_to_corresponding_item(dto)
    item.zwift_id = filename_fragment
    return filename_fragment, item, None


def read_many_files_named_by_zwift_id_to_dict_sync[T: HasZwiftId, DTO: BaseModel](
    dirpath: Path,
    specified_zwift_ids: list[str] | None,
    data_transfer_class: type[DTO],
    corresponding_item_class: type[T],
    function_to_translate_from_dto_to_corresponding_item: Callable[[DTO], T],
) -> dict[str, T]:
    """
    Reads JSON files from a directory where each filename (without extension) represents a Zwift ID.
    Validates and deserializes each file into a DTO, then converts it to a domain item.
    Each error encountered during reading or validation is logged individually using structured logging.

    Args:
        dirpath (Path): Directory containing the JSON files.
        specified_zwift_ids (list[str] | None): List of Zwift IDs to filter files, or None to include all.
        data_transfer_class (type[DTO]): DTO class type for validation/deserialization.
        corresponding_item_class (type[T]): Domain item class type.
        function_to_translate_from_dto_to_corresponding_item (Callable[[DTO], T]): Function to convert DTO to domain item.

    Returns:
        dict[str, T]: Dictionary mapping Zwift ID (str) to domain item (T) for successfully processed files.

    Raises:
        AlertMessageError: If the directory is invalid or no files are found.

    Notes:
        - Only files with valid Zwift IDs and passing validation are included in the result.
        - Each file error is logged individually via log_event.
        - A summary log entry is emitted after processing all files.
    """
    throw_if_dirpath_invalid_or_not_exists(dirpath)

    answer: dict[str, T] = {}

    file_paths, message = find_all_file_paths_in_folder(dirpath, specified_zwift_ids, ".json")

    if file_paths is None:
        log_event(logger, message=f"File discovery failed: {message}", level=logging.ERROR)
        raise AlertMessageError(message=f"File discovery failed: {message}")
    elif not file_paths:
        log_event(
            logger, message=f"No JSON files found in directory: {dirpath}. Details: {message}", level=logging.ERROR
        )
        return {}

    def _read_one(file_path: str) -> tuple[str | None, T | None, str | None]:
        return read_file_named_by_zwift_id_to_tuple_sync(
            file_path, data_transfer_class, function_to_translate_from_dto_to_corresponding_item
        )

    with ThreadPoolExecutor() as executor:
        futures = {executor.submit(_read_one, fp): fp for fp in file_paths}
        for future in as_completed(futures):
            zwift_id, item, error = future.result()
            if error is not None:
                log_event(logger, message=error, level=logging.ERROR)
            elif zwift_id and item:
                answer[zwift_id] = item

    log_event(
        logger,
        message=f"Imported {len(answer)} profiles from {len(file_paths)} files. Skipped {len(file_paths) - len(answer)} bad files.",
        level=logging.INFO,
    )
    return answer


def read_zwiftdto_files_to_item_dict_sync(
    dirpath: Path, specified_zwift_ids: list[str] | None
) -> dict[str, ZwiftRiderProfileItem]:
    answer = read_many_files_named_by_zwift_id_to_dict_sync(
        dirpath,
        specified_zwift_ids,
        ZwiftRiderProfileDTO,
        ZwiftRiderProfileItem,
        ZwiftRiderProfileItem.from_data_transfer_object,
    )
    return answer


def read_zwiftracingappdto_files_to_item_dict_sync(
    dirpath: Path, specified_zwift_ids: list[str] | None
) -> dict[str, ZwiftRacingAppItem]:
    answer = read_many_files_named_by_zwift_id_to_dict_sync(
        dirpath,
        specified_zwift_ids,
        ZwiftRacingAppDTO,
        ZwiftRacingAppItem,
        ZwiftRacingAppItem.from_data_transfer_object,
    )
    return answer


def read_zwiftpower_90_day_best_watts_dto_files_to_item_dict_sync(
    dirpath: Path, specified_zwift_ids: list[str] | None
) -> dict[str, ZwiftPower90DayBestWattsItem]:
    answer = read_many_files_named_by_zwift_id_to_dict_sync(
        dirpath,
        specified_zwift_ids,
        ZwiftPowerGraphWattsDTO,
        ZwiftPower90DayBestWattsItem,
        ZwiftPower90DayBestWattsItem.from_zwiftpower_graph_watts_dto,
    )
    return answer
