import matplotlib.pyplot as plt
import numpy as np
from numpy.typing import NDArray

from bundle_of_datasets_to_plot import BundleOfDatasetsToPlot, PortrayalEnum
from bundle_of_fitted_curves_item import BundleOfFittedCurvesItem
from dataset_to_plot import ColourEnum, DatasetToPlot, FittedModelEnum, PlotKindEnum
from jgh_exceptions import AlertMessageError
from matplotlib_axis_tick_helpers import (
    set_x_axis_seconds_in_minute_ticks,
    set_x_axis_units_ticks,
    set_y_axis_units_ticks,
)
from rider_compute_item import RiderComputeItem
from zwiftpower_90_day_best_curve_fitting_formulae import cp_w_prime_formula, endurance_formula, sprint_formula
from zwiftpower_90_day_best_watts_item import (
    ZWIFTPOWER_GRAPH_90_OR_30_DAY_WINDOW,
    ZwiftPower90DayBestWattsItem,
)


def make_bundle_of_datasets_to_plot(
    zwift_id: str,
    rider_name: str,
    bundle_of_fitted_curves: BundleOfFittedCurvesItem | None,
    rider_flattened_watts_graph: ZwiftPower90DayBestWattsItem | None,
) -> BundleOfDatasetsToPlot:
    """Gather a rider's fitted curves, raw coordinates (rider_flattened_watts_graph), and labels for plotting."""

    if bundle_of_fitted_curves is None:
        raise AlertMessageError(
            f"Rider {rider_name} ({zwift_id}) has too little data, or data that could not be fitted, for curve fitting."
        )
    if rider_flattened_watts_graph is None:
        raise AlertMessageError(f"Rider {rider_name} ({zwift_id}) has no data in the loaded 90-day best graphs.")
    sprint_fit = bundle_of_fitted_curves.fitted_sprint_curve
    cp_w_prime_fit = bundle_of_fitted_curves.fitted_cp_w_prime_curve
    endurance_fit = bundle_of_fitted_curves.fitted_endurance_curve

    # fmt: off
    rider_compute_item = RiderComputeItem(
        zwift_id                          = zwift_id,
        name                              = rider_name,
        jgh_sprint_curve_p_max_watts      = sprint_fit.p_max_watts,
        sprint_curve_p_vo2max_watts   = sprint_fit.p_vo2max_watts,
        sprint_curve_tau_seconds      = sprint_fit.tau_seconds,
        cp_w_prime_curve_critical_power_watts = cp_w_prime_fit.critical_power_watts,
        cp_w_prime_curve_w_prime_joules       = cp_w_prime_fit.w_prime_joules,
        endurance_curve_coefficient   = endurance_fit.coefficient,
        endurance_curve_exponent      = endurance_fit.exponent,
        endurance_curve_fit_r_squared = endurance_fit.r2,
        sprint_curve_is_recommended       = sprint_fit.is_recommended,
        cp_w_prime_curve_is_recommended   = cp_w_prime_fit.is_recommended,
        endurance_curve_is_recommended    = endurance_fit.is_recommended,
        when_curves_fitted                = bundle_of_fitted_curves.when_curves_fitted,
    )
    # fmt: on
    # the raw scattered data the curves were originally fitted to, for plotting
    x_y_coords_sprint = rider_flattened_watts_graph.export_x_y_ordinates_for_sprint_modelling()
    x_y_coords_cp_w_prime = rider_flattened_watts_graph.export_x_y_ordinates_for_cp_w_prime_modelling()
    x_y_coords_endurance = rider_flattened_watts_graph.export_x_y_ordinates_for_endurance_modelling()

    x_y_coords_ttt_proxies: dict[float, float] = {
        30.0: rider_compute_item.get_repeatable_30sec_pull_watts(),
        60.0: rider_compute_item.get_repeatable_1_minute_pull_watts(),
        120.0: rider_compute_item.get_repeatable_2_minute_pull_watts(),
        240.0: rider_compute_item.get_repeatable_4_minute_pull_watts(),
    }
    x_y_coords_bespoke = rider_flattened_watts_graph.export_x_y_ordinates_for_pretty_chart_drawing()

    label_sprint = f"sprint: {round(rider_compute_item.get_n_second_curvefit_watts(10))}w (10s)"
    label_cp_w_prime = (
        f"critical (cp): {round(rider_compute_item.cp_w_prime_curve_critical_power_watts)}w, "
        f"work capacity: {round(rider_compute_item.cp_w_prime_curve_w_prime_joules)} joules (w')"
    )
    label_endurance = f"one hour power: {round(rider_compute_item.get_1_hour_curvefit_watts())}w"
    label_tt_proxies = (
        f"TTT pull: {round(rider_compute_item.get_repeatable_30sec_pull_watts())} - "
        f"{round(rider_compute_item.get_repeatable_1_minute_pull_watts())} - {round(rider_compute_item.get_repeatable_2_minute_pull_watts())} - "
        f"{round(rider_compute_item.get_repeatable_4_minute_pull_watts())}w (30-60-120-240 seconds)"
    )
    label_bespoke = "unused in curve-fitting"
    # fmt: off
    return BundleOfDatasetsToPlot(
        rider                   = rider_compute_item,
        sprint_dataset          = DatasetToPlot(
            fitted_model_enum = FittedModelEnum.SPRINT,
            label             = label_sprint,
            colour            = ColourEnum.SPRINT,
            plot_kind_enum    = PlotKindEnum.SCATTER,
            x_y_ordinates     = {float(x): float(y) for x, y in x_y_coords_sprint.items()},
        ),
        cp_w_prime_dataset      = DatasetToPlot(
            fitted_model_enum = FittedModelEnum.CP_W_PRIME,
            label             = label_cp_w_prime,
            colour            = ColourEnum.CP_W_PRIME,
            plot_kind_enum    = PlotKindEnum.SCATTER,
            x_y_ordinates     = {float(x): float(y) for x, y in x_y_coords_cp_w_prime.items()},
        ),
        endurance_dataset       = DatasetToPlot(
            fitted_model_enum = FittedModelEnum.ENDURANCE,
            label             = label_endurance,
            colour            = ColourEnum.ENDURANCE,
            plot_kind_enum    = PlotKindEnum.SCATTER,
            x_y_ordinates     = {float(x): float(y) for x, y in x_y_coords_endurance.items()},
        ),
        ttt_proxies_dataset     = DatasetToPlot(
            fitted_model_enum = FittedModelEnum.NONE,
            label             = label_tt_proxies,
            colour            = ColourEnum.TTT_PULL_REPEATABLE_WATTS_DOTS,
            plot_kind_enum    = PlotKindEnum.SCATTER,
            x_y_ordinates     = x_y_coords_ttt_proxies,
        ),
        bespoke_dataset         = DatasetToPlot(
            fitted_model_enum = FittedModelEnum.NONE,
            label             = label_bespoke,
            colour            = ColourEnum.BESPOKE,
            plot_kind_enum    = PlotKindEnum.SCATTER,
            x_y_ordinates     = {float(x): float(y) for x, y in x_y_coords_bespoke.items()},
        ),
    )
    # fmt: on


def make_fitted_line_datasets_to_plot(
    self: BundleOfDatasetsToPlot,
    style: PortrayalEnum,
    x_ordinate_min: float | None = None,
    x_ordinate_max: float | None = None,
) -> list[DatasetToPlot]:
    """
    Evaluate the three fitted curves according to style, as line datasets.

    x_ordinate_min and x_ordinate_max default to the extent of the raw data (x_ordinate_min is never
    below 1 second). For RAW_POINTS and SMOOTH they clip each curve to its own zone; a curve left
    with no x values is omitted. For FULL_RANGE they set the shared x range directly, and may
    extend beyond the raw data.
    """
    rider = self.rider
    zone_x_ordinates = [
        self.sprint_dataset.x_ordinates,
        self.cp_w_prime_dataset.x_ordinates,
        self.endurance_dataset.x_ordinates,
    ]
    all_x_ordinates = np.concatenate(zone_x_ordinates)
    lo = max(1.0, float(all_x_ordinates.min()) if x_ordinate_min is None else x_ordinate_min)
    hi = float(all_x_ordinates.max()) if x_ordinate_max is None else x_ordinate_max
    if lo >= hi:
        raise ValueError(f"x range is empty: x_ordinate_min {lo} must be less than x_ordinate_max {hi}.")

    def x_for(zone_x_ordinates_to_clip: NDArray[np.float64]) -> NDArray[np.float64]:
        match style:
            case PortrayalEnum.FULL_RANGE:
                return np.linspace(start=lo, stop=hi, num=500)
            case PortrayalEnum.SMOOTH:
                zone_lo = max(lo, float(zone_x_ordinates_to_clip.min()))
                zone_hi = min(hi, float(zone_x_ordinates_to_clip.max()))
                if zone_lo < zone_hi:
                    return np.linspace(start=zone_lo, stop=zone_hi, num=200)
                return np.array([], dtype=float)
            case PortrayalEnum.RAW_POINTS:
                return zone_x_ordinates_to_clip[(zone_x_ordinates_to_clip >= lo) & (zone_x_ordinates_to_clip <= hi)]
            case _:
                raise ValueError("PortrayalEnum value. not recognised. this is a coding error.")

    x_sprint, x_cp_w_prime, x_endurance = (x_for(x_ordinates) for x_ordinates in zone_x_ordinates)
    # fmt: off
    line_datasets_to_plot = [
        DatasetToPlot(
            fitted_model_enum = FittedModelEnum.SPRINT,
            label             = self.sprint_dataset.label,
            colour            = ColourEnum.SPRINT,
            plot_kind_enum    = PlotKindEnum.LINE,
            x_y_ordinates     = DatasetToPlot.zip_x_y_ordinates(
                x_sprint,
                sprint_formula(
                    x_sprint,
                    rider.jgh_sprint_curve_p_max_watts,
                    rider.sprint_curve_p_vo2max_watts,
                    rider.sprint_curve_tau_seconds,
                ),
            ),
        ),
        DatasetToPlot(
            fitted_model_enum = FittedModelEnum.CP_W_PRIME,
            label             = self.cp_w_prime_dataset.label,
            colour            = ColourEnum.CP_W_PRIME,
            plot_kind_enum    = PlotKindEnum.LINE,
            x_y_ordinates     = DatasetToPlot.zip_x_y_ordinates(
                x_cp_w_prime,
                cp_w_prime_formula(
                    x_cp_w_prime,
                    rider.cp_w_prime_curve_critical_power_watts,
                    rider.cp_w_prime_curve_w_prime_joules,
                ),
            ),
        ),
        DatasetToPlot(
            fitted_model_enum = FittedModelEnum.ENDURANCE,
            label             = self.endurance_dataset.label,
            colour            = ColourEnum.ENDURANCE,
            plot_kind_enum    = PlotKindEnum.LINE,
            x_y_ordinates     = DatasetToPlot.zip_x_y_ordinates(
                x_endurance,
                endurance_formula(
                    x_endurance, rider.endurance_curve_coefficient, rider.endurance_curve_exponent
                ),
            ),
        ),
    ]
    # fmt: on
    return [line_dataset for line_dataset in line_datasets_to_plot if line_dataset.x_y_ordinates]


def make_composite_line_dataset_to_plot(self: BundleOfDatasetsToPlot) -> DatasetToPlot:
    """
    Build a single combined line dataset spanning the x_ordinates of the zone datasets.
    Generate power ordinates using the method get_n_second_curvefit_watts(..)
    of class RiderComputeItem(FrozenZwiftIdBase).
    """
    rider = self.rider
    fitted_line_datasets = make_fitted_line_datasets_to_plot(self, PortrayalEnum.RAW_POINTS)
    if not fitted_line_datasets:
        raise AlertMessageError(f"Rider {rider.name} has no raw data points from which to build a composite curve.")
    aggregate_ordinates = np.concatenate([line_dataset.x_ordinates for line_dataset in fitted_line_datasets])

    x_ordinates = np.linspace(
        start=max(1, aggregate_ordinates.min()),
        stop=aggregate_ordinates.max(),
        num=500,
    )
    y_ordinates = np.array([rider.get_n_second_curvefit_watts(x) for x in x_ordinates], dtype=float)
    label = (
        f"Composite curve: {round(rider.get_n_second_curvefit_watts(15))} "
        f"{round(rider.get_n_second_curvefit_watts(300))} "
        f"{round(rider.get_n_second_curvefit_watts(3600))}w (15s-5min-60min)"
    )
    # fmt: off
    return DatasetToPlot(
        fitted_model_enum = FittedModelEnum.COMPOSITE,
        label             = label,
        colour            = ColourEnum.COMPOSITE,
        plot_kind_enum    = PlotKindEnum.LINE,
        x_y_ordinates     = DatasetToPlot.zip_x_y_ordinates(x_ordinates, y_ordinates),
    )
    # fmt: on


def plot_dataset(dataset: DatasetToPlot, label: str | None = None) -> None:
    """Draw one dataset on the current matplotlib axes as a line or scatter plot, per its plot_kind_enum."""
    label = dataset.label if label is None else label
    match dataset.plot_kind_enum:
        case PlotKindEnum.LINE:
            plt.plot(dataset.x_ordinates, dataset.y_ordinates, color=dataset.colour.value, label=label)
        case PlotKindEnum.SCATTER:
            plt.scatter(dataset.x_ordinates, dataset.y_ordinates, color=dataset.colour.value, label=label)
        case _:
            raise ValueError("PlotKindEnum value not recognised. This is a coding error.")


def plot_chart_of_line_datasets_for_list_of_riders(
    chart_title: str,
    dict_of_datasets_to_plot: dict[str, list[DatasetToPlot]],
    must_show_x_axis_in_seconds: bool = False,
) -> None:
    """
    Plot the given line datasets of several riders on one chart for side-by-side visual
    comparison. One colour per rider; where a rider has more than one dataset, each
    dataset gets its own line style. Raw scatter data is omitted to keep the chart readable.

    Args:
        chart_title: Title of the chart.
        dict_of_datasets_to_plot: The line datasets to draw for each rider, keyed by rider nick name.
        must_show_x_axis_in_seconds: If True, the x axis is in seconds with a tick every 30 seconds;
            otherwise it is in minutes.
    """
    # matplotlib's default colour cycle has 10 colours; riders beyond that reuse colours
    colour_cycle = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    line_styles = ["-", "--", ":", "-."]

    _, ax = plt.subplots(figsize=(12, 7))

    max_x = 0.0
    max_y = 0.0

    for rider_idx, (rider_name, datasets) in enumerate(dict_of_datasets_to_plot.items()):
        colour = colour_cycle[rider_idx % len(colour_cycle)]
        for dataset_idx, dataset in enumerate(datasets):
            ax.plot(
                dataset.x_ordinates,
                dataset.y_ordinates,
                color=colour,
                linestyle=line_styles[dataset_idx % len(line_styles)],
                linewidth=2 if dataset_idx == 0 else 1.5,
                label=f"{rider_name} | {dataset.label}",
            )
            max_x = max(max_x, float(np.max(dataset.x_ordinates)))
            max_y = max(max_y, float(np.max(dataset.y_ordinates)))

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
