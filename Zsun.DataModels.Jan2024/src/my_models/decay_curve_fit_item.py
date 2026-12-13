from dataclasses import dataclass, field


@dataclass
class DecayCurveFitItem:
    coefficient: float = 0.0
    exponent: float = 0.0
    r2: float = 0.0
    rmse: float = 0.0
    actual_and_predicted_watts: dict[int, tuple[float, float]] = field(default_factory=dict)
