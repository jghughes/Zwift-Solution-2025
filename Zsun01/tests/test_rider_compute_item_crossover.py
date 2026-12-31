import itertools
from dataclasses import replace

import pytest

from physics_and_modelling_constants import PEAK_WATTS_CLAMP_ZONE_X_ORD, SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD
from rider_compute_item import RiderComputeItem


def _make_rider(**overrides: object) -> RiderComputeItem:
    # fmt: off
    rider = RiderComputeItem(
        zwift_id                        = "1",
        name                            = "tony",
        sprint_curve_p_max_watts        = 1000.0,
        sprint_curve_p_vo2max_watts = 600.0,
        sprint_curve_tau_seconds    = 10.0,
        cp_w_prime_curve_critical_power_watts = 300.0,
        cp_w_prime_curve_w_prime_joules       = 10_000.0,
        sprint_curve_is_recommended     = True,
        cp_w_prime_curve_is_recommended = True,
    )
    # fmt: on
    return replace(rider, **overrides)  # type: ignore[arg-type]


def test_composite_hands_over_from_sprint_to_cp_at_the_fixed_handover() -> None:
    rider = _make_rider()

    handover = SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD
    just_before = handover - 0.5
    just_after = handover + 0.5

    assert rider.get_n_second_curvefit_watts(just_before) == pytest.approx(rider.get_sprint_watts(just_before))
    assert rider.get_n_second_curvefit_watts(handover) == pytest.approx(rider.get_sprint_watts(handover))
    assert rider.get_n_second_curvefit_watts(just_after) == pytest.approx(
        min(rider.get_cp_w_prime_watts(just_after), rider.get_sprint_watts(handover))
    )


def test_composite_is_continuous_and_never_rises_across_the_handover() -> None:
    rider = _make_rider()

    watts = [rider.get_n_second_curvefit_watts(seconds) for seconds in range(5, 121)]

    assert all(later <= earlier + 1e-6 for earlier, later in itertools.pairwise(watts))


def test_composite_uses_cp_w_prime_when_sprint_curve_is_not_recommended() -> None:
    rider = _make_rider(sprint_curve_is_recommended=False)

    assert rider.get_n_second_curvefit_watts(10.0) == pytest.approx(rider.get_cp_w_prime_watts(10.0))


def test_composite_clamps_durations_shorter_than_the_clamp_zone() -> None:
    rider = _make_rider()

    assert rider.get_n_second_curvefit_watts(1.0) == pytest.approx(rider.get_sprint_watts(PEAK_WATTS_CLAMP_ZONE_X_ORD))


def test_delta_at_transition_is_measured_at_fixed_handover() -> None:
    rider = _make_rider()

    expected = rider.get_sprint_watts(SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD) - rider.get_cp_w_prime_watts(
        SPRINT_TO_CP_W_PRIME_HANDOVER_X_ORD
    )

    assert rider.get_delta_watts_at_sprint_to_cp_w_prime_boundary() == pytest.approx(expected)
