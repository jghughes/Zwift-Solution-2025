"""
- Plots the fitted curves of one rider on individual charts, and of several riders
  on shared comparative charts: exponential fatigue, one-hour and cp-w', and combined.
"""

import logging
import time
from pathlib import Path

import matplotlib.pyplot as plt
from tabulate import tabulate

from bundle_of_curves_item import BundleOfCurvesItem
from bundle_of_drawable_curves_to_plot import BundleOfDrawableCurvesToPlot, PortrayalEnum
from constants import CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD, SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD
from drawable_curve_to_plot import FittedModelEnum
from jgh_exceptions import AlertMessageError
from jgh_logging import log_event, setup_json_logging
from jgh_path_helpers import throw_if_any_dirpath_invalid_or_not_exists, throw_if_any_filename_invalid
from matplot_utilities import set_x_axis_seconds_in_minute_ticks, set_y_axis_units_ticks
from power_curve_fitting import compute_bundle_of_fitted_curves
from rider_curve_plotting import (
    make_bundle_of_drawable_curves_to_plot,
    make_composite_solid_line_to_plot,
    make_fitted_solid_lines_to_plot,
    plot_chart_of_line_curves_for_list_of_riders,
)
from storage_config import (
    DIRPATH_LOGGING,
    DIRPATH_RUBBISH_SCRATCHPAD,
    DIRPATH_VISUAL_STUDIO_PYTHON_PROJECT,
    DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES,
    FILENAME_RIDER_COMPUTE_DTO_JSON_DICT,
)
from team_rider_lookups import (
    get_rider_nick_name_from_zwiftID,
    load_dict_of_90day_best_graphs_for_team_watts,
    validate_that_riders_are_in_dict_of_90day_best_graphs_for_team_watts,
    validate_that_riders_are_on_team_in_repository,
)
from zwiftpower_flattened_90_day_watts_item import (
    ZWIFTPOWER_GRAPH_90_OR_30_DAY_WINDOW,
)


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


def plot_chart_for_single_rider(
    bundle: BundleOfDrawableCurvesToPlot,
    portrayal_enum: PortrayalEnum,
    must_plot_composite_curve_only: bool = False,
) -> None:
    """
    Plot fitted power curves for a single rider over the raw zone data.

    Shows a matplotlib chart of the raw data points for the three zones, with
    the given curves overlaid. The axes are scaled to the raw data, so a curve
    that rises above it, such as the steep short-duration end of a full-range
    curve, runs off the top of the chart. The chart is shown in a blocking window.

    Args:
        bundle: The rider's fitted curves and raw data. The rider's name is used as the chart title.
        portrayal_enum: The style to use for plotting the curves.
        must_plot_composite_curve_only: If True, only the composite curve is plotted.
    """
    max_x = max(
        bundle.sprint_curve.x_ordinates.max(),
        bundle.cp_w_prime_curve.x_ordinates.max(),
        bundle.endurance_curve.x_ordinates.max(),
        bundle.ttt_proxies_curve.x_ordinates.max(),
        bundle.bespoke_curve.x_ordinates.max(),
    )
    max_y = max(
        bundle.sprint_curve.y_ordinates.max(),
        bundle.cp_w_prime_curve.y_ordinates.max(),
        bundle.endurance_curve.y_ordinates.max(),
        bundle.ttt_proxies_curve.y_ordinates.max(),
        bundle.bespoke_curve.y_ordinates.max(),
    )

    plt.figure(figsize=(10, 6))

    # step 1: all the scatter plots
    plt.scatter(
        bundle.sprint_curve.x_ordinates,
        bundle.sprint_curve.y_ordinates,
        color=bundle.sprint_curve.colour.value,
        label="Anaerobic sprint sample coordinates (exponential decay formula)",
    )
    plt.scatter(
        bundle.cp_w_prime_curve.x_ordinates,
        bundle.cp_w_prime_curve.y_ordinates,
        color=bundle.cp_w_prime_curve.colour.value,
        label="Critical power sample coordinates (cp_w' formula)",
    )
    plt.scatter(
        bundle.endurance_curve.x_ordinates,
        bundle.endurance_curve.y_ordinates,
        color=bundle.endurance_curve.colour.value,
        label="Pseudo-ftp sample coordinates (decay formula)",
    )
    plt.scatter(
        bundle.ttt_proxies_curve.x_ordinates,
        bundle.ttt_proxies_curve.y_ordinates,
        color=bundle.ttt_proxies_curve.colour.value,
        label=bundle.ttt_proxies_curve.label,
    )
    plt.scatter(
        bundle.bespoke_curve.x_ordinates,
        bundle.bespoke_curve.y_ordinates,
        color=bundle.bespoke_curve.colour.value,
        label=bundle.bespoke_curve.label,
    )

    # step 2: all the line curves
    if must_plot_composite_curve_only:
        curve = make_composite_solid_line_to_plot(bundle)
        plt.plot(curve.x_ordinates, curve.y_ordinates, color=curve.colour.value, label=curve.label)
    else:
        for curve in make_fitted_solid_lines_to_plot(bundle, portrayal_enum):
            plt.plot(curve.x_ordinates, curve.y_ordinates, color=curve.colour.value, label=curve.label)

    plt.xlabel("Duration (minutes)")
    plt.ylabel(f"ZwiftPower {ZWIFTPOWER_GRAPH_90_OR_30_DAY_WINDOW}-best graph (Watts)")
    plt.title(bundle.rider.name)

    plt.xlim(0, max_x * 1.05)
    plt.ylim(0, max_y * 1.05)
    ax = plt.gca()
    set_x_axis_seconds_in_minute_ticks(ax, int(max_x))
    set_y_axis_units_ticks(ax, int(max_y))

    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.show()


def plot_comparative_charts_for_list_of_riders(
    dict_of_bundles_to_plot: dict[str, BundleOfDrawableCurvesToPlot],
) -> None:
    dict_of_curves_to_plot = {
        rider_name: make_fitted_solid_lines_to_plot(bundle_to_plot, PortrayalEnum.SMOOTH)
        for rider_name, bundle_to_plot in dict_of_bundles_to_plot.items()
    }
    plot_chart_of_line_curves_for_list_of_riders(
        "Comparatives: exponential fatigue formula (sprint)",
        {
            rider_name: [curve for curve in drawable_curves if curve.fitted_model_enum == FittedModelEnum.SPRINT]
            for rider_name, drawable_curves in dict_of_curves_to_plot.items()
        },
        must_show_x_axis_in_seconds=True,
    )
    plot_chart_of_line_curves_for_list_of_riders(
        "Comparatives: cp-w' formula (critical power) and decay formula (endurance)",
        {
            rider_name: [
                curve
                for curve in drawable_curves
                if curve.fitted_model_enum in (FittedModelEnum.CP_WPRIME, FittedModelEnum.ENDURANCE)
            ]
            for rider_name, drawable_curves in dict_of_curves_to_plot.items()
        },
    )
    plot_chart_of_line_curves_for_list_of_riders(
        "Comparatives: sprint formula and cp-w' formula (critical power)",
        {
            rider_name: [
                curve
                for curve in drawable_curves
                if curve.fitted_model_enum in (FittedModelEnum.SPRINT, FittedModelEnum.CP_WPRIME)
            ]
            for rider_name, drawable_curves in dict_of_curves_to_plot.items()
        },
    )
    plot_chart_of_line_curves_for_list_of_riders(
        "Comparatives: final three formulae stitched together (sprint, cp-w', endurance)",
        {
            rider_name: [make_composite_solid_line_to_plot(bundle_to_plot)]
            for rider_name, bundle_to_plot in dict_of_bundles_to_plot.items()
        },
    )


def main(team_name: str, zwiftIDs_of_riders_to_model: list[str], zwiftID_of_rider_to_plot_individually: str) -> None:
    """
    Run the whole workflow: validate, load, then plot.

    Validates the directories and filenames, then checks that the riders (the
    riders to model and the individual rider) are on the team. It loads the
    team's 90-day best graphs, checks that every one of those riders has data,
    and fits each of those riders once. It plots two detailed curve-fit charts for the
    individual rider (the three zone curves, then the composite curve), then one
    comparative chart of the composite curves of all of the riders to model.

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

    def print_summary_of_three_fitted_curves(bundle_of_fitted_curves: BundleOfCurvesItem) -> None:
        """Print a table to the console of the metrics of the three fitted curves: description, value, units."""
        sprint_to_cp_x = round(SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD, 1)
        cp_to_endurance_x = round(CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD, 1)

        sprint_fit = bundle_of_fitted_curves.fitted_sprint_curve
        cp_w_prime_fit = bundle_of_fitted_curves.fitted_cp_w_prime_curve
        endurance_fit = bundle_of_fitted_curves.fitted_endurance_curve

        rows: list[list[str]] = [
            ["sprint curve: p_max", f"{round(sprint_fit.p_max_watts)}", "watts"],
            ["sprint curve: p_aer", f"{round(sprint_fit.p_aer_watts)}", "watts"],
            ["sprint curve: tau (time constant)", f"{round(sprint_fit.tau_seconds)}", "seconds"],
            [
                "sprint curve: rmse",
                f"{round(sprint_fit.rmse_percent_of_p_15_seconds_watts, 1)}",
                "% of P(15) watts",
            ],
            ["sprint curve: P(15)", f"{round(sprint_fit.n_second_watts(15))}", "watts"],
            [
                f"sprint curve: handover to cp at P({sprint_to_cp_x})",
                f"{round(sprint_fit.n_second_watts(SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD))}",
                "watts",
            ],
            ["", "", ""],
            [
                f"cp curve: takeover from sprint at P({sprint_to_cp_x})",
                f"{round(cp_w_prime_fit.n_second_watts(SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD))}",
                "watts",
            ],
            ["cp curve: critical power (cp)", f"{round(cp_w_prime_fit.critical_power_watts)}", "watts"],
            ["cp curve: work capacity (w')", f"{round(cp_w_prime_fit.work_capacity_joules)}", "joules"],
            [
                "cp curve: rmse",
                f"{round(cp_w_prime_fit.rmse_percent_of_p_5_minute_watts, 1)}",
                "% of P(5 min) watts",
            ],
            ["cp curve: P(15)", f"{round(cp_w_prime_fit.n_second_watts(15))}", "watts"],
            [
                f"cp curve: handover to endurance at T({cp_to_endurance_x})",
                f"{round(cp_w_prime_fit.n_second_watts(CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD))}",
                "watts",
            ],
            ["", "", ""],
            [
                f"endurance curve: takeover from cp at T({cp_to_endurance_x})",
                f"{round(endurance_fit.n_second_watts(CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD))}",
                "watts",
            ],
            [
                "endurance curve: coefficient",
                f"{round(endurance_fit.coefficient)}",
                "watts at intersection with Y-axis",
            ],
            ["endurance curve: exponent", f"{round(endurance_fit.exponent, 4)}", "dimensionless"],
            [
                "endurance curve: rmse",
                f"{round(endurance_fit.rmse_percent_of_40_minute_power, 1)}",
                "% of 40 minute watts",
            ],
            ["endurance curve: one hour power", f"{round(endurance_fit.n_second_watts(3_600))}", "watts"],
            ["", "", ""],
            ["sprint curve is recommended", f"{sprint_fit.isRecommended}", ""],
            ["cp curve is recommended", f"{cp_w_prime_fit.isRecommended}", ""],
            ["endurance curve is recommended", f"{endurance_fit.isRecommended}", ""],
        ]
        print()
        print(
            tabulate(
                rows,
                headers=["Description", "Value", "Units"],
                tablefmt="psql",
                disable_numparse=True,
                colalign=("left", "right", "left"),
            )
        )

    validate_dirpaths_and_filenames()

    all_zwiftIDs = list(dict.fromkeys([*zwiftIDs_of_riders_to_model, zwiftID_of_rider_to_plot_individually]))

    validate_that_riders_are_on_team_in_repository(all_zwiftIDs, team_name)
    rider_names_by_zwiftID = {zwiftID: get_rider_nick_name_from_zwiftID(team_name, zwiftID) for zwiftID in all_zwiftIDs}
    dict_of_90day_best_graphs_for_team_watts = load_dict_of_90day_best_graphs_for_team_watts(team_name)
    validate_that_riders_are_in_dict_of_90day_best_graphs_for_team_watts(
        all_zwiftIDs, dict_of_90day_best_graphs_for_team_watts
    )

    dict_of_data_bundles_to_plot_by_zwiftID: dict[str, BundleOfDrawableCurvesToPlot] = {}

    for zwiftID in all_zwiftIDs:
        rider_flattened_watts_graph = dict_of_90day_best_graphs_for_team_watts[zwiftID]
        bundle_of_fitted_curves = compute_bundle_of_fitted_curves(zwiftID, rider_flattened_watts_graph)
        if bundle_of_fitted_curves is None:
            raise AlertMessageError(
                f"Rider {rider_names_by_zwiftID[zwiftID]} ({zwiftID}) has too little data, "
                "or data that could not be fitted, for curve fitting."
            )
        print(f"\nModelling completed for rider {rider_names_by_zwiftID[zwiftID]} ({zwiftID}).")
        print_summary_of_three_fitted_curves(bundle_of_fitted_curves)
        bundle_to_plot = make_bundle_of_drawable_curves_to_plot(
            zwiftID, rider_names_by_zwiftID[zwiftID], bundle_of_fitted_curves, rider_flattened_watts_graph
        )
        dict_of_data_bundles_to_plot_by_zwiftID[zwiftID] = bundle_to_plot

    # plot a single rider
    bundle_to_plot = dict_of_data_bundles_to_plot_by_zwiftID[zwiftID_of_rider_to_plot_individually]

    plot_chart_for_single_rider(
        bundle_to_plot,
        PortrayalEnum.SMOOTH,
    )
    plot_chart_for_single_rider(
        bundle_to_plot,
        PortrayalEnum.FULL_RANGE,
    )
    plot_chart_for_single_rider(bundle_to_plot, PortrayalEnum.SMOOTH, must_plot_composite_curve_only=True)

    # plot multiple riders on shared charts for side-by-side visual comparison
    plot_comparative_charts_for_list_of_riders(
        {
            rider_names_by_zwiftID[zwiftID]: dict_of_data_bundles_to_plot_by_zwiftID[zwiftID]
            for zwiftID in zwiftIDs_of_riders_to_model
        }
    )


# main runner
if __name__ == "__main__":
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

        will_jordan = "6180303"
        urs_zimmerman = "404252"
        jose_guzman = "212550"

        _team_name = "rangers"
        _zwiftIDs_of_riders_to_compare: list[str] = [
            henry_llamas_iv,
            josh_neil,
            dayton_danielson,
            # brent_huser,
            curtis_repen,
            david_evanetich,
            # kent_johnson,
            # bill_henson,
            # mark_b,
            # tony_chang,
            deesh_bhattal,
            john_hughes,
        ]
        _zwiftID_of_rider_to_plot_individually: str = kent_johnson
        start_time = time.time()
        main(_team_name, _zwiftIDs_of_riders_to_compare, _zwiftID_of_rider_to_plot_individually)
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
