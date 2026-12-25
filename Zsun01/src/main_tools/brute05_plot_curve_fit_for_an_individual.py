"""
- Plots the fitted curves of one rider on individual charts, and of several riders
  on shared comparative charts: exponential fatigue, one-hour and cp-w', and combined.
"""

import logging
import time

import matplotlib.pyplot as plt

from handy_helpers import (
    CurveColorEnum,
    DesiredAppearanceOfChartEnum,
    DrawableCurveItem,
    RiderCurveFitItem,
    do_fitting_of_sprint_cp_and_endurance_curves_from_sample_coordinates,
    get_rider_nick_name_from_zwiftID,
    load_dict_of_90day_best_graphs_for_team_watts,
    plot_chart_of_line_curves_for_multiple_riders,
    validate_dirpaths_and_filenames,
    validate_that_riders_are_in_dict_of_90day_best_graphs_for_team_watts,
    validate_that_riders_are_on_team_in_repository,
)
from jgh_exceptions import AlertMessageError
from jgh_logging import log_event, setup_json_logging
from matplot_utilities import set_x_axis_seconds_in_minute_ticks, set_y_axis_units_ticks
from storage_config import (
    DIRPATH_LOGGING,
)
from zwiftpower_flattened_90_day_watts_item import (
    ZWIFTPOWER_GRAPH_90_OR_30_DAY_WINDOW,
)


def plot_and_show_chart_for_single_rider(
    fitted_curves_item: RiderCurveFitItem,
    curves_to_plot: list[DrawableCurveItem],
) -> None:
    """
    Plot fitted power curves for a single rider over the raw zone data.

    Shows a matplotlib chart of the raw data points for the three zones, with
    the given curves overlaid. The axes are scaled to the raw data, so a curve
    that rises above it, such as the steep short-duration end of a full-range
    curve, runs off the top of the chart. The chart is shown in a blocking window.

    Args:
        fitted_curves_item: The rider's fit and raw data. The rider's name is used as the chart title.
        curves_to_plot: The curves to overlay, made by the make_.. methods of fitted_curves_item.
    """
    x_ordinates_sprint = list(fitted_curves_item.x_y_coords_sprint.keys())
    y_ordinates_sprint = list(fitted_curves_item.x_y_coords_sprint.values())
    x_ordinates_cp_w_prime = list(fitted_curves_item.x_y_coords_cp_w_prime.keys())
    y_ordinates_cp_w_prime = list(fitted_curves_item.x_y_coords_cp_w_prime.values())
    x_ordinates_endurance = list(fitted_curves_item.x_y_coords_endurance.keys())
    y_ordinates_endurance = list(fitted_curves_item.x_y_coords_endurance.values())

    x_ordinates_ttt_proxies = [30, 60, 120, 240]
    y_ordinates_ttt_proxies = [
        fitted_curves_item.rider.get_proxy_30sec_pull_watts(),
        fitted_curves_item.rider.get_proxy_1_minute_pull_watts(),
        fitted_curves_item.rider.get_proxy_2_minute_pull_watts(),
        fitted_curves_item.rider.get_proxy_4_minute_pull_watts(),
    ]

    max_x = max(*x_ordinates_sprint, *x_ordinates_cp_w_prime, *x_ordinates_endurance, *x_ordinates_ttt_proxies)
    max_y = max(*y_ordinates_sprint, *y_ordinates_cp_w_prime, *y_ordinates_endurance, *y_ordinates_ttt_proxies)

    plt.figure(figsize=(10, 6))

    plt.scatter(
        x_ordinates_sprint,
        y_ordinates_sprint,
        color=CurveColorEnum.SPRINT.value,
        label="anaerobic sprint coordinates (exponential decay formula)",
    )
    plt.scatter(
        x_ordinates_cp_w_prime,
        y_ordinates_cp_w_prime,
        color=CurveColorEnum.CP_WPRIME.value,
        label="VO2max coordinates (cp_w' formula)",
    )
    plt.scatter(
        x_ordinates_endurance,
        y_ordinates_endurance,
        color=CurveColorEnum.ENDURANCE.value,
        label="Pseudo-ftp coordinates (decay formula)",
    )
    plt.scatter(
        x_ordinates_ttt_proxies,
        y_ordinates_ttt_proxies,
        color=CurveColorEnum.TTT_PULL_PROXY_DOTS.value,
        label="TTT-pull coordinates",
    )

    for curve in curves_to_plot:
        plt.plot(curve.x_ordinates, curve.y_ordinates, color=curve.colour.value, label=curve.label)

    plt.xlabel("Duration (minutes)")
    plt.ylabel(f"ZwiftPower {ZWIFTPOWER_GRAPH_90_OR_30_DAY_WINDOW}-best graph (Watts)")
    plt.title(fitted_curves_item.rider.name)

    plt.xlim(0, max_x * 1.05)
    plt.ylim(0, max_y * 1.05)
    ax = plt.gca()
    set_x_axis_seconds_in_minute_ticks(ax, int(max_x))
    set_y_axis_units_ticks(ax, int(max_y))

    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.show()


def plot_comparative_charts_for_list_of_riders(
    dict_of_fitted_riders: dict[str, RiderCurveFitItem],
) -> None:
    """
    Plot three charts, each comparing the specified curves for the several riders: 1) the exponential fatigue curve,
    2) the fatigue and cp-w' curves, and 3) the synthesized combined curve.
    """
    # following commented-out code is for the first two charts. I only show the combined chart because it is
    # the most useful. The other two charts are available if needed.
    # zone_curves_by_rider_name = {
    #     rider_name: curve_fit.make_three_zone_curves(DesiredAppearanceOfChartEnum.SMOOTH)
    #     for rider_name, curve_fit in dict_of_fitted_riders.items()
    # }
    # plot_chart_of_line_curves_for_multiple_riders(
    #     "Comparatives: exponential fatigue formula (sprint)",
    #     {
    #         rider_name: [curve for curve in drawable_curves if curve.curveModelEnum == CurveModelEnum.ENDURANCE]
    #         for rider_name, drawable_curves in zone_curves_by_rider_name.items()
    #     },
    #     must_show_x_axis_in_seconds=True,
    # )
    # plot_chart_of_line_curves_for_multiple_riders(
    #     "Comparatives: decay formula (endurance) and cp-w' formula (critical power)",
    #     {
    #         rider_name: [
    #             curve for curve in drawable_curves if curve.curveModelEnum in (CurveModelEnum.SPRINT, CurveModelEnum.CP_WPRIME)
    #         ]
    #         for rider_name, drawable_curves in zone_curves_by_rider_name.items()
    #     },
    # )
    plot_chart_of_line_curves_for_multiple_riders(
        "Comparatives: final three formulae stitched together (sprint, cp-w', endurance)",
        {rider_name: fit_result.make_composite_curve() for rider_name, fit_result in dict_of_fitted_riders.items()},
    )


def main(team_name: str, zwiftIDs_of_riders_to_model: list[str], zwiftID_of_rider_to_plot_individually: str) -> None:
    """
    Run the whole workflow: validate, load, then plot.

    Validates the directories and filenames, then checks that the riders (the
    riders to model and the individual rider) are on the team. It loads the
    team's 90-day best graphs, checks that every one of those riders has data,
    and fits each rider once. It plots three detailed curve-fit charts for the
    individual rider, then three comparative charts for all of the riders to
    model: exponential fatigue, one-hour and cp-w', and combined.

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

    validate_dirpaths_and_filenames()

    all_zwiftIDs = list(dict.fromkeys([*zwiftIDs_of_riders_to_model, zwiftID_of_rider_to_plot_individually]))
    nick_names_by_zwiftID = {zwiftID: get_rider_nick_name_from_zwiftID(team_name, zwiftID) for zwiftID in all_zwiftIDs}

    validate_that_riders_are_on_team_in_repository(all_zwiftIDs, team_name)
    dict_of_90day_best_graphs_for_team_watts = load_dict_of_90day_best_graphs_for_team_watts(team_name)
    validate_that_riders_are_in_dict_of_90day_best_graphs_for_team_watts(
        all_zwiftIDs, dict_of_90day_best_graphs_for_team_watts
    )

    # fit each rider once
    fit_results_by_zwiftID = {
        zwiftID: do_fitting_of_sprint_cp_and_endurance_curves_from_sample_coordinates(
            zwiftID, nick_names_by_zwiftID[zwiftID], dict_of_90day_best_graphs_for_team_watts[zwiftID]
        )
        for zwiftID in all_zwiftIDs
    }

    # plot a single rider
    rider_curve_fit_item = fit_results_by_zwiftID[zwiftID_of_rider_to_plot_individually]
    plot_and_show_chart_for_single_rider(
        rider_curve_fit_item,
        rider_curve_fit_item.make_three_zone_curves(DesiredAppearanceOfChartEnum.FULL_RANGE),
    )
    plot_and_show_chart_for_single_rider(
        rider_curve_fit_item,
        rider_curve_fit_item.make_composite_curve(),
    )

    # plot multiple riders on shared charts for side-by-side visual comparison
    plot_comparative_charts_for_list_of_riders(
        {nick_names_by_zwiftID[zwiftID]: fit_results_by_zwiftID[zwiftID] for zwiftID in zwiftIDs_of_riders_to_model}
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
