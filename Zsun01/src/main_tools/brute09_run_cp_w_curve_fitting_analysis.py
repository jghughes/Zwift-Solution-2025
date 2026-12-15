import logging
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from tabulate import tabulate

from brute07_run_sprint_curve_fitting_analysis import (
    load_90day_watts_graphs_and_names_of_active_racers,
    save_figures_as_pdf_and_show,
    validate_dirpaths_and_filenames,
)
from critical_power_curve_fit_dto import CriticalPowerCurveFitDTO
from critical_power_curve_fit_item import CriticalPowerCurveFitItem
from jgh_exceptions import AlertMessageError
from jgh_logging import log_event, setup_json_logging
from jgh_power_curve_fitting import do_curve_fit_with_critical_power_formula
from jgh_read_write import write_dataframe_as_xlsx_file
from storage_config import (
    DIRPATH_LOGGING,
    DIRPATH_RUBBISH_SCRATCHPAD,
)
from zwiftpower_flattened_90_day_watts_item import (
    ZwiftPowerFlattened90dayWattsItem,
)

SAVE_FILENAME_STEM = "cp_w_curve_fit_analysis"


def find_poorest_fit_riders(all_riders: list[CriticalPowerCurveFitItem]) -> list[CriticalPowerCurveFitItem]:
    """The bottom 20, worst first."""
    all_riders.sort(key=lambda r: r.rmse_percent_of_cp, reverse=True)
    if not all_riders:
        return []
    return all_riders[:20]


def find_best_fit_riders(all_riders: list[CriticalPowerCurveFitItem]) -> list[CriticalPowerCurveFitItem]:
    """The top 20, best first."""
    all_riders.sort(key=lambda r: r.rmse_percent_of_cp, reverse=False)
    if not all_riders:
        return []
    return all_riders[:20]


def print_poorest_fit_riders(poor_fit_riders: list[CriticalPowerCurveFitItem]) -> None:
    if not poor_fit_riders:
        print("\nNo riders have a poor fit.")
        return
    poor_fit_riders.sort(key=lambda r: r.rmse_percent_of_cp, reverse=True)

    table: list[list[object]] = [
        [
            rider.rider_name,
            f"{rider.critical_power_watts:.0f}",
            f"{rider.work_capacity_joules:.0f}",
            f"{rider.rmse:.0f}",
            f"{rider.rmse_percent_of_cp:.1f}",
        ]
        for rider in poor_fit_riders
    ]
    table_description = "Riders whose quality of fit is at the poorer end of the spectrum (measured by RMSE (% CP)"
    headers = ["Rider", "CP (w)", "W' (J)", "RMSE (w)", "RMSE (% CP)"]
    print(f"\n{table_description}:\n" + tabulate(table, headers=headers, tablefmt="plain", disable_numparse=True))


def print_best_fit_riders(best_fit_riders: list[CriticalPowerCurveFitItem]) -> None:
    if not best_fit_riders:
        print("\nNo riders have a best fit.")
        return
    best_fit_riders.sort(key=lambda r: r.rmse_percent_of_cp, reverse=False)
    table: list[list[object]] = [
        [
            rider.rider_name,
            f"{rider.critical_power_watts:.0f}",
            f"{rider.work_capacity_joules:.0f}",
            f"{rider.rmse:.0f}",
            f"{rider.rmse_percent_of_cp:.1f}",
        ]
        for rider in best_fit_riders
    ]
    table_description = "Riders whose quality of fit is at the good end of the spectrum (measured by RMSE (% CP)"
    headers = ["Rider", "CP (w)", "W' (J)", "RMSE (w)", "RMSE (% CP)"]
    print(f"\n{table_description}:\n" + tabulate(table, headers=headers, tablefmt="plain", disable_numparse=True))


def print_rmse_summary(all_riders: list[CriticalPowerCurveFitItem]) -> None:
    """Print the distribution of the RMSE in watts."""
    if not all_riders:
        return

    rmse_watts = np.array([rider.rmse for rider in all_riders], dtype=float)
    rmse_percent = np.array([rider.rmse_percent_of_cp for rider in all_riders], dtype=float)
    best_fit = min(all_riders, key=lambda r: r.rmse)
    worst_fit = max(all_riders, key=lambda r: r.rmse)

    table: list[list[object]] = [
        ["Smallest (best)", f"{best_fit.rmse:.1f}", f"{best_fit.rmse_percent_of_cp:.1f}", best_fit.rider_name],
        ["Median", f"{np.median(rmse_watts):.1f}", f"{np.median(rmse_percent):.1f}", ""],
        ["Mean", f"{np.mean(rmse_watts):.1f}", f"{np.mean(rmse_percent):.1f}", ""],
        ["90th percentile", f"{np.percentile(rmse_watts, 90):.1f}", f"{np.percentile(rmse_percent, 90):.1f}", ""],
        ["Largest (worst)", f"{worst_fit.rmse:.1f}", f"{worst_fit.rmse_percent_of_cp:.1f}", worst_fit.rider_name],
    ]
    print(
        "\nSummary: the smaller the RMSE the better the curve fit, and the smaller the RMSE (% Pmax) the relatively superior the curve fit:"
    )

    headers = ["RMSE statistic", "RMSE (w)", "RMSE (% CP)", "Rider"]
    print(
        tabulate(
            table, headers=headers, tablefmt="plain", disable_numparse=True, colalign=("left", "right", "right", "left")
        )
    )


def plot_histogram_of_rmse(all_riders: list[CriticalPowerCurveFitItem]) -> Figure:
    """Plot a histogram of the RMSE in watts for all riders, marking the median and the 90th percentile."""
    rmse_watts = [rider.rmse for rider in all_riders]

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(rmse_watts, bins="auto", edgecolor="black")
    ax.axvline(float(np.median(rmse_watts)), color="green", linestyle="--", label="Median")
    ax.axvline(float(np.percentile(rmse_watts, 90)), color="red", linestyle="--", label="90th percentile")
    ax.set_title("Histogram of Curve fit Error (RMSE)")
    ax.set_xlabel("RMSE (watts)")
    ax.set_ylabel("Number of Riders")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", alpha=0.75)
    ax.legend()
    return fig


def plot_histogram_of_cp(all_riders: list[CriticalPowerCurveFitItem]) -> Figure:
    """Plot a histogram of the critical power in watts for all riders."""
    cp_watts = [rider.critical_power_watts for rider in all_riders]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(cp_watts, bins="auto", edgecolor="black")
    ax.set_title("Histogram of Critical Power (CP)")
    ax.set_xlabel("Critical Power (watts)")
    ax.set_ylabel("Number of Riders")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", alpha=0.75)
    return fig


def plot_histogram_of_wprime(all_riders: list[CriticalPowerCurveFitItem]) -> Figure:
    """Plot a histogram of the work capacity in joules for all riders."""
    wprime_joules = [rider.work_capacity_joules for rider in all_riders]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(wprime_joules, bins="auto", edgecolor="black")
    ax.set_title("Histogram of Work Capacity (W')")
    ax.set_xlabel("Work Capacity (joules)")
    ax.set_ylabel("Number of Riders")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", alpha=0.75)
    return fig


def plot_scatter_of_cp_versus_rmse_percent(all_riders: list[CriticalPowerCurveFitItem]) -> Figure:
    """
    Scatter plot of CP in watts against RMSE as a percentage of CP, one dot per rider.

    Shows whether the relative curve fit error depends on the rider's critical power.
    """

    cp_watts = np.array([rider.critical_power_watts for rider in all_riders], dtype=float)
    rmse_percent = np.array([rider.rmse_percent_of_cp for rider in all_riders], dtype=float)

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(rmse_percent, cp_watts, alpha=0.7)
    ax.set_title("Critical Power (CP) versus Curve fit Error (RMSE % of CP)")
    ax.set_xlabel("RMSE (% of CP)")
    ax.set_ylabel("CP (watts)")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.5)
    return fig


def plot_scatter_of_cp_versus_wprime(all_riders: list[CriticalPowerCurveFitItem]) -> Figure:
    """
    Scatter plot of CP in watts against W' in joules, one dot per rider.
    """
    cp_watts = np.array([rider.critical_power_watts for rider in all_riders], dtype=float)
    wprime_joules = np.array([rider.work_capacity_joules for rider in all_riders], dtype=float)
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(cp_watts, wprime_joules, alpha=0.7)
    ax.set_title("Critical Power (CP) versus Work Capacity (W')")
    ax.set_xlabel("CP (watts)")
    ax.set_ylabel("W' (joules)")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.5)
    return fig


def print_all_curve_fits_in_name_order(all_riders: list[CriticalPowerCurveFitItem]) -> None:
    all_riders.sort(key=lambda r: r.rider_name, reverse=False)
    table: list[list[object]] = [
        [
            rider.rider_name,
            f"{rider.critical_power_watts:.0f}",
            f"{rider.work_capacity_joules:.0f}",
            f"{rider.rmse:.0f}",
            f"{rider.rmse_percent_of_cp:.1f}",
        ]
        for rider in all_riders
    ]
    table_description = "Critical power (CP) and work capacity (W') for all riders"
    headers = ["Rider", "Critical Power (w)", "W' (J)", "RMSE (w)", "RMSE (% CP)"]
    print(f"{table_description}:\n" + tabulate(table, headers=headers, tablefmt="plain", disable_numparse=True))


def save_results_and_display_plots(all_riders: list[CriticalPowerCurveFitItem]) -> None:
    """Save the results as excel, then save the plots as a PDF and display them."""
    dtos = CriticalPowerCurveFitItem.to_dataTransferObjects(all_riders)
    column_order = [name for name in CriticalPowerCurveFitDTO.model_fields if name != "actual_and_predicted_watts"]
    rows = [dto.model_dump(exclude_none=False) for dto in dtos]
    results_dataframe = pd.DataFrame(rows, columns=column_order)

    logger = logging.getLogger()
    try:
        filename_xlsx = Path(SAVE_FILENAME_STEM).with_suffix(".xlsx").name

        write_dataframe_as_xlsx_file(Path(DIRPATH_RUBBISH_SCRATCHPAD), filename_xlsx, results_dataframe)
        print(f"\nSaved .xlsx file: {filename_xlsx}")
        logger.info("Excel file written successfully.")
    except Exception as e:
        logger.error(f"Error writing .xlsx file: {e}", exc_info=True)
        raise

    filename_pdf = Path(SAVE_FILENAME_STEM).with_suffix(".pdf").name
    save_figures_as_pdf_and_show(
        [
            plot_histogram_of_rmse(all_riders),
            plot_scatter_of_cp_versus_rmse_percent(all_riders),
            plot_scatter_of_cp_versus_wprime(all_riders),
            plot_histogram_of_cp(all_riders),
            plot_histogram_of_wprime(all_riders),
        ],
        Path(DIRPATH_RUBBISH_SCRATCHPAD, filename_pdf),
    )
    print(f"\nSaved .pdf file: {filename_pdf}\n\n")


def run_cp_w_zone_curve_fit_analysis_for_all_riders(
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

    successful_fits = run_cp_w_zone_curve_fit_analysis_for_all_riders(watts_graphs_by_zwiftID, names_by_zwiftID)
    if not successful_fits:
        return
    print_all_curve_fits_in_name_order(successful_fits)
    print_rmse_summary(successful_fits)
    print_poorest_fit_riders(find_poorest_fit_riders(successful_fits))
    print_best_fit_riders(find_best_fit_riders(successful_fits))
    save_results_and_display_plots(successful_fits)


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
