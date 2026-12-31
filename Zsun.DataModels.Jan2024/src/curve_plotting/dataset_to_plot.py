from collections.abc import Sequence
from dataclasses import dataclass, field
from enum import Enum

import numpy as np
from numpy.typing import NDArray


class ColourEnum(Enum):
    COMPOSITE = "black"
    SPRINT = "red"
    CP_W_PRIME = "orange"
    BESPOKE = "green"
    ENDURANCE = "grey"
    TTT_PULL_REPEATABLE_WATTS_DOTS = "blue"


class FittedModelEnum(Enum):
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
    """One dataset ready to plot: its x-y coordinates, label, colour and the kind of plot to draw."""

    fitted_model_enum: FittedModelEnum  # which model: sprint, cp_w_prime, endurance, composite, or none
    label: str = ""
    colour: ColourEnum = ColourEnum.COMPOSITE
    plot_kind_enum: PlotKindEnum = PlotKindEnum.LINE
    x_y_ordinates: dict[float, float] = field(default_factory=dict)

    @property
    def x_ordinates(self) -> NDArray[np.float64]:
        """The x values as an array, in ascending order of x."""
        return np.array(sorted(self.x_y_ordinates), dtype=np.float64)

    @property
    def y_ordinates(self) -> NDArray[np.float64]:
        """The y values as an array, in ascending order of x so that each y pairs with its x in x_ordinates."""
        return np.array([self.x_y_ordinates[x] for x in sorted(self.x_y_ordinates)], dtype=np.float64)

    @staticmethod
    def zip_x_y_ordinates(
        x_ordinates: Sequence[float] | NDArray[np.float64], y_ordinates: Sequence[float] | NDArray[np.float64]
    ) -> dict[float, float]:
        """Pair equal-length x and y ordinates into the dict form of x_y_ordinates."""
        return {float(x): float(y) for x, y in zip(x_ordinates, y_ordinates, strict=True)}
