"""
N.B. THIS CONCISE TOOL IS USED DIRECTLY IN THE BRUTE PRODUCTION
PIPELINE. It builds on all the previous tools.

Each time a batch of raw data is received from DaveK, run this script (main)
to generate a master JSON dictionary file of all actively racing club
members, with all relevant data aggregated in a RiderComputeItem for each
rider. A batch of raw data consists of several thousand files.
The master JSON dictionary file for July 2025 data contains 431 riders.

Copy the JSON file manually into the data folder in Zsun01,
carefully following the naming convention there and updating
storage_config.py accordingly. Older JSON files remain in the data folder
for posterity.

This tool aggregates, models, and exports comprehensive rider data for
all eligible club members using multiple data sources and power curve
models. As long as the riders are eligible, they are included
regardless of the fidelity of their best fit curves.

The script performs the following steps:
- Configures logging for the application.
- Loads Zwift, ZwiftPower, and ZwiftRacingApp profiles, as well as best
  power data, using a unified data rider_repository.
- Identifies the set of eligible riders with complete and valid data
  across all sources.
- Retrieves and applies precomputed power curve fitting results for
  each rider.
- Constructs a unified rider data object for each member, combining
  demographic, performance, and modeled metrics.
- Filters out riders without valid curve fitting results.
- Exports the full set of rider profiles to both JSON and Excel files
  for use by Brute in production.

Important note about ordering and responsibilities:
- Sorting of domain items and mapping to DTOs is performed by the caller
  (`main`). `export_and_upload_dtos` expects an
  insertion-ordered dict whose values are DTO instances (pydantic models).
- `export_and_upload_dtos` is responsible only for building root models
  (dict-root and list-root), writing the JSON/XLSX files and uploading the
  JSON blobs (including dated archive copies) to Azure. It intentionally does
  not perform sorting or domain->DTO mapping; those responsibilities belong
  to the caller so ordering semantics are explicit and under caller control.

This tool demonstrates large-scale data integration, model application,
and dataset preparation for club-level cycling analytics and reporting.
"""

import asyncio
import logging
import time
from pathlib import Path
from typing import Any

import pandas as pd

from jgh_azure_storage_service_client import AzureStorageServiceClient
from jgh_dictionary import JghDictionary
from jgh_exceptions import AlertMessageError
from jgh_formatting import format_timestamp_as_yyyy_mm_dd
from jgh_internet_helpers import throw_if_no_internet_connection
from jgh_list import JghList
from jgh_path_helpers import throw_if_any_dirpath_invalid_or_not_exists, throw_if_any_filename_invalid
from jgh_read_write import (
    write_dataframe_as_csv_file,
    write_dataframe_as_xlsx_file,
    write_text_with_json_file_extension,
)
from jgh_string import format_elapsed_seconds_for_display, make_pretty_count_of_bytes
from repository_of_riders import RepositoryOfRiders
from repository_of_routes import RepositoryOfRoutes
from rider_aliases_dto import RiderAliasesDtoDictModel, RiderAliasesDtoListModel
from rider_aliases_item import RiderAliasesItem
from rider_compute_dto import RiderComputeDtoDictModel, RiderComputeDtoListModel
from rider_compute_item import RiderComputeItem
from rider_stats_dto import RiderStatsDtoDictModel, RiderStatsDtoListModel
from rider_stats_item import RiderStatsItem
from route_item import RouteItem
from storage_config import (
    AZURE_ACCOUNTNAME_ZSUN,
    AZURE_BLOBNAME_RIDER_ALIASES_DTO_DICT,
    AZURE_BLOBNAME_RIDER_ALIASES_DTO_LIST,
    AZURE_BLOBNAME_RIDER_ALIASES_DTO_LIST_AS_CSV,
    AZURE_BLOBNAME_RIDER_COMPUTE_DTO_DICT,
    AZURE_BLOBNAME_RIDER_COMPUTE_DTO_LIST,
    AZURE_BLOBNAME_RIDER_COMPUTE_DTO_LIST_AS_CSV,
    AZURE_BLOBNAME_RIDER_STATS_DTO_DICT,
    AZURE_BLOBNAME_RIDER_STATS_DTO_LIST,
    AZURE_BLOBNAME_RIDER_STATS_DTO_LIST_AS_CSV,
    AZURE_CONTAINERNAME_ZSUN,
    AZURE_CONTAINERNAME_ZSUN_BACK,
    DIRPATH_RIDER_ALIASES_DTO,
    DIRPATH_RIDER_COMPUTE_DTO,
    DIRPATH_RIDER_STATS_DTO,
    DIRPATH_TEAM_MEMBER_DTO,
    DIRPATH_VISUAL_STUDIO_PYTHON_PROJECT,
    DIRPATH_ZWIFT_FILES,
    DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES,
    DIRPATH_ZWIFTRACINGAPP_FILES,
    FILENAME_RIDER_ALIASES_DTO_CSV_LIST,
    FILENAME_RIDER_ALIASES_DTO_JSON_DICT,
    FILENAME_RIDER_ALIASES_DTO_JSON_LIST,
    FILENAME_RIDER_ALIASES_DTO_XLSX_LIST,
    FILENAME_RIDER_COMPUTE_DTO_CSV_LIST,
    FILENAME_RIDER_COMPUTE_DTO_JSON_DICT,
    FILENAME_RIDER_COMPUTE_DTO_JSON_LIST,
    FILENAME_RIDER_COMPUTE_DTO_XLSX_LIST,
    FILENAME_RIDER_STATS_DTO_CSV_LIST,
    FILENAME_RIDER_STATS_DTO_JSON_DICT,
    FILENAME_RIDER_STATS_DTO_JSON_LIST,
    FILENAME_RIDER_STATS_DTO_XLSX_LIST,
    FILENAME_TEAM_MEMBER_DTO_JSON_LIST,
    FILEPATH_AZURE_CONNECTION_STRINGS,
)


async def upload_text_to_blob_storage_in_azure(
    storage_account_name: str,
    container_name: str,
    blob_name: str,
    text: str,
) -> str:
    azure_client = AzureStorageServiceClient(Path(FILEPATH_AZURE_CONNECTION_STRINGS))
    url_of_uploaded_blob = await azure_client.upload_string_to_block_blob_async(
        storage_account_name, container_name, blob_name, text, True, False
    )
    return url_of_uploaded_blob


# HEAP POWERFUL TOOL
async def main(route_name: str) -> None:
    print("starting script\n")
    logger = logging.getLogger()

    try:
        throw_if_any_dirpath_invalid_or_not_exists(
            [
                Path(DIRPATH_ZWIFT_FILES),
                Path(DIRPATH_ZWIFTRACINGAPP_FILES),
                # Path(DIRPATH_ZWIFTPOWER_PROFILE_PAGE),
                Path(DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES),
                Path(DIRPATH_VISUAL_STUDIO_PYTHON_PROJECT),
                Path(DIRPATH_RIDER_ALIASES_DTO),
            ]
        )
    except Exception as err:
        logger.error(f"Directory validation error: {err}", exc_info=True)
        print(err)
        return
    try:
        throw_if_any_filename_invalid(
            [
                FILENAME_RIDER_COMPUTE_DTO_JSON_DICT,
                FILENAME_RIDER_COMPUTE_DTO_XLSX_LIST,
                FILENAME_RIDER_ALIASES_DTO_JSON_DICT,
                FILENAME_RIDER_ALIASES_DTO_XLSX_LIST,
            ]
        )
    except Exception as err:
        logger.error(f"Filename validation error: {err}", exc_info=True)
        print(err)
        return
    print("dir_paths and filenames validated.")
    print("\nTHE MEAT: populate repository of riders.")

    route: RouteItem = RepositoryOfRoutes.get_route_item(route_name)

    start_time = time.time()
    rider_repository: RepositoryOfRiders = RepositoryOfRiders()
    rider_repository.populate_repository(
        None,
        DIRPATH_ZWIFT_FILES,
        DIRPATH_ZWIFTRACINGAPP_FILES,
        DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES,
        DIRPATH_TEAM_MEMBER_DTO,
        FILENAME_TEAM_MEMBER_DTO_JSON_LIST,
        route,
    )
    elapsed = time.time() - start_time
    print(f"\nrider_repository populated in: {format_elapsed_seconds_for_display(elapsed)}")
    print(f"ended up with {rider_repository.get_count_of_rider_compute_items()} curve fitted computed riders.")

    print(
        "\nBuilding DTO dicts for Task #1 (RiderComputeItem), Task #2 (RiderStatsItem) and Task #3 (RiderAliasesItem)..."
    )

    items_rb = rider_repository.get_rider_compute_items_by_zwift_id(None)
    sorted_items_rb = (
        JghList(items_rb.items())
        .order_by(
            lambda kv: kv[1].get_zwiftpower_ftp_wkg() if hasattr(kv[1], "get_zwiftpower_ftp_wkg") else 0.0,
            descending=True,  # highest w/kg first
        )
        .then_by(lambda kv: kv[1].name.casefold())  # ties: alphabetical by name
    )
    dto_dict_rb = JghDictionary(sorted_items_rb).map_values(RiderComputeItem.to_dataTransferObject)
    for row_num, (_, item) in enumerate(dto_dict_rb.items(), start=1):
        item.row = row_num

    def _safe_zwift_zftp_wkg(value_obj: RiderStatsItem) -> float:
        try:
            val = getattr(value_obj, "zwift_zftp_wkg", 0.0)
            if val is None:
                return 0.0
            return float(val)
        except Exception:
            return 0.0

    items_rs = rider_repository.get_rider_stats_items_by_zwift_id(None)
    sorted_items_rs = (
        JghList(items_rs.items())
        .order_by(lambda kv: _safe_zwift_zftp_wkg(kv[1]), descending=True)  # highest w/kg first
        .then_by(lambda kv: kv[1].name.casefold())  # ties: alphabetical by name
    )

    dto_dict_rs = JghDictionary(sorted_items_rs).map_values(RiderStatsItem.to_dataTransferObject)
    for row_num, (_, rs_item) in enumerate(dto_dict_rs.items(), start=1):
        rs_item.row = row_num

    items_ra = rider_repository.get_rider_aliases_items_by_zwift_id(None)
    sorted_items_ra = (
        JghList(items_ra.items())
        .order_by(lambda kv: kv[1].alias_rider_stats_item.casefold())  # alphabetical by name
        .then_by(lambda kv: kv[0])  # ties: by zwift id
    )
    dto_dict_ra = JghDictionary(sorted_items_ra).map_values(RiderAliasesItem.to_dataTransferObject)
    for row_num, (_, ra_item) in enumerate(dto_dict_ra.items(), start=1):
        ra_item.row = row_num

    # Tasks #1, #2 and #3 write to independent directories and blobs — run concurrently.
    print(
        "\nTask #1, Task #2 and Task #3: distributing RiderComputeItem, RiderStatsItem and RiderAliasesItem records concurrently"
    )
    # fmt: off
    await asyncio.gather(
        export_and_upload_dtos(
            dto_by_key          = dto_dict_rb,
            dict_model_cls      = RiderComputeDtoDictModel,
            list_model_cls      = RiderComputeDtoListModel,
            output_dir          = DIRPATH_RIDER_COMPUTE_DTO,
            json_dict_filename  = FILENAME_RIDER_COMPUTE_DTO_JSON_DICT,
            json_list_filename  = FILENAME_RIDER_COMPUTE_DTO_JSON_LIST,
            excel_list_filename = FILENAME_RIDER_COMPUTE_DTO_XLSX_LIST,
            csv_list_filename   = FILENAME_RIDER_COMPUTE_DTO_CSV_LIST,
            json_dict_blobname  = AZURE_BLOBNAME_RIDER_COMPUTE_DTO_DICT,
            json_list_blobname  = AZURE_BLOBNAME_RIDER_COMPUTE_DTO_LIST,
            csv_list_blobname   = AZURE_BLOBNAME_RIDER_COMPUTE_DTO_LIST_AS_CSV,
            logger              = logger,
        ),
        export_and_upload_dtos(
            dto_by_key          = dto_dict_rs,
            dict_model_cls      = RiderStatsDtoDictModel,
            list_model_cls      = RiderStatsDtoListModel,
            output_dir          = DIRPATH_RIDER_STATS_DTO,
            json_dict_filename  = FILENAME_RIDER_STATS_DTO_JSON_DICT,
            json_list_filename  = FILENAME_RIDER_STATS_DTO_JSON_LIST,
            excel_list_filename = FILENAME_RIDER_STATS_DTO_XLSX_LIST,
            csv_list_filename   = FILENAME_RIDER_STATS_DTO_CSV_LIST,
            json_dict_blobname  = AZURE_BLOBNAME_RIDER_STATS_DTO_DICT,
            json_list_blobname  = AZURE_BLOBNAME_RIDER_STATS_DTO_LIST,
            csv_list_blobname   = AZURE_BLOBNAME_RIDER_STATS_DTO_LIST_AS_CSV,
            logger              = logger,
        ),
        export_and_upload_dtos(
            dto_by_key          = dto_dict_ra,
            dict_model_cls      = RiderAliasesDtoDictModel,
            list_model_cls      = RiderAliasesDtoListModel,
            output_dir          = DIRPATH_RIDER_ALIASES_DTO,
            json_dict_filename  = FILENAME_RIDER_ALIASES_DTO_JSON_DICT,
            json_list_filename  = FILENAME_RIDER_ALIASES_DTO_JSON_LIST,
            excel_list_filename = FILENAME_RIDER_ALIASES_DTO_XLSX_LIST,
            csv_list_filename   = FILENAME_RIDER_ALIASES_DTO_CSV_LIST,
            json_dict_blobname  = AZURE_BLOBNAME_RIDER_ALIASES_DTO_DICT,
            json_list_blobname  = AZURE_BLOBNAME_RIDER_ALIASES_DTO_LIST,
            csv_list_blobname   = AZURE_BLOBNAME_RIDER_ALIASES_DTO_LIST_AS_CSV,
            logger              = logger,
        ),
    )
    # fmt: on

    print("\nwork complete. consult the log files for details.\nyou may close the app. thank you.")


async def export_and_upload_dtos(
    dto_by_key: dict[str, Any],
    dict_model_cls: type[Any],
    list_model_cls: type[Any],
    output_dir: str,
    json_dict_filename: str,
    json_list_filename: str,
    excel_list_filename: str,
    csv_list_filename: str,
    json_dict_blobname: str,
    json_list_blobname: str,
    csv_list_blobname: str,
    logger: logging.Logger,
) -> None:
    """
    Expects `dto_by_key` to be an insertion-ordered dict mapping id -> DTO (pydantic model).
    Serializes DTOs to two JSON formats (dict & list), writes an Excel file, and uploads
    both JSON blobs (and dated archive copies) to Azure.
    """
    try:
        # Basic validation
        if not isinstance(dto_by_key, dict):
            raise TypeError("dto_by_key must be a dict[str, DTO]")

        # Defensive: ensure DTOs provide the pydantic API used below
        for key, dto in dto_by_key.items():
            if not hasattr(dto, "model_dump") or not hasattr(dto, "model_fields"):
                raise TypeError(f"Value for key '{key}' is not a compatible DTO (missing model_dump/model_fields)")

        # Serialize dict-root model (preserves ordering)
        dict_model_instance = dict_model_cls(dto_by_key)
        dto_dict_json = dict_model_instance.model_dump_json(exclude_none=False)

        # Serialize list-root model
        dto_list = list(dto_by_key.values())
        list_model_instance = list_model_cls(dto_list)
        dto_list_json = list_model_instance.model_dump_json(exclude_none=False)

        logger.info(f"Serialized {len(dto_by_key)} DTOs.")
    except Exception as e:
        logger.error(f"Error during serialization: {e}", exc_info=True)
        raise

    try:
        # Write JSON files for dict and list formats
        write_text_with_json_file_extension(Path(output_dir), json_dict_filename, dto_dict_json)
        write_text_with_json_file_extension(Path(output_dir), json_list_filename, dto_list_json)
        print(f"Saved JSON file: {json_dict_filename}")
        print(f"Saved JSON file: {json_list_filename}")
        logger.info("JSON files written successfully.")
    except Exception as e:
        logger.error(f"Error writing JSON files: {e}", exc_info=True)
        raise

    dto_list_dataframe_column_order = list(dto_list[0].model_fields.keys())
    dto_list_dataframe_rows = [dto.model_dump(exclude_none=False) for dto in dto_list]
    dto_list_as_dataframe = pd.DataFrame(dto_list_dataframe_rows, columns=dto_list_dataframe_column_order)
    dto_list_as_csv = dto_list_as_dataframe.to_csv(index=False)

    try:
        # Write Excel file for list format (dict-root doesn't lend itself to tabular format)
        write_dataframe_as_xlsx_file(Path(output_dir), excel_list_filename, dto_list_as_dataframe)
        print(f"Saved .xlsx file: {excel_list_filename}")
        logger.info("Excel file written successfully.")
    except Exception as e:
        logger.error(f"Error writing .xlsx file: {e}", exc_info=True)
        raise

    try:
        # Write csv file for list format (dict-root doesn't lend itself to tabular format)
        write_dataframe_as_csv_file(Path(output_dir), csv_list_filename, dto_list_as_dataframe)
        print(f"Saved CSV file: {csv_list_filename}")
        logger.info("CSV file written successfully.")
    except Exception as e:
        logger.error(f"Error writing CSV file: {e}", exc_info=True)
        raise

    try:
        throw_if_no_internet_connection()

        # Upload dated archive copies to Azure (separate container for archival storage, not used by live apps)
        date: str = format_timestamp_as_yyyy_mm_dd()
        archived_dict_blob_name = f"{date}_{json_dict_blobname}"
        archived_list_blob_name = f"{date}_{json_list_blobname}"
        archived_list_blob_as_csv_name = f"{date}_{csv_list_blobname}"

        # All five uploads are independent — fire them concurrently.
        upload_results = await asyncio.gather(
            upload_text_to_blob_storage_in_azure(
                AZURE_ACCOUNTNAME_ZSUN, AZURE_CONTAINERNAME_ZSUN, json_dict_blobname, dto_dict_json
            ),
            upload_text_to_blob_storage_in_azure(
                AZURE_ACCOUNTNAME_ZSUN, AZURE_CONTAINERNAME_ZSUN, json_list_blobname, dto_list_json
            ),
            upload_text_to_blob_storage_in_azure(
                AZURE_ACCOUNTNAME_ZSUN, AZURE_CONTAINERNAME_ZSUN_BACK, archived_dict_blob_name, dto_dict_json
            ),
            upload_text_to_blob_storage_in_azure(
                AZURE_ACCOUNTNAME_ZSUN, AZURE_CONTAINERNAME_ZSUN_BACK, archived_list_blob_name, dto_list_json
            ),
            upload_text_to_blob_storage_in_azure(
                AZURE_ACCOUNTNAME_ZSUN, AZURE_CONTAINERNAME_ZSUN_BACK, archived_list_blob_as_csv_name, dto_list_as_csv
            ),
        )

        upload_log = [
            (upload_results[0], len(dto_dict_json.encode("utf-8"))),
            (upload_results[1], len(dto_list_json.encode("utf-8"))),
            (upload_results[2], len(dto_dict_json.encode("utf-8"))),
            (upload_results[3], len(dto_list_json.encode("utf-8"))),
            (upload_results[4], len(dto_list_as_csv.encode("utf-8"))),
        ]
        for url, size in upload_log:
            msg = f"Uploaded blob: {url} ({make_pretty_count_of_bytes(size)})"
            print(msg)
            logger.info(msg)

    except Exception as e:
        logger.error(f"Error uploading to Azure: {e}", exc_info=True)
        raise


# runner
if __name__ == "__main__":
    from jgh_logging import log_event, setup_json_logging
    from storage_config import DIRPATH_LOGGING

    setup_json_logging(DIRPATH_LOGGING)
    logger = logging.getLogger()

    try:
        throw_if_no_internet_connection()

        this_route_name = "castle_park_sprint"

        start_time = time.time()
        asyncio.run(main(this_route_name))
        end_time = time.time()

        success_msg = f"Main execution completed successfully in {end_time - start_time:.2f} seconds."
        log_event(logger, message=success_msg, level=logging.INFO)
        print(f"\n{success_msg}\n")
    except AlertMessageError as alert_err:
        log_event(logger, message=alert_err.message, level=logging.INFO, exception=alert_err)
        print(f"{alert_err.message}\n")
    except Exception as ex:
        log_event(
            logger, message=f"Unhandled Exception: {ex}", level=logging.ERROR, exception=ex
        )  # Pass the original exception object
        print(f"Unhandled Exception: {ex}\n\nPlease check the logs for details.\n\nDirpath: {DIRPATH_LOGGING}\n")
