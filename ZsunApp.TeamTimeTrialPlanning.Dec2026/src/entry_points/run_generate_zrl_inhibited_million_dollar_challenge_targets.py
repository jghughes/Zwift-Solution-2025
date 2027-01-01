import asyncio
import json
import logging
import time
from pathlib import Path

from pydantic import TypeAdapter

from application_exceptions import AlertMessageError
from azure_blob_storage_service_client import AzureBlobStorageServiceClient
from file_path_validation import throw_if_any_dirpath_invalid_or_not_exists, throw_if_any_filename_invalid
from internet_connectivity import throw_if_no_internet_connection
from number_and_time_formatting import format_byte_count_for_display
from paceline_plan_search_formulae import show_table_of_30sec_pull_and_one_hour_solo_speeds_for_all_riders
from paceline_rotation_planning_formulae import order_paceline_by_desired_order_of_riders
from repository_of_team_rosters import RepositoryOfTeamRosters
from rider_compute_dto import RiderComputeDto
from rider_compute_item import RiderComputeItem
from storage_config import (
    AZURE_ACCOUNTNAME_ZSUN,
    AZURE_BLOBNAME_RIDER_COMPUTE_DTO_LIST,
    AZURE_CONTAINERNAME_ZSUN,
    DIRPATH_VISUAL_STUDIO_PYTHON_PROJECT,
    FILENAME_RIDER_COMPUTE_DTO_JSON_LIST,
    FILEPATH_AZURE_CONNECTION_STRINGS,
)
from team_time_trial_storage_config import DIRPATH_TEAM_TIME_TRIAL_PUBLIC_DOCUMENTS
from zwift_id_base import lookup_items_by_zwift_id


# HEAP POWERFUL
async def _generate_team_targets() -> None:
    print("Tool starting")

    try:
        throw_if_any_dirpath_invalid_or_not_exists(
            [Path(DIRPATH_VISUAL_STUDIO_PYTHON_PROJECT), Path(DIRPATH_TEAM_TIME_TRIAL_PUBLIC_DOCUMENTS)]
        )
    except Exception as err:
        print(err)
        return

    try:
        throw_if_any_filename_invalid([FILENAME_RIDER_COMPUTE_DTO_JSON_LIST])
    except Exception as err:
        print(err)
        return

    # ===========================
    print(
        f"\ndownloading riderDto from Azure Blob Storage\n   Account: {AZURE_ACCOUNTNAME_ZSUN}\n   Container: {AZURE_CONTAINERNAME_ZSUN}\n   Blob: {AZURE_BLOBNAME_RIDER_COMPUTE_DTO_LIST}"
    )
    # ===========================

    try:
        azure_client = AzureBlobStorageServiceClient(Path(FILEPATH_AZURE_CONNECTION_STRINGS))

        blob_as_bytes: bytes = await azure_client.download_block_blob_as_bytes_async(
            AZURE_ACCOUNTNAME_ZSUN, AZURE_CONTAINERNAME_ZSUN, AZURE_BLOBNAME_RIDER_COMPUTE_DTO_LIST
        )
        blob_size = format_byte_count_for_display(len(blob_as_bytes))
        # ===========================
        print(f"\ndownloaded {blob_size}")
        # ===========================
        blob_as_text = blob_as_bytes.decode("utf-8")

        something = json.loads(blob_as_text)
        list_of_rider_dto: list[RiderComputeDto] = TypeAdapter(list[RiderComputeDto]).validate_python(
            something, strict=True
        )
        list_of_rider_item: list[RiderComputeItem] = RiderComputeItem.from_data_transfer_objects(list_of_rider_dto)

        dict_of_rider_item: dict[str, RiderComputeItem] = {
            rider_dataclasses.zwift_id: rider_dataclasses for rider_dataclasses in list_of_rider_item
        }
        print(f"\ncount of riders: {len(list_of_rider_dto)}")
    except Exception as e:
        print(f"rider data not obtained.\n - Error message: {e}")
        return

    try:
        _rider_zwift_ids: list[str] = RepositoryOfTeamRosters.get_zwift_ids_of_riders_on_a_team(_team_name)
        full_team_of_riders: list[RiderComputeItem] = lookup_items_by_zwift_id(
            _rider_zwift_ids, dict_of_rider_item, RiderComputeItem
        )
    except Exception:
        print("Team '{_team_name}' not found:\n - Error message:\n - {e}")
        return

    riders = order_paceline_by_desired_order_of_riders(full_team_of_riders)

    show_table_of_30sec_pull_and_one_hour_solo_speeds_for_all_riders(riders)

    # ===========================
    print("\nTask #1: computing Million Dollar Prize 16 MINUTE 90-day best...\n")
    # ===========================

    for r in riders:
        watts = r.get_n_second_curvefit_watts(960)
        wkg = r.get_watts_per_kg(watts)
        print(f" - {r.name:20} {r.velo_cat_name_30_days:10} {watts:3.0f}w {wkg:4.1f}w/kg")

    print("\nwork complete.\n")
    print("\nyou may close the app. thank you.\n")


if __name__ == "__main__":
    from json_logging import log_event, setup_json_logging
    from storage_config import DIRPATH_LOGGING

    setup_json_logging(DIRPATH_LOGGING)
    logger = logging.getLogger()

    try:
        throw_if_no_internet_connection()

        _team_name = "inhibited"

        start_time = time.time()
        asyncio.run(_generate_team_targets())
        end_time = time.time()

        success_msg = f"Success: main execution completed successfully in {end_time - start_time:.2f} seconds."
        log_event(logger, message=success_msg, level=logging.INFO)
        print(f"\n{success_msg}\n")
    except AlertMessageError as alert_err:
        log_event(logger, message=alert_err.message, level=logging.INFO, exception=alert_err)
        print(f"\n{alert_err.message}\n")
    except Exception as ex:
        log_event(
            logger, message=f"Unhandled Exception: {ex}", level=logging.ERROR, exception=ex
        )  # Pass the original exception object
        print(f"\nUnhandled Exception: {ex}\n\nPlease check the logs for details.\n\nDirpath: {DIRPATH_LOGGING}\n\n")
