from dataclasses import dataclass
from enum import Enum

from drawable_curve_to_plot import DrawableCurveToPlot
from rider_compute_item import RiderComputeItem


class PortrayalEnum(Enum):
    RAW_POINTS = "raw_points"  # each drawable curve at the raw x values of the zone it was fitted to
    SMOOTH = "smooth"  # each drawable curve smooth, only across the x range of its own zone
    FULL_RANGE = "full_range"  # all three drawable curves smooth, across one shared x range


@dataclass(frozen=True)
class BundleOfDrawableCurvesToPlot:
    """A rider's fitted curves with the raw sample points they were fitted to, and the means to make drawable curves from them.

    In sprint_curve, cp_w_prime_curve and endurance_curve, x_ordinates and y_ordinates are the raw sample
    points of the zone, and label is the label of the fitted line to draw through them. ttt_proxies_curve and
    bespoke_curve are standalone coordinates with no fitted curve (FittedModelEnum.NONE).
    """

    rider: RiderComputeItem
    sprint_curve: DrawableCurveToPlot
    cp_w_prime_curve: DrawableCurveToPlot
    endurance_curve: DrawableCurveToPlot
    ttt_proxies_curve: DrawableCurveToPlot
    bespoke_curve: DrawableCurveToPlot
