import time
from pathlib import Path

from file_path_validation import throw_if_any_dirpath_invalid_or_not_exists, throw_if_any_filename_invalid
from number_and_time_formatting import format_elapsed_seconds_for_display
from repository_of_riders import RepositoryOfRiders
from storage_config import (
    DIRPATH_TEAM_MEMBER_DTO,
    DIRPATH_ZWIFT_FILES,
    DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES,
    DIRPATH_ZWIFTRACINGAPP_FILES,
    FILENAME_TEAM_MEMBER_DTO_JSON_LIST,
)
from zwiftpower_90_day_best_watts_item import (
    ZwiftPower90DayBestWattsItem,
)


def validate_dirpaths_and_filenames() -> None:
    """
    Check that the directories and filename needed to populate the rider repository are valid.
    Raises:
        Exception: If any required directory or filename is invalid or does not exist.
    """
    throw_if_any_dirpath_invalid_or_not_exists(
        [
            Path(DIRPATH_ZWIFT_FILES),
            Path(DIRPATH_ZWIFTRACINGAPP_FILES),
            Path(DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES),
            Path(DIRPATH_TEAM_MEMBER_DTO),
        ]
    )
    throw_if_any_filename_invalid([FILENAME_TEAM_MEMBER_DTO_JSON_LIST])


def load_zwiftpower_90_day_best_watts_and_names_of_active_racers() -> tuple[
    dict[str, ZwiftPower90DayBestWattsItem], dict[str, str]
]:
    start_time = time.time()
    rider_repository: RepositoryOfRiders = RepositoryOfRiders()
    rider_repository.populate_repository(
        None,
        DIRPATH_ZWIFT_FILES,
        DIRPATH_ZWIFTRACINGAPP_FILES,
        DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES,
        DIRPATH_TEAM_MEMBER_DTO,
        FILENAME_TEAM_MEMBER_DTO_JSON_LIST,
        None,
    )
    elapsed = time.time() - start_time
    print(f"\nrider_repository populated in: {format_elapsed_seconds_for_display(elapsed)}")
    print(f"ended up with {rider_repository.get_count_of_rider_compute_items()} active racers.")

    active_racers = rider_repository.get_rider_compute_items_by_zwift_id(None)
    zwift_ids_of_active_racers: list[str] = list(active_racers.keys())
    names_by_zwift_id: dict[str, str] = {zwift_id: item.name for zwift_id, item in active_racers.items()}

    # An empty ID list would make the repository return every rider, not none
    if not zwift_ids_of_active_racers:
        return {}, names_by_zwift_id

    return (
        rider_repository.get_zwiftpower_90_day_best_watts_items_by_zwift_id(zwift_ids_of_active_racers),
        names_by_zwift_id,
    )
