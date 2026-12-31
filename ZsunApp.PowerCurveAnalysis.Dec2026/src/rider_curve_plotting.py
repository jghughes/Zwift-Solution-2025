import matplotlib.pyplot as plt
import numpy as np
from numpy.typing import NDArray

from application_exceptions import AlertMessageError
from bundle_of_datasets_to_plot import BundleOfDatasetsToPlot, CurveSamplingEnum, CurveXRangeEnum
from bundle_of_fitted_curves_item import BundleOfFittedCurvesItem
from dataset_to_plot import ColorEnum, DatasetToPlot, FittedCurveKindEnum, PlotKindEnum
from matplotlib_axis_tick_helpers import (
    set_x_axis_seconds_in_minute_ticks,
    set_x_axis_units_ticks,
    set_y_axis_units_ticks,
)
from rider_compute_item import RiderComputeItem
from zwiftpower_90_day_best_curve_fitting_formulae import cp_w_prime_formula, endurance_formula, sprint_formula
from zwiftpower_90_day_best_watts_item import (
    SELECTED_ZWIFTPOWER_GRAPH_WINDOW_KEY,
    ZwiftPower90DayBestWattsItem,
)


def make_bundle_of_datasets_to_plot(
    zwift_id: str,
    rider_name: str,
    bundle_of_fitted_curves: BundleOfFittedCurvesItem | None,
    rider_flattened_watts_graph: ZwiftPower90DayBestWattsItem | None,
) -> BundleOfDatasetsToPlot:
    """Gather a rider's fitted curves, raw x-to-y values (rider_flattened_watts_graph), and labels for plotting."""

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
        sprint_curve_p_max_watts          = sprint_fit.p_max_watts,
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
    x_to_y_sprint = rider_flattened_watts_graph.export_x_to_y_for_sprint_modeling()
    x_to_y_cp_w_prime = rider_flattened_watts_graph.export_x_to_y_for_cp_w_prime_modeling()
    x_to_y_endurance = rider_flattened_watts_graph.export_x_to_y_for_endurance_modeling()

    x_to_y_team_time_trial_pull_watts: dict[float, float] = {
        30.0: rider_compute_item.get_repeatable_30sec_pull_watts(),
        60.0: rider_compute_item.get_repeatable_1_minute_pull_watts(),
        120.0: rider_compute_item.get_repeatable_2_minute_pull_watts(),
        240.0: rider_compute_item.get_repeatable_4_minute_pull_watts(),
    }
    x_to_y_bespoke = rider_flattened_watts_graph.export_x_to_y_for_pretty_chart_drawing()

    label_sprint = f"sprint: {round(rider_compute_item.get_n_second_curvefit_watts(10))}w (10s)"
    label_cp_w_prime = (
        f"critical (cp): {round(rider_compute_item.cp_w_prime_curve_critical_power_watts)}w, "
        f"work capacity: {round(rider_compute_item.cp_w_prime_curve_w_prime_joules)} joules (w')"
    )
    label_endurance = f"one hour power: {round(rider_compute_item.get_1_hour_curvefit_watts())}w"
    label_team_time_trial_pull_watts = (
        f"TTT pull: {round(rider_compute_item.get_repeatable_30sec_pull_watts())} - "
        f"{round(rider_compute_item.get_repeatable_1_minute_pull_watts())} - {round(rider_compute_item.get_repeatable_2_minute_pull_watts())} - "
        f"{round(rider_compute_item.get_repeatable_4_minute_pull_watts())}w (30-60-120-240 seconds)"
    )
    label_bespoke = "unused in curve-fitting"
    # fmt: off
    return BundleOfDatasetsToPlot(
        rider                   = rider_compute_item,
        sprint_dataset          = DatasetToPlot(
            fitted_curve_kind = FittedCurveKindEnum.SPRINT,
            label             = label_sprint,
            color            = ColorEnum.SPRINT,
            plot_kind         = PlotKindEnum.SCATTER,
            x_to_y            = {float(x): float(y) for x, y in x_to_y_sprint.items()},
        ),
        cp_w_prime_dataset      = DatasetToPlot(
            fitted_curve_kind = FittedCurveKindEnum.CP_W_PRIME,
            label             = label_cp_w_prime,
            color            = ColorEnum.CP_W_PRIME,
            plot_kind         = PlotKindEnum.SCATTER,
            x_to_y            = {float(x): float(y) for x, y in x_to_y_cp_w_prime.items()},
        ),
        endurance_dataset       = DatasetToPlot(
            fitted_curve_kind = FittedCurveKindEnum.ENDURANCE,
            label             = label_endurance,
            color            = ColorEnum.ENDURANCE,
            plot_kind         = PlotKindEnum.SCATTER,
            x_to_y            = {float(x): float(y) for x, y in x_to_y_endurance.items()},
        ),
        team_time_trial_pull_watts_dataset = DatasetToPlot(
            fitted_curve_kind = FittedCurveKindEnum.NONE,
            label             = label_team_time_trial_pull_watts,
            color            = ColorEnum.TEAM_TIME_TRIAL_PULL_REPEATABLE_WATTS_DOTS,
            plot_kind         = PlotKindEnum.SCATTER,
            x_to_y            = x_to_y_team_time_trial_pull_watts,
        ),
        bespoke_dataset         = DatasetToPlot(
            fitted_curve_kind = FittedCurveKindEnum.NONE,
            label             = label_bespoke,
            color            = ColorEnum.BESPOKE,
            plot_kind         = PlotKindEnum.SCATTER,
            x_to_y            = {float(x): float(y) for x, y in x_to_y_bespoke.items()},
        ),
    )
    # fmt: on


def make_fitted_line_datasets_to_plot(
    self: BundleOfDatasetsToPlot,
    sampling: CurveSamplingEnum,
    x_range: CurveXRangeEnum,
    x_min: float | None = None,
    x_max: float | None = None,
) -> list[DatasetToPlot]:
    """
    Evaluate the three fitted curves as line datasets, sampled and ranged as requested.

    x_min and x_max default to the extent of the raw data (x_min is never
    below 1 second). With EACH_CURVE_WITHIN_ITS_OWN_ZONE they clip each curve to its own zone; a curve left
    with no x values is omitted. With ONE_SHARED_RANGE_FOR_ALL_CURVES they set the shared x range directly, and may
    extend beyond the raw data.

    Raises:
        ValueError: If x_min is not less than x_max, or if sampling is AT_RAW_SAMPLE_POINTS together with
            ONE_SHARED_RANGE_FOR_ALL_CURVES, because the raw sample points belong to the zones, not to a shared range.
    """
    if (
        sampling is CurveSamplingEnum.AT_RAW_SAMPLE_POINTS
        and x_range is CurveXRangeEnum.ONE_SHARED_RANGE_FOR_ALL_CURVES
    ):
        raise ValueError("AT_RAW_SAMPLE_POINTS cannot be combined with ONE_SHARED_RANGE_FOR_ALL_CURVES.")
    rider = self.rider
    zone_x_values = [
        self.sprint_dataset.x_values,
        self.cp_w_prime_dataset.x_values,
        self.endurance_dataset.x_values,
    ]
    all_x_values = np.concatenate(zone_x_values)
    lo = max(1.0, float(all_x_values.min()) if x_min is None else x_min)
    hi = float(all_x_values.max()) if x_max is None else x_max
    if lo >= hi:
        raise ValueError(f"x range is empty: x_min {lo} must be less than x_max {hi}.")

    def x_for(zone_x_values_to_clip: NDArray[np.float64]) -> NDArray[np.float64]:
        if x_range is CurveXRangeEnum.ONE_SHARED_RANGE_FOR_ALL_CURVES:
            return np.linspace(start=lo, stop=hi, num=500)
        if sampling is CurveSamplingEnum.EVENLY_SPACED:
            zone_lo = max(lo, float(zone_x_values_to_clip.min()))
            zone_hi = min(hi, float(zone_x_values_to_clip.max()))
            if zone_lo < zone_hi:
                return np.linspace(start=zone_lo, stop=zone_hi, num=200)
            return np.array([], dtype=float)
        return zone_x_values_to_clip[(zone_x_values_to_clip >= lo) & (zone_x_values_to_clip <= hi)]

    x_sprint, x_cp_w_prime, x_endurance = (x_for(x_values) for x_values in zone_x_values)
    # fmt: off
    line_datasets_to_plot = [
        DatasetToPlot(
            fitted_curve_kind = FittedCurveKindEnum.SPRINT,
            label             = self.sprint_dataset.label,
            color            = ColorEnum.SPRINT,
            plot_kind         = PlotKindEnum.LINE,
            x_to_y            = DatasetToPlot.zip_x_to_y(
                x_sprint,
                sprint_formula(
                    x_sprint,
                    rider.sprint_curve_p_max_watts,
                    rider.sprint_curve_p_vo2max_watts,
                    rider.sprint_curve_tau_seconds,
                ),
            ),
        ),
        DatasetToPlot(
            fitted_curve_kind = FittedCurveKindEnum.CP_W_PRIME,
            label             = self.cp_w_prime_dataset.label,
            color            = ColorEnum.CP_W_PRIME,
            plot_kind         = PlotKindEnum.LINE,
            x_to_y            = DatasetToPlot.zip_x_to_y(
                x_cp_w_prime,
                cp_w_prime_formula(
                    x_cp_w_prime,
                    rider.cp_w_prime_curve_critical_power_watts,
                    rider.cp_w_prime_curve_w_prime_joules,
                ),
            ),
        ),
        DatasetToPlot(
            fitted_curve_kind = FittedCurveKindEnum.ENDURANCE,
            label             = self.endurance_dataset.label,
            color            = ColorEnum.ENDURANCE,
            plot_kind         = PlotKindEnum.LINE,
            x_to_y            = DatasetToPlot.zip_x_to_y(
                x_endurance,
                endurance_formula(
                    x_endurance, rider.endurance_curve_coefficient, rider.endurance_curve_exponent
                ),
            ),
        ),
    ]
    # fmt: on
    return [line_dataset for line_dataset in line_datasets_to_plot if line_dataset.x_to_y]


def make_composite_line_dataset_to_plot(self: BundleOfDatasetsToPlot) -> DatasetToPlot:
    """
    Build a single combined line dataset spanning the x values of the zone datasets.
    Generate power y values using the method get_n_second_curvefit_watts(..)
    of class RiderComputeItem(FrozenZwiftIdBase).
    """
    rider = self.rider
    fitted_line_datasets = make_fitted_line_datasets_to_plot(
        self, CurveSamplingEnum.AT_RAW_SAMPLE_POINTS, CurveXRangeEnum.EACH_CURVE_WITHIN_ITS_OWN_ZONE
    )
    if not fitted_line_datasets:
        raise AlertMessageError(f"Rider {rider.name} has no raw data points from which to build a composite curve.")
    aggregate_x_values = np.concatenate([line_dataset.x_values for line_dataset in fitted_line_datasets])

    x_values = np.linspace(
        start=max(1, aggregate_x_values.min()),
        stop=aggregate_x_values.max(),
        num=500,
    )
    y_values = np.array([rider.get_n_second_curvefit_watts(x) for x in x_values], dtype=float)
    label = (
        f"Composite curve: {round(rider.get_n_second_curvefit_watts(15))} "
        f"{round(rider.get_n_second_curvefit_watts(300))} "
        f"{round(rider.get_n_second_curvefit_watts(3600))}w (15s-5min-60min)"
    )
    # fmt: off
    return DatasetToPlot(
        fitted_curve_kind = FittedCurveKindEnum.COMPOSITE,
        label             = label,
        color            = ColorEnum.COMPOSITE,
        plot_kind         = PlotKindEnum.LINE,
        x_to_y            = DatasetToPlot.zip_x_to_y(x_values, y_values),
    )
    # fmt: on


def plot_dataset(dataset: DatasetToPlot, label: str | None = None) -> None:
    """Draw one dataset on the current matplotlib axes as a line or scatter plot, per its plot_kind."""
    label = dataset.label if label is None else label
    match dataset.plot_kind:
        case PlotKindEnum.LINE:
            plt.plot(dataset.x_values, dataset.y_values, color=dataset.color.value, label=label)
        case PlotKindEnum.SCATTER:
            plt.scatter(dataset.x_values, dataset.y_values, color=dataset.color.value, label=label)
        case _:
            raise ValueError("PlotKindEnum value not recognized. This is a coding error.")


def plot_chart_of_line_datasets_for_list_of_riders(
    chart_title: str,
    dict_of_datasets_to_plot: dict[str, list[DatasetToPlot]],
    must_show_x_axis_in_seconds: bool = False,
) -> None:
    """
    Plot the given line datasets of several riders on one chart for side-by-side visual
    comparison. One color per rider; where a rider has more than one dataset, each
    dataset gets its own line style. Raw scatter data is omitted to keep the chart readable.

    Args:
        chart_title: Title of the chart.
        dict_of_datasets_to_plot: The line datasets to draw for each rider, keyed by rider nick name.
        must_show_x_axis_in_seconds: If True, the x axis is in seconds with a tick every 30 seconds;
            otherwise it is in minutes.
    """
    # matplotlib's default color cycle has 10 colors; riders beyond that reuse colors
    color_cycle = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    line_styles = ["-", "--", ":", "-."]

    _, ax = plt.subplots(figsize=(12, 7))

    max_x = 0.0
    max_y = 0.0

    for rider_idx, (rider_name, datasets) in enumerate(dict_of_datasets_to_plot.items()):
        color = color_cycle[rider_idx % len(color_cycle)]
        for dataset_idx, dataset in enumerate(datasets):
            ax.plot(
                dataset.x_values,
                dataset.y_values,
                color=color,
                linestyle=line_styles[dataset_idx % len(line_styles)],
                linewidth=2 if dataset_idx == 0 else 1.5,
                label=f"{rider_name} | {dataset.label}",
            )
            max_x = max(max_x, float(np.max(dataset.x_values)))
            max_y = max(max_y, float(np.max(dataset.y_values)))

    ax.set_xlim(0, max_x * 1.05)
    ax.set_ylim(0, max_y * 1.05)

    if must_show_x_axis_in_seconds:
        set_x_axis_units_ticks(ax, int(max_x), interval_units=30)
        ax.set_xlabel("Duration (seconds)")
    else:
        set_x_axis_seconds_in_minute_ticks(ax, int(max_x))
        ax.set_xlabel("Duration (minutes)")
    set_y_axis_units_ticks(ax, int(max_y))

    ax.set_ylabel(f"ZwiftPower {SELECTED_ZWIFTPOWER_GRAPH_WINDOW_KEY}-best graph (Watts)")
    ax.set_title(chart_title)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, loc="upper right")

    plt.tight_layout()
    plt.show()
