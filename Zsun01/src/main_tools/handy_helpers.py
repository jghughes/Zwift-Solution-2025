from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from numpy.typing import NDArray
from tabulate import tabulate

from constants import CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD, SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD
from cp_wprime_curve_item import CpWprimeCurveItem
from endurance_curve_item import EnduranceCurveItem
from jgh_exceptions import AlertMessageError
from jgh_path_helpers import throw_if_any_dirpath_invalid_or_not_exists, throw_if_any_filename_invalid
from matplot_utilities import set_x_axis_seconds_in_minute_ticks, set_x_axis_units_ticks, set_y_axis_units_ticks
from power_curve_fitting import do_composite_curve_fit
from power_curve_formulae import cp_wprime_formula, endurance_formula, sprint_formula
from repository_of_team_rosters import RepositoryOfTeamRosters
from rider_compute_item import RiderComputeItem
from sprint_curve_item import SprintCurveItem
from storage_config import (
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


class CurveColorEnum(Enum):
    COMPOSITE = "black"
    SPRINT = "red"
    CP_WPRIME = "orange"
    ENDURANCE = "grey"
    TTT_PULL_PROXY_DOTS = "blue"


class CurveModelEnum(Enum):
    COMPOSITE = "composite"
    SPRINT = "sprint"
    CP_WPRIME = "cp_w_prime"
    ENDURANCE = "endurance"


class DesiredAppearanceOfChartEnum(Enum):
    RAW_POINTS = "raw_points"  # each curve at the raw x values of the zone it was fitted to
    SMOOTH = "smooth"  # each curve smooth, only across the x range of its own zone
    FULL_RANGE = "full_range"  # all three curves smooth, across one shared x range


@dataclass(frozen=True)
class DrawableCurveItem:
    """One line ready to plot: its x and y values, label and colour."""

    curveModelEnum: CurveModelEnum  # which model: sprint, cp_w_prime, endurance, composite
    label: str = ""
    blurb: str = ""
    appearance: DesiredAppearanceOfChartEnum = DesiredAppearanceOfChartEnum.SMOOTH
    colour: CurveColorEnum = CurveColorEnum.COMPOSITE
    x_ordinates: NDArray[np.float64] = field(default_factory=lambda: np.array([], dtype=np.float64))
    y_ordinates: NDArray[np.float64] = field(default_factory=lambda: np.array([], dtype=np.float64))


@dataclass(frozen=True)
class RiderCurveFitItem:
    """A rider's fitted curves with the raw sample points they were fitted to, and the means to make drawable curves from them."""

    rider: RiderComputeItem
    x_y_coords_sprint: dict[int, float]
    x_y_coords_cp_w_prime: dict[int, float]
    x_y_coords_endurance: dict[int, float]
    blurb_sprint: str
    blurb_cp_w_prime: str
    blurb_endurance: str
    blurb_tt_pull_scatterplot: str

    def make_three_zone_curves(
        self,
        appearance: DesiredAppearanceOfChartEnum,
        x_ordinate_min: float | None = None,
        x_ordinate_max: float | None = None,
    ) -> list[DrawableCurveItem]:
        """
        Evaluate the three fitted curves according to appearance.

        x_ordinate_min and x_ordinate_max default to the extent of the raw data (x_ordinate_min is never
        below 1 second). For RAW_POINTS and SMOOTH they clip each curve to its own zone; a curve left
        with no x values is omitted. For FULL_RANGE they set the shared x range directly, and may
        extend beyond the raw data.
        """
        rider = self.rider
        zone_coords = [self.x_y_coords_sprint, self.x_y_coords_cp_w_prime, self.x_y_coords_endurance]
        all_x = [x for coords in zone_coords for x in coords]
        lo = max(1.0, min(all_x) if x_ordinate_min is None else x_ordinate_min)
        hi = max(all_x) if x_ordinate_max is None else x_ordinate_max
        if lo >= hi:
            raise ValueError(f"x range is empty: x_ordinate_min {lo} must be less than x_ordinate_max {hi}.")

        def x_for(coords: dict[int, float]) -> NDArray[np.float64]:
            match appearance:
                case DesiredAppearanceOfChartEnum.FULL_RANGE:
                    return np.linspace(lo, hi, 500)
                case DesiredAppearanceOfChartEnum.SMOOTH:
                    zone_lo, zone_hi = max(lo, min(coords)), min(hi, max(coords))
                    return np.linspace(zone_lo, zone_hi, 200) if zone_lo < zone_hi else np.array([], dtype=float)
                case DesiredAppearanceOfChartEnum.RAW_POINTS:
                    return np.array([x for x in coords if lo <= x <= hi], dtype=float)

        x_sprint, x_cp_w_prime, x_endurance = (x_for(coords) for coords in zone_coords)
        curves = [
            DrawableCurveItem(
                curveModelEnum=CurveModelEnum.SPRINT,
                label=self.blurb_sprint,
                appearance=appearance,
                colour=CurveColorEnum.SPRINT,
                x_ordinates=x_sprint,
                y_ordinates=sprint_formula(
                    x_sprint,
                    rider.jgh_sprint_curve_p_max_watts,
                    rider.jgh_sprint_curve_p_vo2max_watts,
                    rider.jgh_sprint_curve_tau_seconds,
                ),
            ),
            DrawableCurveItem(
                curveModelEnum=CurveModelEnum.CP_WPRIME,
                label=self.blurb_cp_w_prime,
                appearance=appearance,
                colour=CurveColorEnum.CP_WPRIME,
                x_ordinates=x_cp_w_prime,
                y_ordinates=cp_wprime_formula(
                    x_cp_w_prime,
                    rider.jgh_cp_w_prime_curve_cp_watts,
                    rider.jgh_cp_w_prime_curve_w_joules,
                ),
            ),
            DrawableCurveItem(
                curveModelEnum=CurveModelEnum.ENDURANCE,
                label=self.blurb_endurance,
                appearance=appearance,
                colour=CurveColorEnum.ENDURANCE,
                x_ordinates=x_endurance,
                y_ordinates=endurance_formula(
                    x_endurance, rider.jgh_endurance_curve_coefficient, rider.jgh_endurance_curve_exponent
                ),
            ),
        ]
        return [curve for curve in curves if curve.x_ordinates.size > 0]

    def make_composite_curve(self) -> list[DrawableCurveItem]:
        """
        Build a single combined curve spanning the x_ordinates of the zone curves.
        Generate power ordinates using the method get_n_second_curvefit_watts(..)
        of class RiderComputeItem(FrozenZwiftIdBase).
        """
        rider = self.rider
        zone_curves = self.make_three_zone_curves(DesiredAppearanceOfChartEnum.RAW_POINTS)
        aggregate_ordinates = np.concatenate([curve.x_ordinates for curve in zone_curves])

        x_ordinates = np.linspace(max(1, aggregate_ordinates.min()), aggregate_ordinates.max(), 500)
        y_ordinates = np.array([rider.get_n_second_curvefit_watts(x) for x in x_ordinates], dtype=float)
        label = (
            f"Composite curve: {round(rider.get_n_second_curvefit_watts(15))} "
            f"{round(rider.get_n_second_curvefit_watts(300))} "
            f"{round(rider.get_n_second_curvefit_watts(3600))}w (15s-5min-60min)"
        )
        return [
            DrawableCurveItem(
                curveModelEnum=CurveModelEnum.COMPOSITE,
                label=label,
                appearance=DesiredAppearanceOfChartEnum.SMOOTH,
                colour=CurveColorEnum.COMPOSITE,
                x_ordinates=x_ordinates,
                y_ordinates=y_ordinates,
            )
        ]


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


def do_fitting_of_sprint_cp_and_endurance_curves_from_sample_coordinates(
    zwiftID: str, nick_name: str, rider_flattened_watts_graph: ZwiftPowerFlattened90dayWattsItem
) -> RiderCurveFitItem:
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
    print_summary_of_three_curve_fits(sprint_fit, cp_w_prime_fit, endurance_fit)

    riderComputeItem = RiderComputeItem(
        zwift_id=zwiftID,
        name=nick_name,
        jgh_sprint_curve_p_max_watts=sprint_fit.p_max_watts,
        jgh_sprint_curve_p_vo2max_watts=sprint_fit.p_aer_watts,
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

    return RiderCurveFitItem(
        rider=riderComputeItem,
        x_y_coords_sprint=x_y_coords_sprint,
        x_y_coords_cp_w_prime=x_y_coords_cp_w_prime,
        x_y_coords_endurance=x_y_coords_endurance,
        blurb_sprint=blurb_sprint,
        blurb_cp_w_prime=blurb_cp_w_prime,
        blurb_endurance=blurb_endurance,
        blurb_tt_pull_scatterplot=blurb_tt_pull_scatterplot,
    )


def print_summary_of_three_curve_fits(
    sprint_fit: SprintCurveItem, cp_w_prime_fit: CpWprimeCurveItem, endurance_fit: EnduranceCurveItem
) -> None:
    """Print a table to the console of the metrics of the three fitted curves: description, value, units."""
    sprint_to_cp_x = round(SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD, 1)
    cp_to_endurance_x = CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD
    rows: list[list[str]] = [
        ["sprint curve: p_max", f"{round(sprint_fit.p_max_watts)}", "watts"],
        ["sprint curve: p_aer", f"{round(sprint_fit.p_aer_watts)}", "watts"],
        ["sprint curve: tau (time constant)", f"{round(sprint_fit.tau_seconds)}", "seconds"],
        [
            "sprint curve: rmse",
            f"{round(sprint_fit.rmse_percent_of_p_15_seconds_watts)}",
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
            f"{round(cp_w_prime_fit.rmse_percent_of_p_5_minute_watts)}",
            "% of P(5 min) watts",
        ],
        ["cp curve: P(15)", f"{round(cp_w_prime_fit.n_second_watts(15))}", "watts"],
        [
            f"cp curve: handover to endurance at P({cp_to_endurance_x})",
            f"{round(cp_w_prime_fit.n_second_watts(CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD))}",
            "watts",
        ],
        ["", "", ""],
        [
            f"endurance curve: takeover from cp at P({cp_to_endurance_x})",
            f"{round(endurance_fit.n_second_watts(CP_WPRIME_TO_ENDURANCE_HANDOVER_X_ORD))}",
            "watts",
        ],
        ["endurance curve: coefficient", f"{round(endurance_fit.coefficient)}", "watts at intersection with Y-axis"],
        ["endurance curve: exponent", f"{round(endurance_fit.exponent, 4)}", "dimensionless"],
        [
            "endurance curve: rmse",
            f"{round(endurance_fit.rmse_percent_of_40_minute_power)}",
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


def plot_chart_of_line_curves_for_multiple_riders(
    chart_title: str,
    dict_of_curve_specs_by_rider: dict[str, list[DrawableCurveItem]],
    must_show_x_axis_in_seconds: bool = False,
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

    for rider_idx, (rider_name, curves) in enumerate(dict_of_curve_specs_by_rider.items()):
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

    if must_show_x_axis_in_seconds:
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
