from dataclasses import dataclass, field

from cp_wprime_curve_item import CpWprimeCurveItem
from endurance_curve_item import EnduranceCurveItem
from sprint_curve_item import SprintCurveFitItem


@dataclass
class CurveFittingResultItem:
    zwift_id: str = ""
    sprint_fatigue_curve_fit: SprintCurveFitItem = field(default_factory=SprintCurveFitItem)
    cp_w_prime_curve_fit: CpWprimeCurveItem = field(default_factory=CpWprimeCurveItem)
    decay_curve_fit: EnduranceCurveItem = field(default_factory=EnduranceCurveItem)
    when_curves_fitted: str = ""
