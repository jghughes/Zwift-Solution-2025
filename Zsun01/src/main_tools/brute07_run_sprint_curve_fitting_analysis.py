import logging
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from tabulate import tabulate

from jgh_exceptions import AlertMessageError
from jgh_logging import log_event, setup_json_logging
from jgh_path_helpers import throw_if_any_dirpath_invalid_or_not_exists, throw_if_any_filename_invalid
from jgh_power_curve_fitting import (
    optimise_in_sprint_zone_for_single_rider,
)
from jgh_read_write import write_dataframe_as_xlsx_file
from jgh_string import format_seconds_to_hh_mm_ss
from repository_of_riders import RepositoryOfRiders
from sprint_fatigue_curve_fit_dto import SprintFatigueCurveFitDTO
from sprint_fatigue_curve_fit_item import SprintFatigueCurveFitItem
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

SAVE_FILENAME_STEM = "fatigue_curve_fit_tau_analysis"

# The upper end must sit well beyond the bulk of the riders, or the riders whose best tau lies past it all pile up
# in the last bin. Those who still land on the upper end have a best tau at or beyond it.
RANGE_OF_TAU_TO_EXPLORE: list[float] = [float(tau) for tau in range(10, 305, 5)]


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


def load_90day_watts_graphs_and_names_of_active_racers() -> tuple[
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


def find_poorest_fit_riders(all_riders: list[SprintFatigueCurveFitItem]) -> list[SprintFatigueCurveFitItem]:
    """The bottom 20, worst first."""
    all_riders.sort(key=lambda r: r.rmse_percent_of_p_max, reverse=True)
    if not all_riders:
        return []
    return all_riders[:20]


def find_best_fit_riders(all_riders: list[SprintFatigueCurveFitItem]) -> list[SprintFatigueCurveFitItem]:
    """The top 20, best first."""
    all_riders.sort(key=lambda r: r.rmse_percent_of_p_max, reverse=False)
    if not all_riders:
        return []
    return all_riders[:20]


def print_all_curve_fits_in_name_order(all_riders: list[SprintFatigueCurveFitItem]) -> None:
    all_riders.sort(key=lambda r: r.rider_name, reverse=False)
    table: list[list[object]] = [
        [
            rider.rider_name,
            f"{rider.p_max_watts:.0f}",
            f"{rider.p_vo2max_watts:.0f}",
            f"{rider.tau_seconds:.0f}",
            f"{rider.rmse:.0f}",
            f"{rider.rmse_percent_of_p_max:.1f}",
        ]
        for rider in all_riders
    ]
    table_description = "Fatigue time constant (Tau) in the sprint zone for all riders"
    headers = ["Rider", "Pmax (w)", "Pvo2max (w)", "Tau (s)", "RMSE (w)", "RMSE (% Pmax)"]
    print(f"{table_description}:\n" + tabulate(table, headers=headers, tablefmt="plain", disable_numparse=True))


def print_tau_summary(all_riders: list[SprintFatigueCurveFitItem]) -> None:
    mean_tau_seconds = float(np.mean([fit.tau_seconds for fit in all_riders]))
    rider_with_smallest_tau = min(all_riders, key=lambda fit: fit.tau_seconds)
    rider_with_median_tau = sorted(all_riders, key=lambda fit: fit.tau_seconds)[len(all_riders) // 2]
    rider_with_mean_tau = min(all_riders, key=lambda fit: abs(fit.tau_seconds - mean_tau_seconds))
    rider_with_largest_tau = max(all_riders, key=lambda fit: fit.tau_seconds)
    table: list[list[object]] = [
        [label, f"{fit.tau_seconds:.2f}", fit.rider_name]
        for label, fit in (
            ("Smallest", rider_with_smallest_tau),
            ("Median", rider_with_median_tau),
            ("Mean", rider_with_mean_tau),
            ("Largest", rider_with_largest_tau),
        )
    ]

    print("\nSummary: the larger the tau the longer the rider can sustain their sprint power:")
    headers = ["Tau statistic", "Tau (s)", "Rider"]
    print(tabulate(table, headers=headers, tablefmt="plain", disable_numparse=True, colalign=("left", "right", "left")))


def print_poorest_fit_riders(poor_fit_riders: list[SprintFatigueCurveFitItem]) -> None:
    if not poor_fit_riders:
        print("\nNo riders have a poor fit.")
        return
    poor_fit_riders.sort(key=lambda r: r.rmse_percent_of_p_max, reverse=True)

    table: list[list[object]] = [
        [
            rider.rider_name,
            f"{rider.p_max_watts:.0f}",
            f"{rider.p_vo2max_watts:.0f}",
            f"{rider.tau_seconds:.0f}",
            f"{rider.rmse:.0f}",
            f"{rider.rmse_percent_of_p_max:.1f}",
        ]
        for rider in poor_fit_riders
    ]
    table_description = "Riders whose quality of fit is at the poor end of the spectrum (measured by RMSE (% Pmax)"
    headers = ["Rider", "Pmax (w)", "Pvo2max (w)", "Tau (s)", "RMSE (w)", "RMSE (% Pmax)"]
    print(f"\n{table_description}:\n" + tabulate(table, headers=headers, tablefmt="plain", disable_numparse=True))


def print_best_fit_riders(best_fit_riders: list[SprintFatigueCurveFitItem]) -> None:
    if not best_fit_riders:
        print("\nNo riders have a best fit.")
        return
    best_fit_riders.sort(key=lambda r: r.rmse_percent_of_p_max, reverse=False)
    table: list[list[object]] = [
        [
            rider.rider_name,
            f"{rider.p_max_watts:.0f}",
            f"{rider.p_vo2max_watts:.0f}",
            f"{rider.tau_seconds:.0f}",
            f"{rider.rmse:.0f}",
            f"{rider.rmse_percent_of_p_max:.1f}",
        ]
        for rider in best_fit_riders
    ]

    table_description = "Riders whose quality of fit is at the good end of the spectrum (measured by RMSE (% Pmax)"
    headers = ["Rider", "Pmax (w)", "Pvo2max (w)", "Tau (s)", "RMSE (w)", "RMSE (% Pmax)"]
    print(f"\n{table_description}:\n" + tabulate(table, headers=headers, tablefmt="plain", disable_numparse=True))


def print_rmse_summary(all_riders: list[SprintFatigueCurveFitItem]) -> None:
    """Print the distribution of the RMSE in watts."""
    if not all_riders:
        return

    rmse_watts = np.array([rider.rmse for rider in all_riders], dtype=float)
    rmse_percent = np.array([rider.rmse_percent_of_p_max for rider in all_riders], dtype=float)
    best_fit = min(all_riders, key=lambda r: r.rmse)
    worst_fit = max(all_riders, key=lambda r: r.rmse)

    table: list[list[object]] = [
        ["Smallest (best)", f"{best_fit.rmse:.1f}", f"{best_fit.rmse_percent_of_p_max:.1f}", best_fit.rider_name],
        ["Median", f"{np.median(rmse_watts):.1f}", f"{np.median(rmse_percent):.1f}", ""],
        ["Mean", f"{np.mean(rmse_watts):.1f}", f"{np.mean(rmse_percent):.1f}", ""],
        ["90th percentile", f"{np.percentile(rmse_watts, 90):.1f}", f"{np.percentile(rmse_percent, 90):.1f}", ""],
        ["Largest (worst)", f"{worst_fit.rmse:.1f}", f"{worst_fit.rmse_percent_of_p_max:.1f}", worst_fit.rider_name],
    ]
    print(
        "\nSummary: the smaller the RMSE the better the curve fit, and the smaller the RMSE (% Pmax) the relatively superior the curve fit:"
    )

    headers = ["RMSE statistic", "RMSE (w)", "RMSE (% Pmax)", "Rider"]
    print(
        tabulate(
            table, headers=headers, tablefmt="plain", disable_numparse=True, colalign=("left", "right", "right", "left")
        )
    )


def plot_histogram_of_tau(all_riders: list[SprintFatigueCurveFitItem]) -> Figure:
    """
    Plot a histogram of the fatigue time constants for all riders.

    Each rider's time constant is one of the discrete values explored by the optimiser, so there is exactly one bin
    per explored value, centred on it. Arbitrary bin edges would leave some bins empty and double up others.
    """
    tau_values = [rider.tau_seconds for rider in all_riders]
    explored_taus = sorted(RANGE_OF_TAU_TO_EXPLORE)
    tau_step = explored_taus[1] - explored_taus[0]
    bin_edges = [tau - tau_step / 2 for tau in explored_taus] + [explored_taus[-1] + tau_step / 2]

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(tau_values, bins=bin_edges, edgecolor="black")
    ax.set_title("Histogram of Fatigue Time Constants (Tau)")
    ax.set_xlabel("Tau (seconds)")
    ax.set_ylabel("Number of Riders")
    ax.set_xticks(explored_taus[::5])
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", alpha=0.75)
    return fig


def plot_histogram_of_rmse(all_riders: list[SprintFatigueCurveFitItem]) -> Figure:
    """Plot a histogram of the RMSE in watts for all riders, marking the median and the 90th percentile."""
    rmse_watts = [rider.rmse for rider in all_riders]

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(rmse_watts, bins="auto", edgecolor="black")
    ax.axvline(float(np.median(rmse_watts)), color="green", linestyle="--", label="Median")
    ax.axvline(float(np.percentile(rmse_watts, 90)), color="red", linestyle="--", label="90th percentile")
    ax.set_title("Histogram of Curve fit Error (RMSE) at each rider's optimal Fatigue Time Constant (Tau)")
    ax.set_xlabel("RMSE (watts)")
    ax.set_ylabel("Number of Riders")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", alpha=0.75)
    ax.legend()
    return fig


def plot_histogram_of_p_max(all_riders: list[SprintFatigueCurveFitItem]) -> Figure:
    """Plot a histogram of the Pmax in watts for all riders."""
    p_max_watts = [rider.p_max_watts for rider in all_riders]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(p_max_watts, bins="auto", edgecolor="black")
    ax.set_title("Histogram of Maximum Sprint Power (Pmax)")
    ax.set_xlabel("Pmax (watts)")
    ax.set_ylabel("Number of Riders")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", alpha=0.75)
    return fig


def plot_histogram_of_p_vo2max(all_riders: list[SprintFatigueCurveFitItem]) -> Figure:
    """Plot a histogram of the Pvo2max in watts for all riders."""
    p_vo2max_watts = [rider.p_vo2max_watts for rider in all_riders]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.hist(p_vo2max_watts, bins="auto", edgecolor="black")
    ax.set_title("Histogram of VO2max (Pvo2max)")
    ax.set_xlabel("Pvo2max (watts)")
    ax.set_ylabel("Number of Riders")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", alpha=0.75)
    return fig


def plot_scatter_of_rmse_versus_tau(all_riders: list[SprintFatigueCurveFitItem]) -> Figure:
    """
    Scatter plot of RMSE in watts against tau, one dot per rider.

    Poor fits clustered at one tau, or at the search limit, show where the tau is not trustworthy. Tau takes only the
    explored discrete values, so the dots are jittered sideways a little to keep overlapping riders visible.
    """
    explored_taus = sorted(RANGE_OF_TAU_TO_EXPLORE)
    tau_step = explored_taus[1] - explored_taus[0]
    upper_limit = explored_taus[-1]
    jitter = np.random.default_rng(0).uniform(-tau_step / 3, tau_step / 3, size=len(all_riders))

    tau_seconds = np.array([rider.tau_seconds for rider in all_riders], dtype=float)
    rmse_watts = np.array([rider.rmse for rider in all_riders], dtype=float)
    at_limit = tau_seconds >= upper_limit

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(tau_seconds[~at_limit] + jitter[~at_limit], rmse_watts[~at_limit], alpha=0.7, label="Tau within range")
    if at_limit.any():
        ax.scatter(
            tau_seconds[at_limit] + jitter[at_limit],
            rmse_watts[at_limit],
            alpha=0.7,
            color="red",
            label=f"Tau at search limit ({upper_limit:.0f} s or more)",
        )
    ax.set_title("Curve fit Error (RMSE) versus Fatigue Time Constant (Tau)")
    ax.set_xlabel("Tau (seconds)")
    ax.set_ylabel("RMSE (watts)")
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.5)
    ax.legend()
    return fig


def plot_scatter_of_p_max_versus_tau(all_riders: list[SprintFatigueCurveFitItem]) -> Figure:
    """
    Scatter plot of Pmax in watts against tau, one dot per rider.

    Shows whether riders with a higher sprint power also sustain it for longer. Tau takes only the explored discrete
    values, so the dots are jittered sideways a little to keep overlapping riders visible.
    """
    explored_taus = sorted(RANGE_OF_TAU_TO_EXPLORE)
    tau_step = explored_taus[1] - explored_taus[0]
    upper_limit = explored_taus[-1]
    jitter = np.random.default_rng(0).uniform(-tau_step / 3, tau_step / 3, size=len(all_riders))

    tau_seconds = np.array([rider.tau_seconds for rider in all_riders], dtype=float)
    p_max_watts = np.array([rider.p_max_watts for rider in all_riders], dtype=float)
    at_limit = tau_seconds >= upper_limit

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(tau_seconds[~at_limit] + jitter[~at_limit], p_max_watts[~at_limit], alpha=0.7, label="Tau within range")
    if at_limit.any():
        ax.scatter(
            tau_seconds[at_limit] + jitter[at_limit],
            p_max_watts[at_limit],
            alpha=0.7,
            color="red",
            label=f"Tau at search limit ({upper_limit:.0f} s or more)",
        )
    ax.set_title("Maximum Sprint Power (Pmax) versus Fatigue Time Constant (Tau)")
    ax.set_xlabel("Tau (seconds)")
    ax.set_ylabel("Pmax (watts)")
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.5)
    ax.legend()
    return fig


def plot_scatter_of_p_max_versus_rmse_percent(all_riders: list[SprintFatigueCurveFitItem]) -> Figure:
    """
    Scatter plot of Pmax in watts against RMSE as a percentage of Pmax, one dot per rider.

    Shows whether the relative curve fit error depends on the rider's sprint power. Riders whose tau is at the search
    limit are drawn in red, because their fit is the least trustworthy.
    """
    upper_limit = max(RANGE_OF_TAU_TO_EXPLORE)

    tau_seconds = np.array([rider.tau_seconds for rider in all_riders], dtype=float)
    p_max_watts = np.array([rider.p_max_watts for rider in all_riders], dtype=float)
    rmse_percent = np.array([rider.rmse_percent_of_p_max for rider in all_riders], dtype=float)
    at_limit = tau_seconds >= upper_limit

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.scatter(rmse_percent[~at_limit], p_max_watts[~at_limit], alpha=0.7, label="Tau within range")
    if at_limit.any():
        ax.scatter(
            rmse_percent[at_limit],
            p_max_watts[at_limit],
            alpha=0.7,
            color="red",
            label=f"Tau at search limit ({upper_limit:.0f} s or more)",
        )
    ax.set_title("Maximum Sprint Power (Pmax) versus Curve fit Error (RMSE % of Pmax)")
    ax.set_xlabel("RMSE (% of Pmax)")
    ax.set_ylabel("Pmax (watts)")
    ax.set_xlim(left=0)
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.5)
    ax.legend()
    return fig


def save_figures_as_pdf_and_show(figures: list[Figure], pdf_filepath: Path) -> None:
    """Save the figures as the pages of one PDF, then show them."""
    # Save before show(): a blocking show() destroys the figure when its window is closed
    with PdfPages(pdf_filepath) as pdf:
        for fig in figures:
            pdf.savefig(fig, bbox_inches="tight")
    plt.show()


def save_results_and_display_plots(all_riders: list[SprintFatigueCurveFitItem]) -> None:
    """Save the results as excel, then save the plots as a PDF and display them."""
    dtos = SprintFatigueCurveFitItem.to_dataTransferObjects(all_riders)
    column_order = [name for name in SprintFatigueCurveFitDTO.model_fields if name != "actual_and_predicted_watts"]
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
            plot_scatter_of_rmse_versus_tau(all_riders),
            plot_scatter_of_p_max_versus_tau(all_riders),
            plot_scatter_of_p_max_versus_rmse_percent(all_riders),
            plot_histogram_of_p_max(all_riders),
            plot_histogram_of_p_vo2max(all_riders),
            plot_histogram_of_tau(all_riders),
        ],
        Path(DIRPATH_RUBBISH_SCRATCHPAD, filename_pdf),
    )
    print(f"\nSaved .pdf file: {filename_pdf}\n\n")


def run_sprint_zone_curve_fit_analysis_for_all_riders(
    watts_graphs_by_zwiftID: dict[str, ZwiftPowerFlattened90dayWattsItem], names_by_zwiftID: dict[str, str]
) -> list[SprintFatigueCurveFitItem]:
    """
    Run the fatigue time constant optimisation in the sprint zone and return the successful curve fits.
    """

    curve_fits: list[SprintFatigueCurveFitItem | None] = []
    for zwiftID, watts_graph in watts_graphs_by_zwiftID.items():
        rider_name = names_by_zwiftID.get(zwiftID, "")
        curve_fit = optimise_in_sprint_zone_for_single_rider(zwiftID, rider_name, watts_graph, RANGE_OF_TAU_TO_EXPLORE)
        curve_fits.append(curve_fit)

    successful_fits = [fit for fit in curve_fits if fit is not None]
    skipped_count = len(curve_fits) - len(successful_fits)
    if skipped_count:
        print(f"\nSkipped {skipped_count} rider(s) whose data could not be fitted.")

    if not successful_fits:
        print("\nNo rider could be fitted, so there is nothing to report.")
        return []

    upper_limit = max(RANGE_OF_TAU_TO_EXPLORE)
    count_at_upper_limit = sum(1 for fit in successful_fits if fit.tau_seconds >= upper_limit)
    if count_at_upper_limit:
        print(
            f"\n{count_at_upper_limit} rider(s) have a best fatigue time constant at the search limit of "
            f"{upper_limit:.0f} s, so their true value is {upper_limit:.0f} s or more."
        )
    return successful_fits


def main() -> None:
    """
    Main function to run the fatigue time constant optimisation in the sprint zone for all riders.
    """
    validate_dirpaths_and_filenames()
    watts_graphs_by_zwiftID, names_by_zwiftID = load_90day_watts_graphs_and_names_of_active_racers()
    print(
        f"\nWorking. Doing sprint curve optimisation (Tau) for {len(watts_graphs_by_zwiftID)} riders. This will take several minutes..."
    )

    successful_fits = run_sprint_zone_curve_fit_analysis_for_all_riders(watts_graphs_by_zwiftID, names_by_zwiftID)
    if not successful_fits:
        return
    print_all_curve_fits_in_name_order(successful_fits)
    print_tau_summary(successful_fits)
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
