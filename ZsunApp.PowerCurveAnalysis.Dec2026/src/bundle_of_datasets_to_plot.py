from dataclasses import dataclass
from enum import Enum

from dataset_to_plot import DatasetToPlot
from rider_compute_item import RiderComputeItem


class CurveSamplingEnum(Enum):
    """At which x values a fitted curve is evaluated to make a line dataset."""

    AT_RAW_SAMPLE_POINTS = "at_raw_sample_points"  # only at the x values of the raw samples the curve was fitted to
    EVENLY_SPACED = "evenly_spaced"  # at evenly spaced x values, which draws a smooth line


class CurveXRangeEnum(Enum):
    """Which stretch of the x axis a fitted curve covers when it is drawn."""

    EACH_CURVE_WITHIN_ITS_OWN_ZONE = (
        "each_curve_within_its_own_zone"  # sprint, cp_w_prime and endurance each cover only their own zone
    )
    ONE_SHARED_RANGE_FOR_ALL_CURVES = "one_shared_range_for_all_curves"  # all three curves cover the same x range


@dataclass(frozen=True)
class BundleOfDatasetsToPlot:
    """A rider's fitted curves with the raw sample points they were fitted to, and the means to make line datasets from them.

    In sprint_dataset, cp_w_prime_dataset and endurance_dataset, x_to_y holds the raw sample
    points of the zone, and label is the label of the fitted line to draw through them. team_time_trial_pull_watts_dataset and
    bespoke_dataset are standalone coordinates with no fitted curve (FittedCurveKindEnum.NONE).
    """

    rider: RiderComputeItem
    sprint_dataset: DatasetToPlot
    cp_w_prime_dataset: DatasetToPlot
    endurance_dataset: DatasetToPlot
    team_time_trial_pull_watts_dataset: DatasetToPlot
    bespoke_dataset: DatasetToPlot
