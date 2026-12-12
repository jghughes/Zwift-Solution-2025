import logging
import time
from pathlib import Path

import pandas as pd

from fatigue_curve_fit_dto import FatigueCurveFitDTO
from fatigue_curve_fit_item import FatigueCurveFitItem
from jgh_exceptions import AlertMessageError
from jgh_list import JghList
from jgh_logging import log_event, setup_json_logging
from jgh_path_helpers import throw_if_any_dirpath_invalid_or_not_exists, throw_if_any_filename_invalid
from jgh_power_curve_fitting import (
    do_curve_fit_with_exponential_fatigue_model,
)
from jgh_read_write import write_dataframe_as_xlsx_file
from jgh_string import format_seconds_to_hh_mm_ss
from repository_of_riders import RepositoryOfRiders
from storage_config import (
    DIRPATH_LOGGING,
    DIRPATH_RUBBISH_SCRATCHPAD,
    DIRPATH_TEAM_MEMBER_DTO,
    DIRPATH_ZWIFT_FILES,
    DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES,
    DIRPATH_ZWIFTRACINGAPP_FILES,
    FILENAME_TEAM_MEMBER_DTO_JSON_LIST,
)
from zwiftpower_flattened_90_day_watts_item import (
    ZwiftPowerFlattened90dayWattsItem,
)

# TODO: replace these placeholders with the real output location
DIRPATH_FATIGUE_CURVE_FIT_OUTPUT = r"C:\placeholder\dirpath\for\fatigue_curve_fit_output"
FILENAME_FATIGUE_CURVE_FIT_XLSX = "fatigue_curve_fit_time_constant_analysis.xlsx"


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


def load_90day_best_graphs_and_names_of_members_who_are_active_racers() -> tuple[
    dict[str, ZwiftPowerFlattened90dayWattsItem], dict[str, str]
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
    print(f"\nrider_repository populated in: {format_seconds_to_hh_mm_ss(elapsed)}")
    print(f"ended up with {rider_repository.get_count_of_RiderComputeItems()} active racers.")

    active_racers = rider_repository.get_dict_of_RiderComputeItem_by_ids(None)
    zwiftIDs_of_active_racers: list[str] = list(active_racers.keys())
    names_by_zwiftID: dict[str, str] = {zwiftID: item.name for zwiftID, item in active_racers.items()}

    # An empty ID list would make the repository return every rider, not none
    if not zwiftIDs_of_active_racers:
        return {}, names_by_zwiftID

    return rider_repository.get_dict_of_ZwiftPower90dayWattsItem_by_ids(zwiftIDs_of_active_racers), names_by_zwiftID


def tabulate_and_print_curve_fits(all_riders: JghList[FatigueCurveFitItem]) -> None:
    from tabulate import tabulate

    table: list[list[object]] = [
        [rider.rider_name, rider.zwiftID, rider.p_max_watts, rider.p_vo2max_watts, rider.fatigue_time_constant_seconds]
        for rider in all_riders
    ]
    table_description = "Determine the fatigue time constant in the sprint zone for all riders"
    headers = ["Rider", "ZwiftID", "Pmax (w)", "Pvo2max (w)", "Fatigue Time Constant (s)"]
    print(f"{table_description}:\n" + tabulate(table, headers=headers, tablefmt="plain", disable_numparse=True))


def run_fatigue_time_constant_optimisation_in_sprint_zone_for_a_rider(
    zwiftID: str, rider_name: str, watts_graph: ZwiftPowerFlattened90dayWattsItem
) -> FatigueCurveFitItem | None:
    """
    Returns the curve fit with the lowest RMSE across the range of time constants, or None if the rider's data
    cannot be fitted (too few non-zero points, or no convergence).
    """

    range_of_time_constants_to_explore: list[float] = [10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60]

    curve_fits_across_range: JghList[FatigueCurveFitItem] = JghList[FatigueCurveFitItem]()

    x_y_coords_exponential_fatigue = watts_graph.export_x_y_ordinates_for_exponential_fatigue_modelling()

    for fatigue_time_constant in range_of_time_constants_to_explore:
        try:
            p_max_watts, p_vo2max_watts, tau_seconds, r2, rmse, _ = do_curve_fit_with_exponential_fatigue_model(
                x_y_coords_exponential_fatigue, fatigue_time_constant
            )
        except (ValueError, RuntimeError):
            continue

        curve_fits_across_range.append(
            FatigueCurveFitItem(
                zwiftID=zwiftID,
                rider_name=rider_name,
                p_max_watts=p_max_watts,
                p_vo2max_watts=p_vo2max_watts,
                fatigue_time_constant_seconds=tau_seconds,
                r2=r2,
                rmse_exponential=rmse,
            )
        )

    if not curve_fits_across_range:
        return None

    return curve_fits_across_range.min_by(lambda result: result.rmse_exponential)


def run_fatigue_time_constant_optimisation_in_sprint_zone_for_all_riders() -> None:
    """
    Run the fatigue time constant optimisation in the sprint zone.
    """
    # Read the ZwiftPower 90-day watts DTO files into a dictionary
    zwiftpower_90_day_watts_dict, names_by_zwiftID = load_90day_best_graphs_and_names_of_members_who_are_active_racers()

    fits: list[FatigueCurveFitItem | None] = [
        run_fatigue_time_constant_optimisation_in_sprint_zone_for_a_rider(
            zwiftID, names_by_zwiftID.get(zwiftID, ""), watts_graph
        )
        for zwiftID, watts_graph in zwiftpower_90_day_watts_dict.items()
    ]
    successful_fits = [fit for fit in fits if fit is not None]
    skipped_count = len(fits) - len(successful_fits)
    if skipped_count:
        print(f"\nSkipped {skipped_count} rider(s) whose data could not be fitted.")

    if not successful_fits:
        print("\nNo rider could be fitted, so there is nothing to report.")
        return

    all_riders = JghList[FatigueCurveFitItem](successful_fits).order_by(
        lambda result: result.fatigue_time_constant_seconds
    )

    tabulate_and_print_curve_fits(all_riders)

    print("Summary\n")
    rider_with_smallest_time_constant = all_riders.min_by(lambda result: result.fatigue_time_constant_seconds)
    rider_with_median_time_constant = all_riders.median_by(lambda result: result.fatigue_time_constant_seconds)
    rider_with_mean_time_constant = all_riders.mean_by(lambda result: result.fatigue_time_constant_seconds)
    rider_with_largest_time_constant = all_riders.max_by(lambda result: result.fatigue_time_constant_seconds)
    print(
        f"Rider with Smallest Fatigue Time Constant: {rider_with_smallest_time_constant.fatigue_time_constant_seconds:.2f} s, Rider: {rider_with_smallest_time_constant.rider_name}, ZwiftID: {rider_with_smallest_time_constant.zwiftID}"
    )
    print(
        f"Rider with Median Fatigue Time Constant: {rider_with_median_time_constant.fatigue_time_constant_seconds:.2f} s, Rider: {rider_with_median_time_constant.rider_name}, ZwiftID: {rider_with_median_time_constant.zwiftID}"
    )
    print(
        f"Rider with Mean Fatigue Time Constant: {rider_with_mean_time_constant.fatigue_time_constant_seconds:.2f} s, Rider: {rider_with_mean_time_constant.rider_name}, ZwiftID: {rider_with_mean_time_constant.zwiftID}"
    )
    print(
        f"Rider with Largest Fatigue Time Constant: {rider_with_largest_time_constant.fatigue_time_constant_seconds:.2f} s, Rider: {rider_with_largest_time_constant.rider_name}, ZwiftID: {rider_with_largest_time_constant.zwiftID}"
    )

    dto_list = [FatigueCurveFitItem.to_dataTransferObject(rider) for rider in all_riders]
    dto_list_dataframe_column_order = list(FatigueCurveFitDTO.model_fields.keys())
    dto_list_dataframe_rows = [dto.model_dump(exclude_none=False) for dto in dto_list]
    dto_list_as_dataframe = pd.DataFrame(dto_list_dataframe_rows, columns=dto_list_dataframe_column_order)

    logger = logging.getLogger()
    try:
        write_dataframe_as_xlsx_file(
            Path(DIRPATH_RUBBISH_SCRATCHPAD), FILENAME_FATIGUE_CURVE_FIT_XLSX, dto_list_as_dataframe
        )
        print(f"\nSaved .xlsx file: {FILENAME_FATIGUE_CURVE_FIT_XLSX}")
        logger.info("Excel file written successfully.")
    except Exception as e:
        logger.error(f"Error writing .xlsx file: {e}", exc_info=True)
        raise


# main runner
if __name__ == "__main__":
    import logging

    from jgh_exceptions import AlertMessageError
    from jgh_logging import log_event, setup_json_logging
    from storage_config import DIRPATH_LOGGING

    setup_json_logging(DIRPATH_LOGGING)
    logger = logging.getLogger()

    try:
        start_time = time.time()
        validate_dirpaths_and_filenames()
        run_fatigue_time_constant_optimisation_in_sprint_zone_for_all_riders()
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
