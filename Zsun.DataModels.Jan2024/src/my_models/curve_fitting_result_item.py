from dataclasses import dataclass, field

from critical_power_curve_fit_item import CriticalPowerCurveFitItem
from decay_curve_fit_item import DecayCurveFitItem
from sprint_fatigue_curve_fit_item import SprintFatigueCurveFitItem


@dataclass
class CurveFittingResultItem:
    zwift_id: str = ""  # Zwift ID of the rider
    sprint_fatigue_curve_fit: SprintFatigueCurveFitItem = field(default_factory=SprintFatigueCurveFitItem)
    cp_w_prime_curve_fit: CriticalPowerCurveFitItem = field(default_factory=CriticalPowerCurveFitItem)
    decay_curve_fit: DecayCurveFitItem = field(default_factory=DecayCurveFitItem)
    when_curves_fitted: str = ""  # Timestamp indicating when the models were fitted
