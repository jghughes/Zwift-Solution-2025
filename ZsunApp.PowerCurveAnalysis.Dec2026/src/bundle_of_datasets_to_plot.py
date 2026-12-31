from dataclasses import dataclass
from enum import Enum

from dataset_to_plot import DatasetToPlot
from rider_compute_item import RiderComputeItem


class PortrayalEnum(Enum):
    RAW_POINTS = "raw_points"  # each line dataset at the raw x values of the zone it was fitted to
    SMOOTH = "smooth"  # each line dataset smooth, only across the x range of its own zone
    FULL_RANGE = "full_range"  # all three line datasets smooth, across one shared x range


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
