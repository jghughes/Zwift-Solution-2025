from dataclasses import dataclass, field

from critical_power_curve_fit_item import CriticalPowerCurveFitItem
from endurance_decay_curve_fit_item import EnduranceDecayCurveFitItem
from sprint_fatigue_curve_fit_item import SprintFatigueCurveFitItem


@dataclass
class CurveFittingResultItem:
    zwift_id: str = ""
    sprint_fatigue_curve_fit: SprintFatigueCurveFitItem = field(default_factory=SprintFatigueCurveFitItem)
    cp_w_prime_curve_fit: CriticalPowerCurveFitItem = field(default_factory=CriticalPowerCurveFitItem)
    decay_curve_fit: EnduranceDecayCurveFitItem = field(default_factory=EnduranceDecayCurveFitItem)
    when_curves_fitted: str = ""
