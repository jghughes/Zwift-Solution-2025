from dataclasses import dataclass, field

from fitted_cp_w_prime_curve_item import FittedCpWPrimeCurveItem
from fitted_endurance_curve_item import FittedEnduranceCurveItem
from fitted_sprint_curve_item import FittedSprintCurveItem
from number_and_time_formatting import (
    get_current_utc_iso8601_timestamp,
)


@dataclass
class BundleOfFittedCurvesItem:
    zwift_id: str = ""
    fitted_sprint_curve: FittedSprintCurveItem = field(default_factory=FittedSprintCurveItem)
    fitted_cp_w_prime_curve: FittedCpWPrimeCurveItem = field(default_factory=FittedCpWPrimeCurveItem)
    fitted_endurance_curve: FittedEnduranceCurveItem = field(default_factory=FittedEnduranceCurveItem)
    when_curves_fitted: str = ""


def build_bundle_of_fitted_curves_item(
    zwift_id: str,
    fitted_sprint_curve: FittedSprintCurveItem,
    fitted_cp_w_prime_curve: FittedCpWPrimeCurveItem,
    fitted_endurance_curve: FittedEnduranceCurveItem,
) -> BundleOfFittedCurvesItem:
    # fmt: off
    answer = BundleOfFittedCurvesItem(
        zwift_id                = zwift_id,
        fitted_sprint_curve     = fitted_sprint_curve,
        fitted_cp_w_prime_curve = fitted_cp_w_prime_curve,
        fitted_endurance_curve  = fitted_endurance_curve,
        when_curves_fitted      = get_current_utc_iso8601_timestamp(),
    )
    # fmt: on
    return answer
