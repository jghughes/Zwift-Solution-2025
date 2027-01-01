import asyncio
import json
import time
from pathlib import Path

import httpx

from file_reading_and_writing import list_file_paths_recursive, read_text
from internet_connectivity import throw_if_no_internet_connection
from number_and_time_formatting import format_elapsed_seconds_for_display
from storage_config import (
    DIRPATH_CLUB_MEMBERSHIP_LIST,
    DIRPATH_ZWIFT_FILES,
    DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES,
    DIRPATH_ZWIFTRACINGAPP_FILES,
    FILENAME_OF_CLUB_MEMBERSHIP_LIST,
    URL_OF_CLUB_MEMBERSHIP_LIST,
    URL_ROOT_FOR_ZWIFT_FILES,
    URL_ROOT_FOR_ZWIFTPOWER_90_DAY_BEST_FILES,
    URL_ROOT_FOR_ZWIFTRACINGAPP_FILES,
)
from zwiftid_named_file_fetcher import download_and_save_many_files_to_hard_drive_async


async def _fetch_and_save_files(
    list_of_fetch_urls: list[str],
    save_dirpath: str,
    concurrency: int = 20,
    http_client: httpx.AsyncClient | None = None,
) -> list[Path]:
    """
    Fetches files from the given URLs and saves them to the specified directory.
    Prints summary information and returns the list of discovered files.
    Used by _go_fetch_thousands_of_files_from_dk_v2 for the membership list and each kind of file.

    Args:
        list_of_fetch_urls (list[str]): List of file URLs to download.
        save_dirpath (str): Directory path to save the files.
        concurrency (int, optional): Number of concurrent downloads. Defaults to 20.
        http_client (httpx.AsyncClient | None, optional): Shared client to reuse across fetches.

    Returns:
        list[Path]: List of Path objects for the discovered files.
    """
    start_time = time.time()

    throw_if_no_internet_connection()

    await download_and_save_many_files_to_hard_drive_async(
        list_of_fetch_urls, save_dirpath, None, concurrency, http_client
    )
    elapsed = time.time() - start_time

    files_in_save_destination = list_file_paths_recursive(Path(save_dirpath), "*.json")
    print(f"I/O duration        : {format_elapsed_seconds_for_display(elapsed)}")
    print(f"files in save folder: {len(files_in_save_destination)}")
    print(f"save dirpath        : {save_dirpath}")

    return files_in_save_destination


# HEAP POWERFUL TOOL
async def _go_fetch_thousands_of_files_from_dk_v2() -> None:
    print(
        "\nfetch single file from daveK of active members on discord (he uses this list to scrape files from Zwift, ZwiftPower, and ZwiftRacingApp websites\n"
    )
    urls_for_dummy_array_of_one_file = [URL_OF_CLUB_MEMBERSHIP_LIST]
    _ = await _fetch_and_save_files(urls_for_dummy_array_of_one_file, DIRPATH_CLUB_MEMBERSHIP_LIST, concurrency=1)
    json_array_of_zwift_id = read_text(Path(DIRPATH_CLUB_MEMBERSHIP_LIST), FILENAME_OF_CLUB_MEMBERSHIP_LIST)
    array_of_cobbled_together_zwift_id: list[str] = json.loads(json_array_of_zwift_id)
    print(
        f"\nzwift_ids of active members: {len(array_of_cobbled_together_zwift_id)} (we use these zwift_ids to look for Zwift, ZwiftPower90DayBestWatts, and ZwiftRacingApp files on daveK server)"
    )

    urls_for_zwift_files: list[str] = [
        f"{URL_ROOT_FOR_ZWIFT_FILES}{zwift_id}.json" for zwift_id in array_of_cobbled_together_zwift_id
    ]
    urls_for_zwiftpower_90_day_best_files: list[str] = [
        f"{URL_ROOT_FOR_ZWIFTPOWER_90_DAY_BEST_FILES}{zwift_id}.json" for zwift_id in array_of_cobbled_together_zwift_id
    ]
    urls_for_racing_app_files: list[str] = [
        f"{URL_ROOT_FOR_ZWIFTRACINGAPP_FILES}{zwift_id}.json" for zwift_id in array_of_cobbled_together_zwift_id
    ]

    limits = httpx.Limits(max_connections=60, max_keepalive_connections=30)
    async with httpx.AsyncClient(limits=limits) as shared_client:
        print("\nsearch for Zwift, ZwiftPower90DayBestWatts, and ZwiftRacingApp files concurrently")
        await asyncio.gather(
            _fetch_and_save_files(urls_for_zwift_files, DIRPATH_ZWIFT_FILES, concurrency=20, http_client=shared_client),
            _fetch_and_save_files(
                urls_for_zwiftpower_90_day_best_files,
                DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES,
                concurrency=20,
                http_client=shared_client,
            ),
            _fetch_and_save_files(
                urls_for_racing_app_files, DIRPATH_ZWIFTRACINGAPP_FILES, concurrency=20, http_client=shared_client
            ),
        )


# main runner
if __name__ == "__main__":
    import logging

    from application_exceptions import AlertMessageError
    from json_logging import log_event, setup_json_logging
    from storage_config import DIRPATH_LOGGING

    setup_json_logging(DIRPATH_LOGGING)
    logger = logging.getLogger()

    try:
        throw_if_no_internet_connection()

        start_time = time.time()
        asyncio.run(_go_fetch_thousands_of_files_from_dk_v2())
        end_time = time.time()

        success_msg = f"Success: Main execution completed successfully in {end_time - start_time:.2f} seconds. All fetches executed without error."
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
