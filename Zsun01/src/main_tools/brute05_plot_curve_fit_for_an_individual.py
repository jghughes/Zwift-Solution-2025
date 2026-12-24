"""
- Plots the fitted curves of one rider on individual charts, and of several riders
  on shared comparative charts: exponential fatigue, one-hour and cp-w', and combined.
"""

import logging
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from numpy.typing import NDArray

from constants import CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD, SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD
from jgh_exceptions import AlertMessageError
from jgh_logging import log_event, setup_json_logging
from jgh_path_helpers import throw_if_any_dirpath_invalid_or_not_exists, throw_if_any_filename_invalid
from matplot_utilities import set_x_axis_seconds_in_minute_ticks, set_x_axis_units_ticks, set_y_axis_units_ticks
from power_curve_fitting import do_composite_curve_fit
from power_curve_formulae import cp_wprime_formula, endurance_formula, sprint_formula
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


class ChartColorEnum(Enum):
    COMPOSITE = "black"
    SPRINT = "red"
    CP_WPRIME = "orange"
    ENDURANCE = "grey"
    TTT_PULL_PROXY_DOTS = "blue"


class CurveKeyEnum(Enum):
    COMPOSITE = "composite"
    SPRINT = "sprint"
    CP_WPRIME = "cp_w_prime"
    ENDURANCE = "endurance"


class DesiredAppearanceOfChartEnum(Enum):
    RAW_POINTS = "raw_points"  # each curve at the raw x values of the zone it was fitted to
    SMOOTH = "smooth"  # each curve smooth, only across the x range of its own zone
    FULL_RANGE = "full_range"  # all three curves smooth, across one shared x range


@dataclass(frozen=True)
class ThreeFittedCurvesItem:
    rider: RiderComputeItem
    x_y_coords_sprint: dict[int, float]
    x_y_coords_cp_w_prime: dict[int, float]
    x_y_coords_endurance: dict[int, float]
    blurb_sprint: str
    blurb_cp_w_prime: str
    blurb_endurance: str
    blurb_tt_pull_scatterplot: str


@dataclass(frozen=True)
class CurveSpecificationsItem:
    key: CurveKeyEnum  # which model: sprint, cp_w_prime, endurance, composite
    label: str
    colour: ChartColorEnum
    x_ordinates: NDArray[np.float64]
    y_ordinates: NDArray[np.float64]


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
            raise AlertMessageError(
                f"You made a boo-boo. Rider {rider_ID} is not on team '{team_name}'. Team members: {list(team_member_IDs)}"
            )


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
            raise Exception(
                f"Oh oh! No {ZWIFTPOWER_GRAPH_90_OR_30_DAY_WINDOW}-day best power graph was loaded for rider {rider_ID}."
            )


def get_rider_nick_name_from_zwiftID(team_name: str, zwiftID: str) -> str:
    nick_name = RepositoryOfTeamRosters.get_rider_nick_name(team_name, zwiftID)
    return nick_name


def do_fitting_of_three_curves_from_sample_coordinates(
    zwiftID: str, nick_name: str, rider_flattened_watts_graph: ZwiftPowerFlattened90dayWattsItem
) -> ThreeFittedCurvesItem:
    """Fit the three curves for a rider once, and gather the raw coordinates and summaries for plotting."""
    curve_fitting_result = do_composite_curve_fit(zwiftID, rider_flattened_watts_graph)
    if curve_fitting_result is None:
        raise AlertMessageError(
            f"Rider {nick_name} ({zwiftID}) has too little data, or data that could not be fitted, for curve fitting."
        )
    sprint_fit = curve_fitting_result.fitted_sprint_curve
    cp_w_prime_fit = curve_fitting_result.fitted_cp_w_prime_curve
    endurance_fit = curve_fitting_result.fitted_endurance_curve

    # the raw data the curves were fitted to, for plotting
    x_y_coords_sprint = rider_flattened_watts_graph.export_x_y_ordinates_for_sprint_modelling()
    x_y_coords_cp_w_prime = rider_flattened_watts_graph.export_x_y_ordinates_for_cp_w_prime_modelling()
    x_y_coords_endurance = rider_flattened_watts_graph.export_x_y_ordinates_for_endurance_modelling()

    print(f"\nModelling completed for rider {nick_name} ({zwiftID}).")

    # print sprint curve metics
    print(f"\n - sprint_curve_p_max_watts = {round(sprint_fit.p_max_watts)} watts")
    print(f" - sprint_curve_p_vo2max_watts = {round(sprint_fit.p_vo2max_watts)} watts")
    print(f" - sprint_curve_tau_seconds = {round(sprint_fit.tau_seconds)} seconds")
    print(
        f" - sprint_curve_rmse_percent_of_p_15_seconds_watts = {round(sprint_fit.rmse_percent_of_p_15_seconds_watts)}% of P(15) watts"
    )
    print(f" - sprint P(15) = {round(sprint_fit.n_second_watts(15))} watts")
    print(
        f" - sprint (handover) to cp at P({round(SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD, 1)}) = {round(sprint_fit.n_second_watts(SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD))} watts"
    )
    print(
        f"\n - cp (takeover) from sprint at P({round(SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD, 1)}) = {round(cp_w_prime_fit.n_second_watts(SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD))} watts"
    )
    print(f" - cp_w_prime_curve_cp_watts = {round(cp_w_prime_fit.critical_power_watts)} watts")
    print(f" - cp_w_prime_curve_w_joules = {round(cp_w_prime_fit.work_capacity_joules)} joules")
    print(
        f" - cp_w_prime_curve_rmse_percent_of_p_5_minute_watts = {round(cp_w_prime_fit.rmse_percent_of_p_5_minute_watts)}% of P(5 min) watts"
    )
    print(f" - cp_w_prime_P(10) = {round(cp_w_prime_fit.n_second_watts(10))} watts")
    print(
        f" - cp (handover) to endurance at P({CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD}) = {round(cp_w_prime_fit.n_second_watts(CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD))} watts"
    )
    print(
        f"\n - endurance (takeover) from cp at P({CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD}) = {round(endurance_fit.n_second_watts(CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD))} watts"
    )
    print(f" - endurance_curve_coefficient = {round(endurance_fit.coefficient)} watts at intersetion with Y-axis")
    print(f" - endurance_curve_exponent = {round(endurance_fit.exponent, 4)} dimensionless")
    print(
        f" - endurance_rmse_percent_of_40_minute_power = {round(endurance_fit.rmse_percent_of_40_minute_power)}% of 40 minute watts"
    )
    print(f" - endurance_one_hour_power= {round(endurance_fit.n_second_watts(3_600))} watts")

    print(f"\n - sprint_curve_is_recommended={sprint_fit.isRecommended} ")
    print(f" - cp_w_prime_curve_is_recommended={cp_w_prime_fit.isRecommended} ")
    print(f" - endurance_curve_is_recommended={endurance_fit.isRecommended} ")

    riderComputeItem = RiderComputeItem(
        zwift_id=zwiftID,
        name=nick_name,
        jgh_sprint_curve_p_max_watts=sprint_fit.p_max_watts,
        jgh_sprint_curve_p_vo2max_watts=sprint_fit.p_vo2max_watts,
        jgh_sprint_curve_tau_seconds=sprint_fit.tau_seconds,
        jgh_cp_w_prime_curve_cp_watts=cp_w_prime_fit.critical_power_watts,
        jgh_cp_w_prime_curve_w_joules=cp_w_prime_fit.work_capacity_joules,
        jgh_endurance_curve_coefficient=endurance_fit.coefficient,
        jgh_endurance_curve_exponent=endurance_fit.exponent,
        jgh_endurance_curve_fit_r_squared=endurance_fit.r2,
        sprint_curve_is_recommended=sprint_fit.isRecommended,
        cp_w_prime_curve_is_recommended=cp_w_prime_fit.isRecommended,
        endurance_curve_is_recommended=endurance_fit.isRecommended,
        when_curves_fitted=curve_fitting_result.when_curves_fitted,
    )

    blurb_sprint = f"sprint: {round(riderComputeItem.get_n_second_curvefit_watts(10))}w (10s)"
    blurb_cp_w_prime = (
        f"critical (cp): {round(riderComputeItem.jgh_cp_w_prime_curve_cp_watts)}w, "
        f"work capacity: {round(riderComputeItem.jgh_cp_w_prime_curve_w_joules)} joules (w')"
    )
    blurb_endurance = f"one hour power: {round(riderComputeItem.get_1_hour_curvefit_watts())}w"
    blurb_tt_pull_scatterplot = (
        f"TTT pull: {round(riderComputeItem.get_proxy_30sec_pull_watts())} - "
        f"{round(riderComputeItem.get_proxy_1_minute_pull_watts())} - {round(riderComputeItem.get_proxy_2_minute_pull_watts())} - "
        f"{round(riderComputeItem.get_proxy_4_minute_pull_watts())}w (30-60-120-240 seconds)"
    )

    return ThreeFittedCurvesItem(
        rider=riderComputeItem,
        x_y_coords_sprint=x_y_coords_sprint,
        x_y_coords_cp_w_prime=x_y_coords_cp_w_prime,
        x_y_coords_endurance=x_y_coords_endurance,
        blurb_sprint=blurb_sprint,
        blurb_cp_w_prime=blurb_cp_w_prime,
        blurb_endurance=blurb_endurance,
        blurb_tt_pull_scatterplot=blurb_tt_pull_scatterplot,
    )


def make_specifications_for_the_three_fitted_curves(
    fit_result: ThreeFittedCurvesItem,
    sampling_enum: DesiredAppearanceOfChartEnum,
    x_ordinate_min: float | None = None,
    x_ordinate_max: float | None = None,
) -> list[CurveSpecificationsItem]:
    """
    Evaluate the three fitted curves according to sampling_enum.

    x_ordinate_min and x_ordinate_max default to the extent of the raw data (x_ordinate_min is never
    below 1 second). For RAW_POINTS and SMOOTH they clip each curve to its own zone; a curve left
    with no x values is omitted. For FULL_RANGE they set the shared x range directly, and may
    extend beyond the raw data.
    """

    def _make_list_of_multiple_curve_specifications(
        fit_result: ThreeFittedCurvesItem,
        x_ordinates_sprint: NDArray[np.float64],
        x_ordinates_cp_w_prime: NDArray[np.float64],
        x_ordinates_endurance: NDArray[np.float64],
    ) -> list[CurveSpecificationsItem]:
        rider = fit_result.rider
        answer = [
            CurveSpecificationsItem(
                key=CurveKeyEnum.SPRINT,
                label=fit_result.blurb_sprint,
                colour=ChartColorEnum.SPRINT,
                x_ordinates=x_ordinates_sprint,
                y_ordinates=sprint_formula(
                    x_ordinates_sprint,
                    rider.jgh_sprint_curve_p_max_watts,
                    rider.jgh_sprint_curve_p_vo2max_watts,
                    rider.jgh_sprint_curve_tau_seconds,
                ),
            ),
            CurveSpecificationsItem(
                key=CurveKeyEnum.CP_WPRIME,
                label=fit_result.blurb_cp_w_prime,
                colour=ChartColorEnum.CP_WPRIME,
                x_ordinates=x_ordinates_cp_w_prime,
                y_ordinates=cp_wprime_formula(
                    x_ordinates_cp_w_prime,
                    rider.jgh_cp_w_prime_curve_cp_watts,
                    rider.jgh_cp_w_prime_curve_w_joules,
                ),
            ),
            CurveSpecificationsItem(
                key=CurveKeyEnum.ENDURANCE,
                label=fit_result.blurb_endurance,
                colour=ChartColorEnum.ENDURANCE,
                x_ordinates=x_ordinates_endurance,
                y_ordinates=endurance_formula(
                    x_ordinates_endurance, rider.jgh_endurance_curve_coefficient, rider.jgh_endurance_curve_exponent
                ),
            ),
        ]
        return answer

    zone_coords = [
        fit_result.x_y_coords_sprint,
        fit_result.x_y_coords_cp_w_prime,
        fit_result.x_y_coords_endurance,
    ]
    all_x = [x for coords in zone_coords for x in coords]
    lo = max(1.0, min(all_x) if x_ordinate_min is None else x_ordinate_min)
    hi = max(all_x) if x_ordinate_max is None else x_ordinate_max
    if lo >= hi:
        raise ValueError(f"x range is empty: x_ordinate_min {lo} must be less than x_ordinate_max {hi}.")

    def x_for(coords: dict[int, float]) -> NDArray[np.float64]:
        match sampling_enum:
            case DesiredAppearanceOfChartEnum.FULL_RANGE:
                return np.linspace(lo, hi, 500)
            case DesiredAppearanceOfChartEnum.SMOOTH:
                zone_lo, zone_hi = max(lo, min(coords)), min(hi, max(coords))
                return np.linspace(zone_lo, zone_hi, 200) if zone_lo < zone_hi else np.array([], dtype=float)
            case DesiredAppearanceOfChartEnum.RAW_POINTS:
                return np.array([x for x in coords if lo <= x <= hi], dtype=float)

    curves_for_rider = _make_list_of_multiple_curve_specifications(
        fit_result, *(x_for(coords) for coords in zone_coords)
    )
    answer = [curve for curve in curves_for_rider if curve.x_ordinates.size > 0]
    return answer


def make_specifications_for_the_n_second_compositeV2(
    three_fitted_curves: ThreeFittedCurvesItem,
) -> list[CurveSpecificationsItem]:
    """
    Build a single combined curve spanning the x_ordinates of the zone curves.
    Generate power ordinates using the method get_n_second_curvefit_watts(..)
    of class RiderComputeItem(FrozenZwiftIdBase).
    """
    rider = three_fitted_curves.rider
    specs_for_fitted_cuves = make_specifications_for_the_three_fitted_curves(
        three_fitted_curves, DesiredAppearanceOfChartEnum.RAW_POINTS
    )

    aggregate_ordinates = np.concatenate([curve.x_ordinates for curve in specs_for_fitted_cuves])

    x_ordinates = np.linspace(max(1, aggregate_ordinates.min()), aggregate_ordinates.max(), 500)
    y_ordinates = np.array([rider.get_n_second_curvefit_watts(x) for x in x_ordinates], dtype=float)
    label = (
        f"Composite curve: {round(rider.get_n_second_curvefit_watts(15))} "
        f"{round(rider.get_n_second_curvefit_watts(300))} "
        f"{round(rider.get_n_second_curvefit_watts(3600))}w (15s-5min-60min)"
    )
    answer = [
        CurveSpecificationsItem(
            key=CurveKeyEnum.COMPOSITE,
            label=label,
            colour=ChartColorEnum.COMPOSITE,
            x_ordinates=x_ordinates,
            y_ordinates=y_ordinates,
        )
    ]
    return answer


def make_specifications_for_the_n_second_composite(
    three_fitted_curves: ThreeFittedCurvesItem,
) -> list[CurveSpecificationsItem]:
    """
    Build a single combined curve spanning the x_ordinates of the zone curves.
    Generate power ordinates using the method get_n_second_curvefit_watts(..)
    of class RiderComputeItem(FrozenZwiftIdBase).
    """
    rider = three_fitted_curves.rider
    specs_for_fitted_cuves = make_specifications_for_the_three_fitted_curves(
        three_fitted_curves, DesiredAppearanceOfChartEnum.RAW_POINTS
    )

    aggregate_ordinates = np.concatenate([curve.x_ordinates for curve in specs_for_fitted_cuves])

    x_ordinates = np.linspace(max(1, aggregate_ordinates.min()), aggregate_ordinates.max(), 500)
    y_ordinates = np.array([rider.get_n_second_curvefit_watts(x) for x in x_ordinates], dtype=float)
    label = (
        f"Composite curve: {round(rider.get_n_second_curvefit_watts(15))} "
        f"{round(rider.get_n_second_curvefit_watts(300))} "
        f"{round(rider.get_n_second_curvefit_watts(3600))}w (15s-5min-60min)"
    )
    answer = [
        CurveSpecificationsItem(
            key=CurveKeyEnum.COMPOSITE,
            label=label,
            colour=ChartColorEnum.COMPOSITE,
            x_ordinates=x_ordinates,
            y_ordinates=y_ordinates,
        )
    ]
    return answer


def show_chart_for_rider(
    nick_name: str, fit_result: ThreeFittedCurvesItem, curves_to_plot: list[CurveSpecificationsItem]
) -> None:
    """
    Plot fitted power curves for a single rider over the raw zone data.

    Shows a matplotlib chart of the raw data points for the three zones, with
    the given curves overlaid. The axes are scaled to the raw data, so a curve
    that rises above it, such as the steep short-duration end of a full-range
    curve, runs off the top of the chart. The chart is shown in a blocking window.

    Args:
        nick_name: Rider's nick name, used as the chart title.
        fit_result: The result of fit_curves_for_rider.
        curves_to_plot: The curves to overlay, e.g. from build_zone_curves_for_rider.
    """
    x_ordinates_sprint = list(fit_result.x_y_coords_sprint.keys())
    y_ordinates_sprint = list(fit_result.x_y_coords_sprint.values())
    x_ordinates_cp_w_prime = list(fit_result.x_y_coords_cp_w_prime.keys())
    y_ordinates_cp_w_prime = list(fit_result.x_y_coords_cp_w_prime.values())
    x_ordinates_endurance = list(fit_result.x_y_coords_endurance.keys())
    y_ordinates_endurance = list(fit_result.x_y_coords_endurance.values())

    x_ordinates_ttt_proxies = [30, 60, 120, 240]
    y_ordinates_ttt_proxies = [
        fit_result.rider.get_proxy_30sec_pull_watts(),
        fit_result.rider.get_proxy_1_minute_pull_watts(),
        fit_result.rider.get_proxy_2_minute_pull_watts(),
        fit_result.rider.get_proxy_4_minute_pull_watts(),
    ]

    max_x = max(*x_ordinates_sprint, *x_ordinates_cp_w_prime, *x_ordinates_endurance, *x_ordinates_ttt_proxies)
    max_y = max(*y_ordinates_sprint, *y_ordinates_cp_w_prime, *y_ordinates_endurance, *y_ordinates_ttt_proxies)

    plt.figure(figsize=(10, 6))

    plt.scatter(
        x_ordinates_sprint,
        y_ordinates_sprint,
        color=ChartColorEnum.SPRINT.value,
        label="anaerobic sprint coordinates (exponential decay formula)",
    )
    plt.scatter(
        x_ordinates_cp_w_prime,
        y_ordinates_cp_w_prime,
        color=ChartColorEnum.CP_WPRIME.value,
        label="VO2max coordinates (cp_w' formula)",
    )
    plt.scatter(
        x_ordinates_endurance,
        y_ordinates_endurance,
        color=ChartColorEnum.ENDURANCE.value,
        label="Pseudo-ftp coordinates (decay formula)",
    )
    plt.scatter(
        x_ordinates_ttt_proxies,
        y_ordinates_ttt_proxies,
        color=ChartColorEnum.TTT_PULL_PROXY_DOTS.value,
        label="TTT-pull coordinates",
    )

    for curve in curves_to_plot:
        plt.plot(curve.x_ordinates, curve.y_ordinates, color=curve.colour.value, label=curve.label)

    plt.xlabel("Duration (minutes)")
    plt.ylabel(f"ZwiftPower {ZWIFTPOWER_GRAPH_90_OR_30_DAY_WINDOW}-best graph (Watts)")
    plt.title(f"{nick_name}")

    plt.xlim(0, max_x * 1.05)
    plt.ylim(0, max_y * 1.05)
    ax = plt.gca()
    set_x_axis_seconds_in_minute_ticks(ax, int(max_x))
    set_y_axis_units_ticks(ax, int(max_y))

    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.show()


def plot_comparative_chart_of_curves_for_riders(
    chart_title: str, curves_by_nick_name: dict[str, list[CurveSpecificationsItem]], x_axis_in_seconds: bool = False
) -> None:
    """
    Plot the given curves of several riders on one chart for side-by-side visual
    comparison. One colour per rider; where a rider has more than one curve, each
    curve gets its own line style. Raw scatter data is omitted to keep the chart readable.

    Args:
        chart_title: Title of the chart.
        curves_by_nick_name: The curves to draw for each rider, keyed by rider nick name.
        x_axis_in_seconds: If True, the x axis is in seconds with a tick every 5 seconds;
            otherwise it is in minutes with a tick every 5 minutes.
    """
    # matplotlib's default colour cycle has 10 colours; riders beyond that reuse colours
    colour_cycle = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    line_styles = ["-", "--", ":", "-."]

    _, ax = plt.subplots(figsize=(12, 7))

    max_x = 0.0
    max_y = 0.0

    for rider_idx, (nick_name, curves) in enumerate(curves_by_nick_name.items()):
        colour = colour_cycle[rider_idx % len(colour_cycle)]
        for curve_idx, curve in enumerate(curves):
            ax.plot(
                curve.x_ordinates,
                curve.y_ordinates,
                color=colour,
                linestyle=line_styles[curve_idx % len(line_styles)],
                linewidth=2 if curve_idx == 0 else 1.5,
                label=f"{nick_name} | {curve.label}",
            )
            max_x = max(max_x, float(np.max(curve.x_ordinates)))
            max_y = max(max_y, float(np.max(curve.y_ordinates)))

    ax.set_xlim(0, max_x * 1.05)
    ax.set_ylim(0, max_y * 1.05)

    if x_axis_in_seconds:
        set_x_axis_units_ticks(ax, int(max_x), interval_units=30)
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


def plot_three_comparative_charts_for_riders(
    fit_results_by_nick_name: dict[str, ThreeFittedCurvesItem],
) -> None:
    """
    Plot three charts, each comparing the specified curves for the several riders: 1) the exponential fatigue curve,
    2) the fatigue and cp-w' curves, and 3) the synthesized combined curve.
    """
    zone_curves_by_nick_name = {
        nick_name: make_specifications_for_the_three_fitted_curves(fit_result, DesiredAppearanceOfChartEnum.SMOOTH)
        for nick_name, fit_result in fit_results_by_nick_name.items()
    }
    plot_comparative_chart_of_curves_for_riders(
        "Comparatives: exponential fatigue formula (sprint)",
        {
            nick_name: [curve for curve in curves if curve.key == CurveKeyEnum.ENDURANCE]
            for nick_name, curves in zone_curves_by_nick_name.items()
        },
        x_axis_in_seconds=True,
    )
    plot_comparative_chart_of_curves_for_riders(
        "Comparatives: decay formula (endurance) and cp-w' formula (critical power)",
        {
            nick_name: [curve for curve in curves if curve.key in (CurveKeyEnum.SPRINT, CurveKeyEnum.CP_WPRIME)]
            for nick_name, curves in zone_curves_by_nick_name.items()
        },
    )
    plot_comparative_chart_of_curves_for_riders(
        "Comparatives: final three formulae stitched together (sprint, cp-w', endurance)",
        {
            nick_name: make_specifications_for_the_n_second_composite(fit_result)
            for nick_name, fit_result in fit_results_by_nick_name.items()
        },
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
    all_zwiftIDs = list(dict.fromkeys([*zwiftIDs_of_riders_to_model, zwiftID_of_rider_to_plot_individually]))

    validate_dirpaths_and_filenames()
    validate_that_riders_are_on_team_in_repository(all_zwiftIDs, team_name)
    dict_of_90day_best_graphs_for_team_watts = load_dict_of_90day_best_graphs_for_team_watts(team_name)
    validate_that_riders_are_in_dict_of_90day_best_graphs_for_team_watts(
        all_zwiftIDs, dict_of_90day_best_graphs_for_team_watts
    )

    # fit each rider once
    nick_names_by_zwiftID = {zwiftID: get_rider_nick_name_from_zwiftID(team_name, zwiftID) for zwiftID in all_zwiftIDs}
    fit_results_by_zwiftID = {
        zwiftID: do_fitting_of_three_curves_from_sample_coordinates(
            zwiftID, nick_names_by_zwiftID[zwiftID], dict_of_90day_best_graphs_for_team_watts[zwiftID]
        )
        for zwiftID in all_zwiftIDs
    }

    # plot a single rider
    individual_nick_name = nick_names_by_zwiftID[zwiftID_of_rider_to_plot_individually]
    three_fitted_curves_item = fit_results_by_zwiftID[zwiftID_of_rider_to_plot_individually]
    # show_chart_for_rider(
    #     individual_nick_name,
    #     individual_fit_result,
    #     make_specifications_for_chart_of_fitted_curves(three_fitted_curves_item, DesiredAppearanceOfChartEnum.RAW_POINTS),
    # )
    show_chart_for_rider(
        individual_nick_name,
        three_fitted_curves_item,
        make_specifications_for_the_three_fitted_curves(
            three_fitted_curves_item, DesiredAppearanceOfChartEnum.FULL_RANGE
        ),
    )
    show_chart_for_rider(
        individual_nick_name,
        three_fitted_curves_item,
        make_specifications_for_the_n_second_composite(three_fitted_curves_item),
    )

    # plot multiple riders on shared charts for side-by-side visual comparison
    # plot_three_comparative_charts_for_riders(
    #     {nick_names_by_zwiftID[zwiftID]: fit_results_by_zwiftID[zwiftID] for zwiftID in zwiftIDs_of_riders_to_model}
    # )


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
