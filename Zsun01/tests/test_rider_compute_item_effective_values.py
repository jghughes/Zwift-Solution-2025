import math

import pytest

from physics_and_modelling_constants import DEFAULT_RIDER_HEIGHT_CM, DEFAULT_RIDER_MASS_KG
from rider_compute_item import RiderComputeItem
from rider_speed_power_formulae import calculate_rider_kph_from_watts


@pytest.mark.parametrize("bad_value", [0.0, -5.0, math.nan, math.inf])
def test_missing_weight_and_height_fall_back_to_defaults(bad_value: float) -> None:
    rider = RiderComputeItem(zwift_id="1", name="x", weight_kg=bad_value, height_cm=bad_value)
    assert rider.get_effective_weight_kg() == DEFAULT_RIDER_MASS_KG
    assert rider.get_effective_height_cm() == DEFAULT_RIDER_HEIGHT_CM


def test_valid_weight_and_height_are_used_as_is() -> None:
    rider = RiderComputeItem(zwift_id="1", name="x", weight_kg=65.0, height_cm=168.0)
    assert rider.get_effective_weight_kg() == 65.0
    assert rider.get_effective_height_cm() == 168.0


def test_rider_with_no_height_still_gets_a_speed() -> None:
    rider = RiderComputeItem(zwift_id="1", name="x", weight_kg=0.0, height_cm=0.0)
    kph = calculate_rider_kph_from_watts(20.0, rider.get_effective_weight_kg(), rider.get_effective_height_cm(), -0.4)
    assert 0.0 < kph < 600.0
