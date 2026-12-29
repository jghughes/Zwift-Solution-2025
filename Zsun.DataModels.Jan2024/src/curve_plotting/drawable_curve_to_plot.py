from dataclasses import dataclass, field
from enum import Enum

import numpy as np
from numpy.typing import NDArray


class ColourEnum(Enum):
    COMPOSITE = "black"
    SPRINT = "red"
    CP_WPRIME = "orange"
    BESPOKE = "green"
    ENDURANCE = "grey"
    TTT_PULL_PROXY_DOTS = "blue"


class FittedModelEnum(Enum):
    NONE = "none"  # standalone coordinates with no fitted curve
    COMPOSITE = "composite"
    SPRINT = "sprint"
    CP_WPRIME = "cp_w_prime"
    ENDURANCE = "endurance"


@dataclass(frozen=True)
class DrawableCurveToPlot:
    """One line ready to plot: its x and y values, label and colour."""

    fitted_model_enum: FittedModelEnum  # which model: sprint, cp_w_prime, endurance, composite, or none
    label: str = ""
    # style: PortrayalEnum = PortrayalEnum.SMOOTH
    colour: ColourEnum = ColourEnum.COMPOSITE
    x_ordinates: NDArray[np.float64] = field(default_factory=lambda: np.array([], dtype=np.float64))
    y_ordinates: NDArray[np.float64] = field(default_factory=lambda: np.array([], dtype=np.float64))
