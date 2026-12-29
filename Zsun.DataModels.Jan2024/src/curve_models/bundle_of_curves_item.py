from dataclasses import dataclass, field

from cp_wprime_curve_item import CpWprimeCurveItem
from endurance_curve_item import EnduranceCurveItem
from jgh_formatting import (
    get_current_utc_iso8601_timestamp,
)
from sprint_curve_item import SprintCurveItem


@dataclass
class BundleOfCurvesItem:
    zwift_id: str = ""
    fitted_sprint_curve: SprintCurveItem = field(default_factory=SprintCurveItem)
    fitted_cp_w_prime_curve: CpWprimeCurveItem = field(default_factory=CpWprimeCurveItem)
    fitted_endurance_curve: EnduranceCurveItem = field(default_factory=EnduranceCurveItem)
    when_curves_fitted: str = ""


def build_BundleOfCurvesItem(
    zwift_id: str,
    fitted_sprint_curve: SprintCurveItem,
    fitted_cp_w_prime_curve: CpWprimeCurveItem,
    fitted_endurance_curve: EnduranceCurveItem,
) -> BundleOfCurvesItem:
    # fmt: off
    answer = BundleOfCurvesItem(
        zwift_id                = zwift_id,
        fitted_sprint_curve     = fitted_sprint_curve,
        fitted_cp_w_prime_curve = fitted_cp_w_prime_curve,
        fitted_endurance_curve  = fitted_endurance_curve,
        when_curves_fitted      = get_current_utc_iso8601_timestamp(),
    )
    # fmt: on
    return answer
