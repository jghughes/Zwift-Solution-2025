from dataclasses import dataclass
from enum import Enum

from rider_compute_item import RiderComputeItem


class PortrayalEnum(Enum):
    RAW_POINTS = "raw_points"  # each drawable curve at the raw x values of the zone it was fitted to
    SMOOTH = "smooth"  # each drawable curve smooth, only across the x range of its own zone
    FULL_RANGE = "full_range"  # all three drawable curves smooth, across one shared x range


@dataclass(frozen=True)
class BundleOfDrawableCurvesToPlot:
    """A rider's fitted curves with the raw sample points they were fitted to, and the means to make drawable curves from them."""

    rider: RiderComputeItem
    x_ordinates_sprint: list[int]
    x_ordinates_cp_w_prime: list[int]
    x_ordinates_endurance: list[int]
    x_ordinates_ttt_proxies: list[int]
    x_ordinates_bespoke: list[int]
    y_ordinates_sprint: list[float]
    y_ordinates_cp_w_prime: list[float]
    y_ordinates_endurance: list[float]
    y_ordinates_ttt_proxies: list[float]
    y_ordinates_bespoke: list[float]
    label_sprint: str
    label_cp_w_prime: str
    label_endurance: str
    label_ttt_proxies: str
    label_bespoke: str
