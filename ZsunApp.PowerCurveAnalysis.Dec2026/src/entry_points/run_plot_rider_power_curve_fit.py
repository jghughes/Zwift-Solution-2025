"""
- Plots the fitted curves of one rider on individual charts, and of several riders
  on shared comparative charts: the sprint, cp-w' and endurance curves, and the composite of the three.
"""

import logging
import time
from pathlib import Path

import matplotlib.pyplot as plt
from tabulate import tabulate

from application_exceptions import AlertMessageError
from bundle_of_datasets_to_plot import BundleOfDatasetsToPlot, CurveSamplingEnum, CurveXRangeEnum
from bundle_of_fitted_curves_item import BundleOfFittedCurvesItem
from dataset_to_plot import FittedCurveKindEnum
from file_path_validation import throw_if_any_dirpath_invalid_or_not_exists, throw_if_any_filename_invalid
from json_logging import log_event, setup_json_logging
from matplotlib_axis_tick_helpers import set_x_axis_seconds_in_minute_ticks, set_y_axis_units_ticks
from power_curve_fitting import compute_bundle_of_fitted_curves
from power_curve_fitting_constants import CP_W_PRIME_TO_ENDURANCE_HANDOVER_X_ORD, SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD
from rider_curve_plotting import (
    make_bundle_of_datasets_to_plot,
    make_composite_line_dataset_to_plot,
    make_fitted_line_datasets_to_plot,
    plot_chart_of_line_datasets_for_list_of_riders,
    plot_dataset,
)
from storage_config import (
    DIRPATH_LOGGING,
    DIRPATH_RUBBISH_SCRATCHPAD,
    DIRPATH_VISUAL_STUDIO_PYTHON_PROJECT,
    DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES,
    FILENAME_RIDER_COMPUTE_DTO_JSON_LIST,
)
from team_rider_lookups import (
    get_rider_nick_name_from_zwift_id,
    load_zwiftpower_90_day_best_watts_for_team,
    validate_that_riders_are_on_team_in_repository,
    validate_that_riders_have_zwiftpower_90_day_best_watts,
)
from zwiftpower_90_day_best_watts_item import (
    SELECTED_ZWIFTPOWER_GRAPH_WINDOW_KEY,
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
    throw_if_any_filename_invalid([FILENAME_RIDER_COMPUTE_DTO_JSON_LIST])


def _plot_chart_for_single_rider(
    bundle: BundleOfDatasetsToPlot,
    sampling: CurveSamplingEnum,
    x_range: CurveXRangeEnum,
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
        sampling: At which x values the fitted curves are evaluated.
        x_range: Which stretch of the x axis each fitted curve covers.
        must_plot_composite_curve_only: If True, only the composite curve is plotted.
    """
    raw_datasets = [
        bundle.sprint_dataset,
        bundle.cp_w_prime_dataset,
        bundle.endurance_dataset,
        bundle.team_time_trial_pull_watts_dataset,
        bundle.bespoke_dataset,
    ]
    max_x = max(dataset.x_values.max() for dataset in raw_datasets)
    max_y = max(dataset.y_values.max() for dataset in raw_datasets)

    plt.figure(figsize=(10, 6))

    # step 1: all the raw datasets
    plot_dataset(bundle.sprint_dataset, label="Anaerobic sprint sample coordinates (sprint formula)")
    plot_dataset(bundle.cp_w_prime_dataset, label="Critical power sample coordinates (cp_w' formula)")
    plot_dataset(bundle.endurance_dataset, label="Pseudo-ftp sample coordinates (endurance formula)")
    plot_dataset(bundle.team_time_trial_pull_watts_dataset)
    plot_dataset(bundle.bespoke_dataset)

    # step 2: all the line datasets
    if must_plot_composite_curve_only:
        plot_dataset(make_composite_line_dataset_to_plot(bundle))
    else:
        for line_dataset in make_fitted_line_datasets_to_plot(bundle, sampling, x_range):
            plot_dataset(line_dataset)

    plt.xlabel("Duration (minutes)")
    plt.ylabel(f"ZwiftPower {SELECTED_ZWIFTPOWER_GRAPH_WINDOW_KEY}-best graph (Watts)")
    plt.title(bundle.rider.name)

    plt.xlim(0, max_x * 1.05)
    plt.ylim(0, max_y * 1.05)
    ax = plt.gca()
    set_x_axis_seconds_in_minute_ticks(ax, int(max_x))
    set_y_axis_units_ticks(ax, int(max_y))

    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.show()


def _plot_comparative_charts_for_list_of_riders(
    dict_of_bundles_to_plot: dict[str, BundleOfDatasetsToPlot],
) -> None:
    dict_of_line_datasets_to_plot = {
        rider_name: make_fitted_line_datasets_to_plot(
            bundle_to_plot, CurveSamplingEnum.EVENLY_SPACED, CurveXRangeEnum.EACH_CURVE_WITHIN_ITS_OWN_ZONE
        )
        for rider_name, bundle_to_plot in dict_of_bundles_to_plot.items()
    }
    plot_chart_of_line_datasets_for_list_of_riders(
        "Comparatives: exponential fatigue formula (sprint)",
        {
            rider_name: [
                dataset for dataset in line_datasets if dataset.fitted_curve_kind == FittedCurveKindEnum.SPRINT
            ]
            for rider_name, line_datasets in dict_of_line_datasets_to_plot.items()
        },
        must_show_x_axis_in_seconds=True,
    )
    plot_chart_of_line_datasets_for_list_of_riders(
        "Comparatives: cp-w' formula (critical power) and endurance formula (endurance)",
        {
            rider_name: [
                dataset
                for dataset in line_datasets
                if dataset.fitted_curve_kind in (FittedCurveKindEnum.CP_W_PRIME, FittedCurveKindEnum.ENDURANCE)
            ]
            for rider_name, line_datasets in dict_of_line_datasets_to_plot.items()
        },
    )
    plot_chart_of_line_datasets_for_list_of_riders(
        "Comparatives: sprint formula and cp-w' formula (critical power)",
        {
            rider_name: [
                dataset
                for dataset in line_datasets
                if dataset.fitted_curve_kind in (FittedCurveKindEnum.SPRINT, FittedCurveKindEnum.CP_W_PRIME)
            ]
            for rider_name, line_datasets in dict_of_line_datasets_to_plot.items()
        },
    )
    plot_chart_of_line_datasets_for_list_of_riders(
        "Comparatives: final three formulae stitched together (sprint, cp-w', endurance)",
        {
            rider_name: [make_composite_line_dataset_to_plot(bundle_to_plot)]
            for rider_name, bundle_to_plot in dict_of_bundles_to_plot.items()
        },
    )


def main(team_name: str, zwift_ids_of_riders_to_model: list[str], zwift_id_of_rider_to_plot_individually: str) -> None:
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
        zwift_ids_of_riders_to_model: Zwift IDs of riders for the comparative charts.
        zwift_id_of_rider_to_plot_individually: Zwift ID of the rider for the
            detailed individual charts. This rider must be on the team and have
            loaded data, but need not be in zwift_ids_of_riders_to_model.

    Raises:
        Exception: If any rider is missing from the roster or the loaded data,
            or if a required path or filename is invalid.
    """

    def print_summary_of_three_fitted_curves(bundle_of_fitted_curves: BundleOfFittedCurvesItem) -> None:
        """Print a table to the console of the metrics of the three fitted curves: description, value, units."""
        sprint_to_cp_x = round(SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD, 1)
        cp_to_endurance_x = round(CP_W_PRIME_TO_ENDURANCE_HANDOVER_X_ORD, 1)

        sprint_fit = bundle_of_fitted_curves.fitted_sprint_curve
        cp_w_prime_fit = bundle_of_fitted_curves.fitted_cp_w_prime_curve
        endurance_fit = bundle_of_fitted_curves.fitted_endurance_curve

        rows: list[list[str]] = [
            ["sprint curve: p_max", f"{round(sprint_fit.p_max_watts)}", "watts"],
            ["sprint curve: p_vo2max", f"{round(sprint_fit.p_vo2max_watts)}", "watts"],
            ["sprint curve: tau (time constant)", f"{round(sprint_fit.tau_seconds)}", "seconds"],
            [
                "sprint curve: rmse",
                f"{round(sprint_fit.rmse_percent_of_p_15_seconds_watts, 1)}",
                "% of P(15) watts",
            ],
            ["sprint curve: P(15)", f"{round(sprint_fit.get_predicted_watts(15))}", "watts"],
            [
                f"sprint curve: handover to cp at P({sprint_to_cp_x})",
                f"{round(sprint_fit.get_predicted_watts(SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD))}",
                "watts",
            ],
            ["", "", ""],
            [
                f"cp curve: takeover from sprint at P({sprint_to_cp_x})",
                f"{round(cp_w_prime_fit.get_predicted_watts(SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD))}",
                "watts",
            ],
            ["cp curve: critical power (cp)", f"{round(cp_w_prime_fit.critical_power_watts)}", "watts"],
            ["cp curve: w prime (w')", f"{round(cp_w_prime_fit.w_prime_joules)}", "joules"],
            [
                "cp curve: rmse",
                f"{round(cp_w_prime_fit.rmse_percent_of_p_5_minute_watts, 1)}",
                "% of P(5 min) watts",
            ],
            ["cp curve: P(15)", f"{round(cp_w_prime_fit.get_predicted_watts(15))}", "watts"],
            [
                f"cp curve: handover to endurance at T({cp_to_endurance_x})",
                f"{round(cp_w_prime_fit.get_predicted_watts(CP_W_PRIME_TO_ENDURANCE_HANDOVER_X_ORD))}",
                "watts",
            ],
            ["", "", ""],
            [
                f"endurance curve: takeover from cp at T({cp_to_endurance_x})",
                f"{round(endurance_fit.get_predicted_watts(CP_W_PRIME_TO_ENDURANCE_HANDOVER_X_ORD))}",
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
            ["endurance curve: one hour power", f"{round(endurance_fit.get_predicted_watts(3_600))}", "watts"],
            ["", "", ""],
            ["sprint curve is recommended", f"{sprint_fit.is_recommended}", ""],
            ["cp curve is recommended", f"{cp_w_prime_fit.is_recommended}", ""],
            ["endurance curve is recommended", f"{endurance_fit.is_recommended}", ""],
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

    all_zwift_ids = list(dict.fromkeys([*zwift_ids_of_riders_to_model, zwift_id_of_rider_to_plot_individually]))

    validate_that_riders_are_on_team_in_repository(all_zwift_ids, team_name)
    rider_names_by_zwift_id = {
        zwift_id: get_rider_nick_name_from_zwift_id(team_name, zwift_id) for zwift_id in all_zwift_ids
    }
    zwiftpower_90_day_best_watts_by_zwift_id = load_zwiftpower_90_day_best_watts_for_team(team_name)
    validate_that_riders_have_zwiftpower_90_day_best_watts(all_zwift_ids, zwiftpower_90_day_best_watts_by_zwift_id)

    dict_of_data_bundles_to_plot_by_zwift_id: dict[str, BundleOfDatasetsToPlot] = {}

    for zwift_id in all_zwift_ids:
        zwiftpower_90_day_best_watts_item = zwiftpower_90_day_best_watts_by_zwift_id[zwift_id]
        bundle_of_fitted_curves = compute_bundle_of_fitted_curves(zwift_id, zwiftpower_90_day_best_watts_item)
        if bundle_of_fitted_curves is None:
            raise AlertMessageError(
                f"Rider {rider_names_by_zwift_id[zwift_id]} ({zwift_id}) has too little data, "
                "or data that could not be fitted, for curve fitting."
            )
        print(f"\nModeling completed for rider {rider_names_by_zwift_id[zwift_id]} ({zwift_id}).")
        print_summary_of_three_fitted_curves(bundle_of_fitted_curves)
        bundle_to_plot = make_bundle_of_datasets_to_plot(
            zwift_id, rider_names_by_zwift_id[zwift_id], bundle_of_fitted_curves, zwiftpower_90_day_best_watts_item
        )
        dict_of_data_bundles_to_plot_by_zwift_id[zwift_id] = bundle_to_plot

    # plot a single rider
    bundle_to_plot = dict_of_data_bundles_to_plot_by_zwift_id[zwift_id_of_rider_to_plot_individually]

    _plot_chart_for_single_rider(
        bundle_to_plot,
        CurveSamplingEnum.EVENLY_SPACED,
        CurveXRangeEnum.EACH_CURVE_WITHIN_ITS_OWN_ZONE,
    )
    _plot_chart_for_single_rider(
        bundle_to_plot,
        CurveSamplingEnum.EVENLY_SPACED,
        CurveXRangeEnum.ONE_SHARED_RANGE_FOR_ALL_CURVES,
    )
    _plot_chart_for_single_rider(
        bundle_to_plot,
        CurveSamplingEnum.EVENLY_SPACED,
        CurveXRangeEnum.EACH_CURVE_WITHIN_ITS_OWN_ZONE,
        must_plot_composite_curve_only=True,
    )

    # plot multiple riders on shared charts for side-by-side visual comparison
    _plot_comparative_charts_for_list_of_riders(
        {
            rider_names_by_zwift_id[zwift_id]: dict_of_data_bundles_to_plot_by_zwift_id[zwift_id]
            for zwift_id in zwift_ids_of_riders_to_model
        }
    )


# main runner
if __name__ == "__main__":
    setup_json_logging(DIRPATH_LOGGING)
    logger = logging.getLogger()

    try:
        # Catalog of selectable riders and their Zwift IDs for modeling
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
        _zwift_ids_of_riders_to_compare: list[str] = [
            henry_llamas_iv,
            josh_neil,
            dayton_danielson,
            # brent_huser,
            curtis_repen,
            # david_evanetich,
            # kent_johnson,
            # bill_henson,
            # mark_b,
            # tony_chang,
            deesh_bhattal,
            # john_hughes,
        ]
        _zwift_id_of_rider_to_plot_individually: str = curtis_repen
        start_time = time.time()
        main(_team_name, _zwift_ids_of_riders_to_compare, _zwift_id_of_rider_to_plot_individually)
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
