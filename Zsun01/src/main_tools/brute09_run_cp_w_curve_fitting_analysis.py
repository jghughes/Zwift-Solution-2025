import logging
import time

from brute07_run_sprint_curve_fitting_analysis import (
    load_90day_watts_graphs_and_names_of_active_racers,
    validate_dirpaths_and_filenames,
)
from critical_power_curve_fit_item import CriticalPowerCurveFitItem
from jgh_exceptions import AlertMessageError
from jgh_logging import log_event, setup_json_logging
from jgh_power_curve_fitting import do_curve_fit_with_critical_power_formula
from storage_config import (
    DIRPATH_LOGGING,
)
from zwiftpower_flattened_90_day_watts_item import (
    ZwiftPowerFlattened90dayWattsItem,
)

SAVE_FILENAME_STEM = "cp_w_curve_fit_analysis"


def run_pull_zone_curve_fit_analysis_for_all_riders(
    riders_by_zwiftID: dict[str, ZwiftPowerFlattened90dayWattsItem], names_by_zwiftID: dict[str, str]
) -> list[CriticalPowerCurveFitItem]:
    """
    Run the critical power curve fitting and return the successful curve fits.
    """

    curve_fits: list[CriticalPowerCurveFitItem | None] = []
    for zwiftID, flattened_90_day_watts_item in riders_by_zwiftID.items():
        raw_x_y_data = flattened_90_day_watts_item.export_x_y_ordinates_for_cp_w_prime_modelling()
        curve_fit = do_curve_fit_with_critical_power_formula(raw_x_y_data)
        if curve_fit is not None:
            curve_fit.rider_name = names_by_zwiftID.get(zwiftID, "unknown rider")
        curve_fits.append(curve_fit)

    successful_fits = [fit for fit in curve_fits if fit is not None]
    skipped_count = len(curve_fits) - len(successful_fits)
    if skipped_count:
        print(f"\nSkipped {skipped_count} rider(s) whose data could not be fitted.")

    if not successful_fits:
        print("\nNo rider could be fitted, so there is nothing to report.")
        return []

    return successful_fits


def main() -> None:
    """
    Main function to run the cp_w' optimisation in the pull-zone for all riders.
    """
    validate_dirpaths_and_filenames()
    watts_graphs_by_zwiftID, names_by_zwiftID = load_90day_watts_graphs_and_names_of_active_racers()
    print(f"\nWorking. Doing curve optimisation for {len(watts_graphs_by_zwiftID)} riders. This will take a while...")

    successful_fits = run_pull_zone_curve_fit_analysis_for_all_riders(watts_graphs_by_zwiftID, names_by_zwiftID)
    if not successful_fits:
        return
    # print_all_curve_fits_in_name_order(successful_fits)
    # print_rmse_summary(successful_fits)
    # save_results_and_display_plots(successful_fits)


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
        main()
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
