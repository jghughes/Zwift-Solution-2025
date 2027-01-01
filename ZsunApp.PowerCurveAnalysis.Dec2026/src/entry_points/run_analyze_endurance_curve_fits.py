import logging
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from tabulate import tabulate

from active_racer_power_data_loading import (
    load_zwiftpower_90_day_best_watts_and_names_of_active_racers,
    validate_dirpaths_and_filenames,
)
from application_exceptions import AlertMessageError
from endurance_curve_dto import EnduranceCurveDto
from file_reading_and_writing import write_dataframe_as_xlsx_file
from fitted_endurance_curve_item import FittedEnduranceCurveItem
from json_logging import log_event, setup_json_logging
from matplotlib_figure_output import save_figures_as_pdf_and_show
from power_curve_fitting import compute_bundle_of_fitted_curves
from storage_config import (
    DIRPATH_LOGGING,
    DIRPATH_RUBBISH_SCRATCHPAD,
)
from zwiftpower_90_day_best_watts_item import (
    ZwiftPower90DayBestWattsItem,
)

SAVE_FILENAME_STEM = "endurance_curve_fit_analysis"

FOOTNOTE_ON_UNITS_OF_MEASURE = "Note A) P60 (w): The extrapolated one hour power derived from 5 to 40 minute datapoints on ZwiftPower. Note B) P0 (w): The coefficient of the endurance curve, where the curve cuts the y-axis. Power at t=1 second. Note C) Exponent: The dimensionless exponent of the endurance curve. Note D) P40: The 40 minute power on the fitted endurance curve."
FIT_TABLE_HEADERS = [
    "Rider",
    "P60 (w)",
    "P0 (w)",
    "Exponent",
    "RMSE (w)",
    "RMSE (% P40)",
]


def find_poorest_fit_riders(all_riders: list[FittedEnduranceCurveItem]) -> list[FittedEnduranceCurveItem]:
    """The bottom 20, worst first. Does not alter the order of the input list."""
    return sorted(all_riders, key=lambda r: r.rmse_percent_of_40_minute_power, reverse=True)[:20]


def find_best_fit_riders(all_riders: list[FittedEnduranceCurveItem]) -> list[FittedEnduranceCurveItem]:
    """The top 20, best first. Does not alter the order of the input list."""
    return sorted(all_riders, key=lambda r: r.rmse_percent_of_40_minute_power)[:20]


def format_fit_table(riders: list[FittedEnduranceCurveItem]) -> str:
    """Tabulate the riders in the order given."""
    table: list[list[object]] = [
        [
            rider.rider_name,
            f"{rider.one_hour_power_watts:.0f}",
            f"{rider.coefficient:.0f}",
            f"{rider.exponent:.3f}",
            f"{rider.rmse:.1f}",
            f"{rider.rmse_percent_of_40_minute_power:.1f}",
        ]
        for rider in riders
    ]
    return tabulate(table, headers=FIT_TABLE_HEADERS, tablefmt="plain", disable_numparse=True)


def print_all_curve_fits_in_name_order(all_riders: list[FittedEnduranceCurveItem]) -> None:
    table_description = "Endurance curve coefficient, exponent, and RMSE for all riders"
    print(f"{table_description}:\n" + format_fit_table(sorted(all_riders, key=lambda r: r.rider_name)))
    print(f"\n{FOOTNOTE_ON_UNITS_OF_MEASURE}")


def print_poorest_fit_riders(poor_fit_riders: list[FittedEnduranceCurveItem]) -> None:
    if not poor_fit_riders:
        print("\nNo riders have a poor fit.")
        return
    ordered = sorted(poor_fit_riders, key=lambda r: r.rmse_percent_of_40_minute_power, reverse=True)
    table_description = "Riders whose quality of fit is at the poorer end of the spectrum (measured by RMSE (% P40))"
    print(f"\n{table_description}:\n" + format_fit_table(ordered))
    print(f"\n{FOOTNOTE_ON_UNITS_OF_MEASURE}")


def print_best_fit_riders(best_fit_riders: list[FittedEnduranceCurveItem]) -> None:
    if not best_fit_riders:
        print("\nNo riders have a best fit.")
        return
    ordered = sorted(best_fit_riders, key=lambda r: r.rmse_percent_of_40_minute_power)
    table_description = "Riders whose quality of fit is at the good end of the spectrum (measured by RMSE (% P40))"
    print(f"\n{table_description}:\n" + format_fit_table(ordered))
    print(f"\n{FOOTNOTE_ON_UNITS_OF_MEASURE}")


def print_rmse_summary(all_riders: list[FittedEnduranceCurveItem]) -> None:
    """Print the distribution of the RMSE in watts."""
    if not all_riders:
        return

    rmse_watts = np.array([rider.rmse for rider in all_riders], dtype=float)
    rmse_percent = np.array([rider.rmse_percent_of_40_minute_power for rider in all_riders], dtype=float)
    best_fit = min(all_riders, key=lambda r: r.rmse)
    worst_fit = max(all_riders, key=lambda r: r.rmse)

    table: list[list[object]] = [
        [
            "Smallest (best)",
            f"{best_fit.rmse:.1f}",
            f"{best_fit.rmse_percent_of_40_minute_power:.1f}",
            best_fit.rider_name,
        ],
        ["Median", f"{np.median(rmse_watts):.1f}", f"{np.median(rmse_percent):.1f}", ""],
        ["Mean", f"{np.mean(rmse_watts):.1f}", f"{np.mean(rmse_percent):.1f}", ""],
        ["90th percentile", f"{np.percentile(rmse_watts, 90):.1f}", f"{np.percentile(rmse_percent, 90):.1f}", ""],
        [
            "Largest (worst)",
            f"{worst_fit.rmse:.1f}",
            f"{worst_fit.rmse_percent_of_40_minute_power:.1f}",
            worst_fit.rider_name,
        ],
    ]
    print(
        "\nSummary: the smaller the RMSE the better the curve fit, and the smaller the RMSE (% P40) the relatively "
        f"superior the curve fit. {FOOTNOTE_ON_UNITS_OF_MEASURE}"
    )

    headers = ["RMSE statistic", "RMSE (w)", "RMSE (% P40)", "Rider"]
    print(
        tabulate(
            table, headers=headers, tablefmt="plain", disable_numparse=True, colalign=("left", "right", "right", "left")
        )
    )


def plot_histogram_of_rmse(all_riders: list[FittedEnduranceCurveItem]) -> Figure:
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


def _plot_histogram_of_one_hour_power(all_riders: list[FittedEnduranceCurveItem]) -> Figure:
    """Plot a histogram of the extrapolated P60 in watts for all riders."""
    p_max_watts = [rider.one_hour_power_watts for rider in all_riders]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(p_max_watts, bins="auto", edgecolor="black")
    ax.set_title("Histogram of One hour Power (P60, extrapolated from the fitted curve)")
    ax.set_xlabel("P60 extrapolated (watts)")
    ax.set_ylabel("Number of Riders")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", alpha=0.75)
    return fig


def _plot_scatter_of_one_hour_power_versus_rmse_percent(all_riders: list[FittedEnduranceCurveItem]) -> Figure:
    """
    Scatter plot of one hour power in watts against RMSE as a percentage of P40, one dot per rider.

    Shows whether the relative curve fit error depends on the rider's one hour power.
    P60 is extrapolated from the fitted curve, not observed.
    """

    p60_watts = np.array([rider.one_hour_power_watts for rider in all_riders], dtype=float)
    rmse_percent = np.array([rider.rmse_percent_of_40_minute_power for rider in all_riders], dtype=float)

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(rmse_percent, p60_watts, alpha=0.7, label="Riders")
    ax.set_title("Extrapolated One Hour Power (P60) versus Curve fit Error (RMSE % of P40)")
    ax.set_xlabel("RMSE (% of P40)")
    ax.set_ylabel("One hour power, extrapolated (watts)")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.5)
    ax.legend()
    return fig


def save_results_and_display_plots(all_riders: list[FittedEnduranceCurveItem]) -> None:
    """Save the results as excel, then save the plots as a PDF and display them."""
    dtos = FittedEnduranceCurveItem.to_data_transfer_objects(all_riders)
    column_order = [name for name in EnduranceCurveDto.model_fields if name != "actual_and_predicted_watts"]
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
            _plot_scatter_of_one_hour_power_versus_rmse_percent(all_riders),
            _plot_histogram_of_one_hour_power(all_riders),
        ],
        Path(DIRPATH_RUBBISH_SCRATCHPAD, filename_pdf),
    )
    print(f"\nSaved .pdf file: {filename_pdf}\n\n")


def run_endurance_zone_curve_fit_analysis_for_all_riders(
    riders_by_zwift_id: dict[str, ZwiftPower90DayBestWattsItem], names_by_zwift_id: dict[str, str]
) -> list[FittedEnduranceCurveItem]:
    """
    Run the endurance curve fitting and return the successful curve fits.
    Riders whose data is too sparse or cannot be fitted (no convergence) are skipped.
    """

    logger = logging.getLogger()
    successful_fits: list[FittedEnduranceCurveItem] = []
    skipped_count = 0
    for zwift_id, zwiftpower_90_day_best_watts_item in riders_by_zwift_id.items():
        rider_name = names_by_zwift_id.get(zwift_id, "unknown rider")
        curve_fitting_result = compute_bundle_of_fitted_curves(zwift_id, zwiftpower_90_day_best_watts_item)
        if curve_fitting_result is None:
            skipped_count += 1
            logger.warning(f"Skipped rider {rider_name} ({zwift_id}): data too sparse or curve fit failed.")
            continue

        curve_fit = curve_fitting_result.fitted_endurance_curve
        curve_fit.rider_name = rider_name
        successful_fits.append(curve_fit)

    if skipped_count:
        print(f"\nSkipped {skipped_count} rider(s) whose data could not be fitted.")

    if not successful_fits:
        print("\nNo rider could be fitted, so there is nothing to report.")
        return []

    return successful_fits


def main() -> None:
    """
    Main function to run the endurance curve fit optimization for all riders.
    """
    validate_dirpaths_and_filenames()
    watts_graphs_by_zwift_id, _names_by_zwift_id = load_zwiftpower_90_day_best_watts_and_names_of_active_racers()
    print(f"\nWorking. Doing curve optimization for {len(watts_graphs_by_zwift_id)} riders. This will take a while...")


# main runner
if __name__ == "__main__":
    import logging

    from application_exceptions import AlertMessageError
    from json_logging import log_event, setup_json_logging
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
