"""
- Plots the fitted FTP and TTT-pull curves of several riders on one shared
  chart for side-by-side comparison.
"""

import logging
import time
from pathlib import Path

import matplotlib.pyplot as plt

from jgh_curve_fitting import do_curve_fit_with_algebraic_power_law_model, do_curve_fit_with_critical_power_model
from jgh_exceptions import AlertMessageError
from jgh_formatting import get_current_utc_iso8601_timestamp
from jgh_logging import log_event, setup_json_logging
from jgh_path_helpers import throw_if_any_dirpath_invalid_or_not_exists, throw_if_any_filename_invalid
from matplot_utilities import set_x_axis_seconds_in_minute_ticks, set_y_axis_units_ticks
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


def plot_curve_fit_chart_for_an_individual(
    zwiftID: str, rider_name: str, rider_flattened_watts_graph: ZwiftPowerFlattened90dayWattsItem
) -> None:
    """
    Fit and plot the power curves for a single rider.

    Fits three models to the rider's flattened ZwiftPower 90-day data:
    critical power and W' (anaerobic zone), the TTT-pull decay curve, and
    the one-hour (FTP) decay curve. The fitted coefficients and exponents
    are stored in a RiderComputeItem, and the proxy pull and one-hour
    wattages are printed. A matplotlib chart then shows the raw data points
    for the three zones with the fitted pull and one-hour curves
    overlaid. The chart is shown in a blocking window.

    Args:
        zwiftID: The rider's Zwift ID.
        rider_name: Rider's display name, used as the chart title.
        rider_flattened_watts_graph: The rider's flattened 90-day best watts data.
    """
    # model one hour power
    x_y_ordinates_for_one_hour = rider_flattened_watts_graph.export_x_y_ordinates_for_one_hour_zone_modelling()
    coefficient_one_hour, exponent_one_hour, _, _, answer_one_hour = do_curve_fit_with_algebraic_power_law_model(
        x_y_ordinates_for_one_hour
    )

    # model TTT pull power curve
    x_y_ordinates_for_pulling = rider_flattened_watts_graph.export_x_y_ordinates_for_pull_zone_modelling()
    coefficient_pull, exponent_pull, _, _, answer_pull = do_curve_fit_with_algebraic_power_law_model(
        x_y_ordinates_for_pulling
    )

    # model sprint power curve with the critical power model
    x_y_ordinates_for_cp_w_prime = rider_flattened_watts_graph.export_x_y_ordinates_for_cp_w_prime_modelling()
    critical_power_sprint, work_capacity_sprint, _, _, answer_cp = do_curve_fit_with_critical_power_model(
        x_y_ordinates_for_cp_w_prime
    )

    print("\nModelling completed. Thank you.\n")

    # instantiate rider item with modelled curve-fit data
    rider_1 = RiderComputeItem(
        zwift_id=zwiftID,
        name=rider_name,
        jgh_60_min_curve_coefficient=coefficient_one_hour,
        jgh_60_min_curve_exponent=exponent_one_hour,
        jgh_TTT_pull_curve_coefficient=coefficient_pull,
        jgh_TTT_pull_curve_exponent=exponent_pull,
        jgh_sprint_curve_critical_power_parameter=critical_power_sprint,
        jgh_sprint_curve_work_capacity_parameter=work_capacity_sprint,
        jgh_when_curves_fitted=get_current_utc_iso8601_timestamp(),
    )

    # log pretty summaries

    summary_one_hour = f"Fitted one hour power = {round(rider_1.get_1_hour_curvefit_watts())}W"

    summary_pull = f"Fitted TTT pull power (30-60-120-240 seconds) = {round(rider_1.get_proxy_30sec_pull_watts())} - {round(rider_1.get_proxy_1_minute_pull_watts())} - {round(rider_1.get_proxy_2_minute_pull_watts())} - {round(rider_1.get_proxy_4_minute_pull_watts())}W"

    summary_sprint = f"Fitted sprint power (15 seconds) = {round(rider_1.get_n_second_curvefit_y_ordinate_watts(15))}W"

    summary_cp = f"Fitted critical power parameter (cp) = {round(rider_1.jgh_sprint_curve_critical_power_parameter)}W"

    summary_w_prime = (
        f"Fitted work capacity parameter (w') = {round(rider_1.jgh_sprint_curve_work_capacity_parameter)}J"
    )

    print(f"\n{summary_one_hour}")
    print(f"{summary_pull}")
    print(f"{summary_sprint}")
    print(f"{summary_cp}")
    print(f"{summary_w_prime}")

    # Plot answers

    xdata_one_hour = list(x_y_ordinates_for_one_hour.keys())
    ydata_one_hour = list(x_y_ordinates_for_one_hour.values())
    ydata_pred_one_hour = [value[1] for value in answer_one_hour.values()]

    xdata_pull = list(x_y_ordinates_for_pulling.keys())
    ydata_pull = list(x_y_ordinates_for_pulling.values())
    ydata_pred_pull = [value[1] for value in answer_pull.values()]

    xdata_cp = list(x_y_ordinates_for_cp_w_prime.keys())
    ydata_cp = list(x_y_ordinates_for_cp_w_prime.values())
    ydata_pred_cp = [value[1] for value in answer_cp.values()]

    # plot scatter chart of raw data
    plt.figure(figsize=(10, 6))
    plt.scatter(xdata_one_hour, ydata_one_hour, color="black", label="one hour power curve fit")
    plt.scatter(xdata_pull, ydata_pull, color="orange", label="TTT pull power curve fit")
    plt.scatter(xdata_cp, ydata_cp, color="red", label="sprint power curve fit")

    # plot fitted curves
    plt.plot(xdata_one_hour, ydata_pred_one_hour, color="black", label=summary_one_hour)
    plt.plot(xdata_pull, ydata_pred_pull, color="orange", label=summary_pull)
    plt.plot(xdata_cp, ydata_pred_cp, color="red", label=f"{summary_sprint}")

    plt.xlabel("Duration (minutes)")
    plt.ylabel(f"ZwiftPower {ZWIFTPOWER_GRAPH_90_OR_30_DAY_WINDOW}-best graph (Watts)")

    plt.title(f"{rider_name}")

    # Set the x-axis and y-axis limits
    max_x = max(*xdata_cp, *xdata_pull, *xdata_one_hour)
    max_y = max(*ydata_cp, *ydata_pull, *ydata_one_hour)
    lim_x = max_x * 1.05
    lim_y = max_y * 1.05

    plt.xlim(0, lim_x)
    plt.ylim(0, lim_y)
    ax = plt.gca()  # Get the current axes
    set_x_axis_seconds_in_minute_ticks(ax, int(max_x))  # Set x-axis ticks
    set_y_axis_units_ticks(ax, int(max_y))  # Set y-axis ticks

    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.show()


def plot_comparative_chart_of_curve_fits_for_list_of_riders(
    list_of_zwift_IDs: list[str],
    list_of_rider_names: list[str],
    list_of_flattened_watts_graphs: list[ZwiftPowerFlattened90dayWattsItem],
) -> None:
    """
    Plots fitted FTP and TTT pull power curves for multiple riders on the same
    chart for side-by-side visual comparison. One colour per rider. Raw scatter
    data is omitted to keep the chart readable.
    """
    # Use a colour cycle so each rider gets a distinct colour (by default, matplotlib uses a cycle of 10 colours))
    colour_cycle = plt.rcParams["axes.prop_cycle"].by_key()["color"]

    _, ax = plt.subplots(figsize=(12, 7))

    all_x: list[float] = []
    all_y: list[float] = []

    for idx, (zwift_id, rider_name, flattened_watts_graph) in enumerate(
        zip(list_of_zwift_IDs, list_of_rider_names, list_of_flattened_watts_graphs, strict=False)
    ):
        colour = colour_cycle[idx % len(colour_cycle)]

        # --- fit curves ---
        x_y_cp = flattened_watts_graph.export_x_y_ordinates_for_cp_w_prime_modelling()
        x_y_pull = flattened_watts_graph.export_x_y_ordinates_for_pull_zone_modelling()
        x_y_ftp = flattened_watts_graph.export_x_y_ordinates_for_one_hour_zone_modelling()

        _, _, _, _, _ = do_curve_fit_with_critical_power_model(x_y_cp)
        coefficient_pull, exponent_pull, _, _, answer_pull = do_curve_fit_with_algebraic_power_law_model(x_y_pull)
        coefficient_ftp, exponent_ftp, _, _, answer_ftp = do_curve_fit_with_algebraic_power_law_model(x_y_ftp)

        # --- build a RiderComputeItem just for the summary labels ---
        rider_item = RiderComputeItem(
            zwift_id=zwift_id,
            name=rider_name,
            jgh_TTT_pull_curve_coefficient=coefficient_pull,
            jgh_TTT_pull_curve_exponent=exponent_pull,
            jgh_60_min_curve_coefficient=coefficient_ftp,
            jgh_60_min_curve_exponent=exponent_ftp,
            jgh_when_curves_fitted=get_current_utc_iso8601_timestamp(),
        )

        summary_ftp = f"{rider_name} | 1 hr = {round(rider_item.get_1_hour_curvefit_watts())} W"
        summary_pull = (
            f"{rider_name} | pull 30-60-120-240 s = "
            f"{round(rider_item.get_proxy_30sec_pull_watts())} - "
            f"{round(rider_item.get_proxy_1_minute_pull_watts())} - "
            f"{round(rider_item.get_proxy_2_minute_pull_watts())} - "
            f"{round(rider_item.get_proxy_4_minute_pull_watts())} W"
        )

        # --- extract predicted y-values ---
        xdata_pull = list(x_y_pull.keys())
        xdata_ftp = list(x_y_ftp.keys())

        ydata_pred_pull = [v[1] for v in answer_pull.values()]
        ydata_pred_ftp = [v[1] for v in answer_ftp.values()]

        # --- plot fitted curves only (solid = FTP, dashed = pull) ---
        ax.plot(xdata_ftp, ydata_pred_ftp, color=colour, linestyle="-", linewidth=2, label=summary_ftp)
        ax.plot(xdata_pull, ydata_pred_pull, color=colour, linestyle="--", linewidth=1.5, label=summary_pull)

        # track overall axis extents
        all_x.extend(xdata_pull + xdata_ftp)
        all_y.extend(ydata_pred_pull + ydata_pred_ftp)

    # --- axes, labels, legend ---
    # max_x = max([0, 420])
    max_x = max(all_x)
    max_y = max(all_y)
    ax.set_xlim(0, max_x * 1.05)
    ax.set_ylim(0, max_y * 1.05)

    set_x_axis_seconds_in_minute_ticks(ax, int(max_x))
    set_y_axis_units_ticks(ax, int(max_y))

    ax.set_xlabel("Duration (minutes)")
    ax.set_ylabel(f"ZwiftPower {ZWIFTPOWER_GRAPH_90_OR_30_DAY_WINDOW}-best graph (Watts)")
    ax.set_title("Comparative Curve Fits")
    plt.grid(True, alpha=0.3)
    ax.legend(fontsize=8, loc="upper right")

    plt.tight_layout()
    plt.show()


def main(team_name: str, zwiftIDs_of_riders_to_model: list[str], zwiftID_of_rider_to_plot_individually: str) -> None:
    """
    Run the whole workflow: validate, load, then plot.

    Validates the directories and filenames, then checks that the riders are
    on the team. It loads the team's 90-day best graphs and plots a detailed
    curve-fit chart for one rider. It then plots a comparative chart of the
    fitted curves for all of the riders to model.

    Args:
        team_name: Name of the team in RepositoryOfTeamRosters.
        zwiftIDs_of_riders_to_model: Zwift IDs of riders for the comparative chart.
        zwiftID_of_rider_to_plot_individually: Zwift ID of the rider for the
            detailed individual chart. This rider must also be on the team and
            have loaded data.

    Raises:
        Exception: If any rider is missing from the roster or the loaded data,
            or if a required path or filename is invalid.
    """
    validate_dirpaths_and_filenames()
    validate_that_riders_are_on_team_in_repository(zwiftIDs_of_riders_to_model, team_name)
    dict_of_90day_best_graphs_for_team_watts = load_dict_of_90day_best_graphs_for_team_watts(team_name)
    validate_that_riders_are_in_dict_of_90day_best_graphs_for_team_watts(
        zwiftIDs_of_riders_to_model, dict_of_90day_best_graphs_for_team_watts
    )

    # model a single rider
    flattened_watts_rider_1 = dict_of_90day_best_graphs_for_team_watts[zwiftID_of_rider_to_plot_individually]
    nick_name_rider_1 = get_rider_nick_name_from_zwiftID(team_name, zwiftID_of_rider_to_plot_individually)
    plot_curve_fit_chart_for_an_individual(
        zwiftID_of_rider_to_plot_individually, nick_name_rider_1, flattened_watts_rider_1
    )

    # model multiple riders on a shared chart for side-by-side visual comparison
    nick_names_of_riders_to_model = [
        get_rider_nick_name_from_zwiftID(team_name, zwiftID) for zwiftID in zwiftIDs_of_riders_to_model
    ]
    flattened_rider_watts_of_riders_to_model = [
        dict_of_90day_best_graphs_for_team_watts[zwiftID] for zwiftID in zwiftIDs_of_riders_to_model
    ]
    plot_comparative_chart_of_curve_fits_for_list_of_riders(
        zwiftIDs_of_riders_to_model, nick_names_of_riders_to_model, flattened_rider_watts_of_riders_to_model
    )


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
        # _zwiftIDs_of_riders_to_model: list[str] = [henry_llamas_iv, brent_huser,  deesh_bhattal, dayton_danielson, ]
        _zwiftIDs_of_riders_to_model: list[str] = [
            # brent_huser,
            # josh_neil,
            # curtis_repen,
            # david_evanetich,
            john_hughes,
            # bill_henson,
            kent_johnson,
            mark_b,
            # henry_llamas_iv
        ]
        # _zwiftIDs_of_riders_to_model: list[str] = [curtis_repen, brent_huser, john_hughes, henry_llamas_iv, david_evanetich,deesh_bhattal, josh_neil, dayton_danielson, ]
        _zwiftID_of_rider_to_plot_individually: str = _zwiftIDs_of_riders_to_model[
            0
        ]  # the index of our desired rider for this example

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
