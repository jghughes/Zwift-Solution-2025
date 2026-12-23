from dataclasses import dataclass, field

from cp_wprime_curve_item import CpWprimeCurveItem
from endurance_curve_item import EnduranceCurveItem
from sprint_curve_item import SprintCurveItem


@dataclass
class CurveFittingResultItem:
    zwift_id: str = ""
    fitted_sprint_curve: SprintCurveItem = field(default_factory=SprintCurveItem)
    fitted_cp_w_prime_curve: CpWprimeCurveItem = field(default_factory=CpWprimeCurveItem)
    fitted_endurance_curve: EnduranceCurveItem = field(default_factory=EnduranceCurveItem)
    when_curves_fitted: str = ""
