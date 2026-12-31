from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import Enum

import numpy as np
from numpy.typing import NDArray


class ColorEnum(Enum):
    COMPOSITE = "black"
    SPRINT = "red"
    CP_W_PRIME = "orange"
    BESPOKE = "green"
    ENDURANCE = "gray"
    TEAM_TIME_TRIAL_PULL_REPEATABLE_WATTS_DOTS = "blue"


class FittedCurveKindEnum(Enum):
    NONE = "none"  # standalone coordinates with no fitted curve
    COMPOSITE = "composite"
    SPRINT = "sprint"
    CP_W_PRIME = "cp_w_prime"
    ENDURANCE = "endurance"


class PlotKindEnum(Enum):
    LINE = "line"  # drawn with matplotlib plot(..)
    SCATTER = "scatter"  # drawn with matplotlib scatter(..)


@dataclass(frozen=True)
class DatasetToPlot:
    """One dataset ready to plot: its x-y coordinates, label, color and the kind of plot to draw."""

    fitted_curve_kind: FittedCurveKindEnum  # which model: sprint, cp_w_prime, endurance, composite, or none
    label: str = ""
    color: ColorEnum = ColorEnum.COMPOSITE
    plot_kind: PlotKindEnum = PlotKindEnum.LINE
    x_to_y: dict[float, float] = field(default_factory=dict)

    @property
    def x_values(self) -> NDArray[np.float64]:
        """The x values as an array, in ascending order of x."""
        return np.array(sorted(self.x_to_y), dtype=np.float64)

    @property
    def y_values(self) -> NDArray[np.float64]:
        """The y values as an array, in ascending order of x so that each y pairs with its x in x_values."""
        return np.array([self.x_to_y[x] for x in sorted(self.x_to_y)], dtype=np.float64)

    @staticmethod
    def zip_x_to_y(
        x_values: Sequence[float] | NDArray[np.float64], y_values: Sequence[float] | NDArray[np.float64]
    ) -> dict[float, float]:
        """Pair equal-length x values and y values into the dict form of x_to_y."""
        return {float(x): float(y) for x, y in zip(x_values, y_values, strict=True)}
