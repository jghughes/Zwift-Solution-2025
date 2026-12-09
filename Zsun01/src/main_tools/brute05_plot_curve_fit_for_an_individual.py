"""
- Plots the fitted curves of one rider on individual charts, and of several riders
  on shared comparative charts: one-hour and cp-w', exponential, and composite.
"""

import logging
import time
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from numpy.typing import NDArray

from jgh_exceptions import AlertMessageError
from jgh_formatting import get_current_utc_iso8601_timestamp
from jgh_logging import log_event, setup_json_logging
from jgh_path_helpers import throw_if_any_dirpath_invalid_or_not_exists, throw_if_any_filename_invalid
from jgh_power_curve_fit_models import algebraic_power_law_model, critical_power_model, exponential_fatigue_model
from jgh_power_curve_fitting import (
    do_curve_fit_with_algebraic_power_law_model,
    do_curve_fit_with_critical_power_model,
    do_curve_fit_with_exponential_fatigue_model,
)
from matplot_utilities import set_x_axis_seconds_in_minute_ticks, set_x_axis_units_ticks, set_y_axis_units_ticks
from repository_of_team_rosters import RepositoryOfTeamRosters
from rider_compute_item import RiderComputeItem
from storage_config import (
    DIRPATH_LOGGING,
    DIRPATH_RUBBISH_SCRATCHPAD,
    DIRPATH_VISUAL_STUDIO_PYTHON_PROJECT,
    DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES,
    FILENAME_RIDER_COMPUTE_DTO_JSON_DICT,
)
from zwiftid_named_file_reader import read_zwiftpower90daywattsdto_files_to_item_dict_sync
from zwiftpower_flattened_90_day_watts_item import (
    ZWIFTPOWER_GRAPH_90_OR_30_DAY_WINDOW,
    ZwiftPowerFlattened90dayWattsItem,
)

combined_curve_colour = "black"
exponential_fatigue_curve_colour = "red"
cp_w_prime_curve_colour = "orange"
decay_curve_colour = "grey"

combined_curve_key = "combined"
exponential_fatigue_curve_key = "exponential"
cp_w_prime_curve_key = "cp_w_prime"
decay_curve_key = "decay"


def validate_dirpaths_and_filenames() -> None:
    """
    Prepare the environment for plotting curve fits for an individual rider.
    This function checks the validity of required directories and filenames.
    Raises:
        Exception: If any required directory or filename is invalid or does not exist.
    """
    throw_if_any_dirpath_invalid_or_not_exists(
        [
            Path(DIRPATH_VISUAL_STUDIO_PYTHON_PROJECT),
            Path(DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES),
            Path(DIRPATH_RUBBISH_SCRATCHPAD),
        ]
    )
    throw_if_any_filename_invalid([FILENAME_RIDER_COMPUTE_DTO_JSON_DICT])


def validate_that_riders_are_on_team_in_repository(zwift_IDs: list[str], team_name: str) -> None:
    team_member_IDs = RepositoryOfTeamRosters.get_IDs_of_riders_on_a_team(team_name)
    for rider_ID in zwift_IDs:
        if rider_ID not in team_member_IDs:
            raise Exception(f"You made a boo-boo. Rider {rider_ID} is not on the team '{team_name}'.")


def load_dict_of_90day_best_graphs_for_team_watts(team_name: str) -> dict[str, ZwiftPowerFlattened90dayWattsItem]:
    team_member_IDs: list[str] = RepositoryOfTeamRosters.get_unique_IDs_of_riders_on_a_team(team_name)
    item_dict = read_zwiftpower90daywattsdto_files_to_item_dict_sync(
        Path(DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES), team_member_IDs
    )
    print(
        f"\nRead {len(item_dict)} ZwiftPower {ZWIFTPOWER_GRAPH_90_OR_30_DAY_WINDOW}-best power graph files for team {team_name}.\n"
    )
    return item_dict


def validate_that_riders_are_in_dict_of_90day_best_graphs_for_team_watts(
    zwift_IDs: list[str], dict_of_90day_best_graphs: dict[str, ZwiftPowerFlattened90dayWattsItem]
) -> None:
    for rider_ID in zwift_IDs:
        if rider_ID not in dict_of_90day_best_graphs:
            raise Exception(f"You made a boo-boo. Rider {rider_ID} is not in the dictionary of 90-day best graphs.")


def get_rider_nick_name_from_zwiftID(team_name: str, zwiftID: str) -> str:
    nick_name = RepositoryOfTeamRosters.get_rider_nick_name(team_name, zwiftID)
    return nick_name


@dataclass(frozen=True)
class IndividualCurveFits:
    rider: RiderComputeItem
    x_y_exponential: dict[int, float]
    x_y_cp_w_prime: dict[int, float]
    x_y_one_hour: dict[int, float]
    summary_exponential_fatigue_model: str
    summary_cp_w_prime: str
    summary_one_hour: str
    summary_pull: str


def fit_curves_and_print_summaries_for_an_individual(
    zwiftID: str, rider_name: str, rider_flattened_watts_graph: ZwiftPowerFlattened90dayWattsItem
) -> IndividualCurveFits:
    # sprint
    x_y_exponential = rider_flattened_watts_graph.export_x_y_ordinates_for_sprint_zone_modelling()
    (
        extrapolated_instantaneous_power_watts,
        asymptotic_power_watts,
        fatigue_time_constant_seconds,
        _r2,
        _rmse_exponential,
        _,
    ) = do_curve_fit_with_exponential_fatigue_model(x_y_exponential)

    # cp-w'
    x_y_cp_w_prime = rider_flattened_watts_graph.export_x_y_ordinates_for_cp_w_prime_modelling()
    critical_power_cp_w_prime, work_capacity_cp_w_prime, _, _, _ = do_curve_fit_with_critical_power_model(
        x_y_cp_w_prime
    )

    # one-hour - ftp
    x_y_one_hour = rider_flattened_watts_graph.export_x_y_ordinates_for_one_hour_zone_modelling()
    coefficient_one_hour, exponent_one_hour, _, _, _ = do_curve_fit_with_algebraic_power_law_model(x_y_one_hour)

    print("\nModelling completed. Thank you.\n")

    rider = RiderComputeItem(
        zwift_id=zwiftID,
        name=rider_name,
        jgh_exponential_fatigue_curve_extrapolated_instantaneous_power_watts=extrapolated_instantaneous_power_watts,
        jgh_exponential_fatigue_curve_asymptotic_power_watts=asymptotic_power_watts,
        jgh_exponential_fatigue_curve_fatigue_time_constant_seconds=fatigue_time_constant_seconds,
        jgh_cp_w_prime_curve_critical_power_parameter=critical_power_cp_w_prime,
        jgh_cp_w_prime_curve_work_capacity_parameter=work_capacity_cp_w_prime,
        jgh_60_min_curve_coefficient=coefficient_one_hour,
        jgh_60_min_curve_exponent=exponent_one_hour,
        jgh_when_curves_fitted=get_current_utc_iso8601_timestamp(),
    )

    summary_exponential_fatigue = f"sprint: {round(rider.get_n_second_curvefit_y_ordinate_watts(15))}w (15s)"
    summary_cp_w_prime = (
        f"critical (cp): {round(rider.jgh_cp_w_prime_curve_critical_power_parameter)}w, "
        f"work capacity: {round(rider.jgh_cp_w_prime_curve_work_capacity_parameter)} joules (w')"
    )
    summary_one_hour = f"one hour power: {round(rider.get_1_hour_curvefit_watts())}w"
    summary_pull = (
        f"TTT pull: {round(rider.get_proxy_30sec_pull_watts())} - "
        f"{round(rider.get_proxy_1_minute_pull_watts())} - {round(rider.get_proxy_2_minute_pull_watts())} - "
        f"{round(rider.get_proxy_4_minute_pull_watts())}w (30-60-120-240 seconds)"
    )

    print(f"{summary_exponential_fatigue}")
    print(f"{summary_cp_w_prime}")
    print(f"{summary_one_hour}")
    print(f"{summary_pull}")

    answer = IndividualCurveFits(
        rider=rider,
        x_y_exponential=x_y_exponential,
        x_y_cp_w_prime=x_y_cp_w_prime,
        x_y_one_hour=x_y_one_hour,
        summary_exponential_fatigue_model=summary_exponential_fatigue,
        summary_cp_w_prime=summary_cp_w_prime,
        summary_one_hour=summary_one_hour,
        summary_pull=summary_pull,
    )

    return answer


@dataclass(frozen=True)
class CurveToPlot:
    key: str  # which model: decay_one_hour, cp_w_prime-mid-range, exponential_fatigue, and anything else
    label: str
    colour: str
    x_ordinates: NDArray[np.float64]
    y_ordinates: NDArray[np.float64]


def evaluate_fitted_curves(
    fits: IndividualCurveFits,
    x_ordinates_exponential_fatigue: NDArray[np.float64],
    x_ordinates_cp_w: NDArray[np.float64],
    x_ordinates_decay: NDArray[np.float64],
) -> list[CurveToPlot]:
    """Evaluate the y-ordinates of the fitted model at the given x values"""
    rider = fits.rider
    answer = [
        CurveToPlot(
            key=exponential_fatigue_curve_key,
            label=fits.summary_exponential_fatigue_model,
            colour=exponential_fatigue_curve_colour,
            x_ordinates=x_ordinates_exponential_fatigue,
            y_ordinates=exponential_fatigue_model(
                x_ordinates_exponential_fatigue,
                rider.jgh_exponential_fatigue_curve_extrapolated_instantaneous_power_watts,
                rider.jgh_exponential_fatigue_curve_asymptotic_power_watts,
                rider.jgh_exponential_fatigue_curve_fatigue_time_constant_seconds,
            ),
        ),
        CurveToPlot(
            key=cp_w_prime_curve_key,
            label=fits.summary_cp_w_prime,
            colour=cp_w_prime_curve_colour,
            x_ordinates=x_ordinates_cp_w,
            y_ordinates=critical_power_model(
                x_ordinates_cp_w,
                rider.jgh_cp_w_prime_curve_critical_power_parameter,
                rider.jgh_cp_w_prime_curve_work_capacity_parameter,
            ),
        ),
        CurveToPlot(
            key=decay_curve_key,
            label=fits.summary_one_hour,
            colour=decay_curve_colour,
            x_ordinates=x_ordinates_decay,
            y_ordinates=algebraic_power_law_model(
                x_ordinates_decay, rider.jgh_60_min_curve_coefficient, rider.jgh_60_min_curve_exponent
            ),
        ),
    ]
    return answer


def build_zone_only_curves(fits: IndividualCurveFits) -> list[CurveToPlot]:
    """Each curve is drawn only across the zone it was fitted to."""
    answer = evaluate_fitted_curves(
        fits=fits,
        x_ordinates_exponential_fatigue=np.array(list(fits.x_y_exponential.keys()), dtype=float),
        x_ordinates_cp_w=np.array(list(fits.x_y_cp_w_prime.keys()), dtype=float),
        x_ordinates_decay=np.array(list(fits.x_y_one_hour.keys()), dtype=float),
    )
    return answer


def build_smooth_zone_only_curves(fits: IndividualCurveFits) -> list[CurveToPlot]:
    """Each curve is drawn smoothly, only across the x range of the zone it was fitted to."""

    def smooth_x(x_y: dict[int, float]) -> NDArray[np.float64]:
        # the models reject durations below 1 second
        return np.linspace(max(1, min(x_y.keys())), max(x_y.keys()), 200)

    return evaluate_fitted_curves(
        fits=fits,
        x_ordinates_exponential_fatigue=smooth_x(fits.x_y_exponential),
        x_ordinates_cp_w=smooth_x(fits.x_y_cp_w_prime),
        x_ordinates_decay=smooth_x(fits.x_y_one_hour),
    )


def build_full_range_curves(fits: IndividualCurveFits) -> list[CurveToPlot]:
    """All three curves are drawn across the full x range of the raw data."""
    all_x = [
        *fits.x_y_exponential.keys(),
        *fits.x_y_cp_w_prime.keys(),
        *fits.x_y_one_hour.keys(),
    ]
    # the models reject durations below 1 second
    x_full = np.linspace(max(1, min(all_x)), max(all_x), 500)
    return evaluate_fitted_curves(fits, x_full, x_full, x_full)


def build_combined_curve(fits: IndividualCurveFits) -> list[CurveToPlot]:
    """
    Build a single composite curve spanning the x_ordinates of the zone curves.
    Generate power ordinates using the method get_n_second_curvefit_y_ordinate_watts(..)
    of class RiderComputeItem(FrozenZwiftIdBase).
    """

    zone_curves = build_zone_only_curves(fits)
    all_x = np.concatenate([curve.x_ordinates for curve in zone_curves])
    # the models reject durations below 1 second
    x_axis_points = np.linspace(max(1, all_x.min()), all_x.max(), 500)
    y_axis_data = np.array([fits.rider.get_n_second_curvefit_y_ordinate_watts(x) for x in x_axis_points], dtype=float)
    combined_summary = f"Combined curve: {round(fits.rider.get_n_second_curvefit_y_ordinate_watts(15))} {round(fits.rider.get_n_second_curvefit_y_ordinate_watts(300))} {round(fits.rider.get_n_second_curvefit_y_ordinate_watts(3600))}w (sprint-map-ftp)"

    return [
        CurveToPlot(
            key=combined_curve_key,
            label=combined_summary,
            colour=combined_curve_colour,
            x_ordinates=x_axis_points,
            y_ordinates=y_axis_data,
        )
    ]


def plot_curve_fit_chart_for_an_individual(
    rider_name: str, fits: IndividualCurveFits, curves: list[CurveToPlot]
) -> None:
    """
    Plot fitted power curves for a single rider over the raw zone data.

    Shows a matplotlib chart of the raw data points for the three zones, with
    the given curves overlaid. The axes are scaled to the raw data, so a curve
    that rises above it, such as the steep short-duration end of a full-range
    curve, runs off the top of the chart. The chart is shown in a blocking window.

    Args:
        rider_name: Rider's display name, used as the chart title.
        fits: The result of fit_curves_and_print_summaries_for_an_individual.
        curves: The curves to overlay, e.g. from build_zone_only_curves.
    """
    xdata_exponential = list(fits.x_y_exponential.keys())
    ydata_exponential = list(fits.x_y_exponential.values())
    xdata_cp_w_prime = list(fits.x_y_cp_w_prime.keys())
    ydata_cp_w_prime = list(fits.x_y_cp_w_prime.values())
    xdata_one_hour = list(fits.x_y_one_hour.keys())
    ydata_one_hour = list(fits.x_y_one_hour.values())

    xdata_pull = [30, 60, 120, 240]
    ydata_pull = [
        fits.rider.get_proxy_30sec_pull_watts(),
        fits.rider.get_proxy_1_minute_pull_watts(),
        fits.rider.get_proxy_2_minute_pull_watts(),
        fits.rider.get_proxy_4_minute_pull_watts(),
    ]

    max_x = max(*xdata_exponential, *xdata_cp_w_prime, *xdata_one_hour, *xdata_pull)
    max_y = max(*ydata_exponential, *ydata_cp_w_prime, *ydata_one_hour, *ydata_pull)

    plt.figure(figsize=(10, 6))

    plt.scatter(
        xdata_exponential, ydata_exponential, color=exponential_fatigue_curve_colour, label="sprint coordinates"
    )
    plt.scatter(xdata_cp_w_prime, ydata_cp_w_prime, color=cp_w_prime_curve_colour, label="critical power coordinates")
    plt.scatter(xdata_one_hour, ydata_one_hour, color=decay_curve_colour, label="one hour coordinates")
    plt.scatter(xdata_pull, ydata_pull, color="orange", label="TTT-pull coordinates")

    for curve in curves:
        plt.plot(curve.x_ordinates, curve.y_ordinates, color=curve.colour, label=curve.label)

    plt.xlabel("Duration (minutes)")
    plt.ylabel(f"ZwiftPower {ZWIFTPOWER_GRAPH_90_OR_30_DAY_WINDOW}-best graph (Watts)")
    plt.title(f"{rider_name}")

    plt.xlim(0, max_x * 1.05)
    plt.ylim(0, max_y * 1.05)
    ax = plt.gca()
    set_x_axis_seconds_in_minute_ticks(ax, int(max_x))
    set_y_axis_units_ticks(ax, int(max_y))

    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.show()


def plot_comparative_chart_of_curves_for_a_list_of_riders(
    chart_title: str, curves_by_rider_name: dict[str, list[CurveToPlot]], x_axis_in_seconds: bool = False
) -> None:
    """
    Plot the given curves of several riders on one chart for side-by-side visual
    comparison. One colour per rider; where a rider has more than one curve, each
    curve gets its own line style. Raw scatter data is omitted to keep the chart readable.

    Args:
        chart_title: Title of the chart.
        curves_by_rider_name: The curves to draw for each rider, keyed by rider name.
        x_axis_in_seconds: If True, the x axis is in seconds with a tick every 5 seconds;
            otherwise it is in minutes with a tick every 5 minutes.
    """
    # matplotlib's default colour cycle has 10 colours; riders beyond that reuse colours
    colour_cycle = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    line_styles = ["-", "--", ":", "-."]

    _, ax = plt.subplots(figsize=(12, 7))

    max_x = 0.0
    max_y = 0.0

    for rider_idx, (rider_name, curves) in enumerate(curves_by_rider_name.items()):
        colour = colour_cycle[rider_idx % len(colour_cycle)]
        for curve_idx, curve in enumerate(curves):
            ax.plot(
                curve.x_ordinates,
                curve.y_ordinates,
                color=colour,
                linestyle=line_styles[curve_idx % len(line_styles)],
                linewidth=2 if curve_idx == 0 else 1.5,
                label=f"{rider_name} | {curve.label}",
            )
            max_x = max(max_x, float(np.max(curve.x_ordinates)))
            max_y = max(max_y, float(np.max(curve.y_ordinates)))

    ax.set_xlim(0, max_x * 1.05)
    ax.set_ylim(0, max_y * 1.05)

    if x_axis_in_seconds:
        set_x_axis_units_ticks(ax, int(max_x), interval_units=5)
        ax.set_xlabel("Duration (seconds)")
    else:
        set_x_axis_seconds_in_minute_ticks(ax, int(max_x))
        ax.set_xlabel("Duration (minutes)")
    set_y_axis_units_ticks(ax, int(max_y))

    ax.set_ylabel(f"ZwiftPower {ZWIFTPOWER_GRAPH_90_OR_30_DAY_WINDOW}-best graph (Watts)")
    ax.set_title(chart_title)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, loc="upper right")

    plt.tight_layout()
    plt.show()


def plot_comparative_charts_of_curve_fits_for_list_of_riders(
    fits_by_rider_name: dict[str, IndividualCurveFits],
) -> None:
    """
    Plot three comparative charts for the riders: 1) the one-hour and cp-w' curves,
    2) the exponential fatigue curves, and 3) the composite curves.
    """
    zone_curves_by_rider_name = {name: build_smooth_zone_only_curves(fits) for name, fits in fits_by_rider_name.items()}

    plot_comparative_chart_of_curves_for_a_list_of_riders(
        "Comparative curve fits: exponential fatigue",
        {
            name: [curve for curve in curves if curve.key == exponential_fatigue_curve_key]
            for name, curves in zone_curves_by_rider_name.items()
        },
        x_axis_in_seconds=True,
    )

    plot_comparative_chart_of_curves_for_a_list_of_riders(
        "Comparative curve fits: one-hour (true ftp) and cp-w' (critical power)",
        {
            name: [curve for curve in curves if curve.key in (decay_curve_key, cp_w_prime_curve_key)]
            for name, curves in zone_curves_by_rider_name.items()
        },
    )
    plot_comparative_chart_of_curves_for_a_list_of_riders(
        "Comparative curve fits: combined",
        {name: build_combined_curve(fits) for name, fits in fits_by_rider_name.items()},
    )


def main(team_name: str, zwiftIDs_of_riders_to_model: list[str], zwiftID_of_rider_to_plot_individually: str) -> None:
    """
    Run the whole workflow: validate, load, then plot.

    Validates the directories and filenames, then checks that the riders (the
    riders to model and the individual rider) are on the team. It loads the
    team's 90-day best graphs, checks that every one of those riders has data,
    and fits each rider once. It plots three detailed curve-fit charts for the
    individual rider, then three comparative charts for all of the riders to
    model: one-hour and cp-w', exponential fatigue, and composite.

    Args:
        team_name: Name of the team in RepositoryOfTeamRosters.
        zwiftIDs_of_riders_to_model: Zwift IDs of riders for the comparative charts.
        zwiftID_of_rider_to_plot_individually: Zwift ID of the rider for the
            detailed individual charts. This rider must be on the team and have
            loaded data, but need not be in zwiftIDs_of_riders_to_model.

    Raises:
        Exception: If any rider is missing from the roster or the loaded data,
            or if a required path or filename is invalid.
    """
    all_zwiftIDs = list(dict.fromkeys([*zwiftIDs_of_riders_to_model, zwiftID_of_rider_to_plot_individually]))

    validate_dirpaths_and_filenames()
    validate_that_riders_are_on_team_in_repository(all_zwiftIDs, team_name)
    dict_of_90day_best_graphs_for_team_watts = load_dict_of_90day_best_graphs_for_team_watts(team_name)
    validate_that_riders_are_in_dict_of_90day_best_graphs_for_team_watts(
        all_zwiftIDs, dict_of_90day_best_graphs_for_team_watts
    )

    # fit each rider once
    nick_names_by_zwiftID = {zwiftID: get_rider_nick_name_from_zwiftID(team_name, zwiftID) for zwiftID in all_zwiftIDs}
    fits_by_zwiftID = {
        zwiftID: fit_curves_and_print_summaries_for_an_individual(
            zwiftID, nick_names_by_zwiftID[zwiftID], dict_of_90day_best_graphs_for_team_watts[zwiftID]
        )
        for zwiftID in all_zwiftIDs
    }

    # plot a single rider
    nick_name_rider_1 = nick_names_by_zwiftID[zwiftID_of_rider_to_plot_individually]
    fits_rider_1 = fits_by_zwiftID[zwiftID_of_rider_to_plot_individually]
    plot_curve_fit_chart_for_an_individual(nick_name_rider_1, fits_rider_1, build_zone_only_curves(fits_rider_1))
    # plot_curve_fit_chart_for_an_individual(nick_name_rider_1, fits_rider_1, build_full_range_curves(fits_rider_1))
    plot_curve_fit_chart_for_an_individual(nick_name_rider_1, fits_rider_1, build_combined_curve(fits_rider_1))

    # plot multiple riders on shared charts for side-by-side visual comparison
    # plot_comparative_charts_of_curve_fits_for_list_of_riders(
    #     {nick_names_by_zwiftID[zwiftID]: fits_by_zwiftID[zwiftID] for zwiftID in zwiftIDs_of_riders_to_model}
    # )


# main runner
if __name__ == "__main__":
    import logging

    from jgh_exceptions import AlertMessageError
    from jgh_logging import log_event, setup_json_logging
    from storage_config import DIRPATH_LOGGING

    setup_json_logging(DIRPATH_LOGGING)
    logger = logging.getLogger()

    try:
        # Catalogue of selectable riders and their Zwift IDs for modelling
        alex_shiver = "2619046"
        anthony_dangelo = "7712769"  # no current data on zr.app
        barry_b = "5490373"
        bill_henson = "5726145"
        brandi_steeve = "991817"
        brent_huser = "480698"
        bryan_bumpas = "9011"
        carrie_merrit = "456545"
        ceri_pritchard = "4204538"
        chris_lockwood = "6944221"  # no current data on zr.app
        coryc = "5569057"
        curtis_repen = "473087"
        dave_k = "3147366"
        david_evanetich = "4945836"
        dayton_danielson = "172105"
        deesh_bhattal = "3024592"
        giao_nguyen = "183277"
        henry_llamas_iv = "1604216"
        husky = "5134"
        john_hughes = "1884456"
        josh_neil = "2508033"
        ken_chappell = "1111583"  # no current data on zr.app
        kent_johnson = "618585"
        lisa_bick = "846200"
        lynsey_s = "383480"
        mark_b = "5530045"
        matt_steeve = "1024413"
        melissa_warwick = "1657744"
        meridith_leubner = "1707548"
        richard_m = "1193"  # no current data on zr.app
        scott_m = "11526"
        sean_o_reilly = "7160372"  # no current data on zr.app
        selena_shaik = "2682791"  # no current data on zr.app
        steve_seiler = "6142432"
        stewart_lalieu = "103825"
        tim_r = "5421258"
        tom_bick = "11741"
        tony_chang = "7460730"

        _team_name = "scratchpad"
        _zwiftIDs_of_riders_to_model: list[str] = [
            # brent_huser,
            # josh_neil,
            # curtis_repen,
            # david_evanetich,
            kent_johnson,
            bill_henson,
            # dave_k,
            # mark_b,
            # henry_llamas_iv,
            # tony_chang,
            john_hughes,
        ]
        _zwiftID_of_rider_to_plot_individually: str = john_hughes

        start_time = time.time()
        main(_team_name, _zwiftIDs_of_riders_to_model, _zwiftID_of_rider_to_plot_individually)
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
