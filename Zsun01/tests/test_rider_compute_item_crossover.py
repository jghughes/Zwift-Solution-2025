import itertools
import math
from dataclasses import replace

import pytest

from constants import PEAK_WATTS_CLAMP_ZONE_X_ORD, SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD
from rider_compute_item import RiderComputeItem


def _make_rider(**overrides: object) -> RiderComputeItem:
    rider = RiderComputeItem(
        zwift_id="1",
        name="tony",
        jgh_sprint_curve_p_max_watts=1000.0,
        jgh_sprint_curve_p_vo2max_watts=600.0,
        jgh_sprint_curve_tau_seconds=10.0,
        jgh_cp_w_prime_curve_cp_watts=300.0,
        jgh_cp_w_prime_curve_w_joules=10_000.0,
        sprint_curve_is_recommended=True,
        cp_w_prime_curve_is_recommended=True,
    )
    return replace(rider, **overrides)  # type: ignore[arg-type]


def _intersection_seconds(rider: RiderComputeItem) -> float:
    # The sprint curve is below the CP/W' curve at short durations and above it at long ones: bisect the sign change
    low, high = 1.0, 360.0
    for _ in range(100):
        middle = (low + high) / 2.0
        if rider.get_sprint_watts(middle) < rider.get_cp_wprime_watts(middle):
            low = middle
        else:
            high = middle
    return (low + high) / 2.0


def test_crossover_falls_back_to_fixed_handover_when_no_intersection_recorded() -> None:
    rider = _make_rider()

    assert rider.get_sprint_to_cp_wprime_crossover_seconds() == SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD


@pytest.mark.parametrize("bad_value", [0.0, -5.0, math.nan, math.inf])
def test_crossover_ignores_unusable_intersection(bad_value: float) -> None:
    rider = _make_rider(jgh_sprint_curve_intersection_with_cp_w_prime_curve_seconds=bad_value)

    assert rider.get_sprint_to_cp_wprime_crossover_seconds() == SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD


def test_crossover_uses_recorded_intersection() -> None:
    rider = _make_rider(jgh_sprint_curve_intersection_with_cp_w_prime_curve_seconds=22.5)

    assert rider.get_sprint_to_cp_wprime_crossover_seconds() == 22.5


def test_composite_hands_over_from_sprint_to_cp_at_the_intersection() -> None:
    rider = _make_rider()
    crossover = _intersection_seconds(rider)
    assert PEAK_WATTS_CLAMP_ZONE_X_ORD < crossover < SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD * 1.5
    rider = replace(rider, jgh_sprint_curve_intersection_with_cp_w_prime_curve_seconds=crossover)

    just_before = crossover - 0.5
    just_after = crossover + 0.5

    assert rider.get_n_second_curvefit_watts(just_before) == pytest.approx(rider.get_sprint_watts(just_before))
    assert rider.get_n_second_curvefit_watts(just_after) == pytest.approx(rider.get_cp_wprime_watts(just_after))
    assert rider.get_n_second_curvefit_watts(crossover) == pytest.approx(rider.get_sprint_watts(crossover))
    assert rider.get_n_second_curvefit_watts(crossover) == pytest.approx(rider.get_cp_wprime_watts(crossover))


def test_composite_is_continuous_and_never_rises_across_the_crossover() -> None:
    rider = _make_rider()
    rider = replace(rider, jgh_sprint_curve_intersection_with_cp_w_prime_curve_seconds=_intersection_seconds(rider))

    watts = [rider.get_n_second_curvefit_watts(seconds) for seconds in range(5, 121)]

    assert all(later <= earlier + 1e-6 for earlier, later in itertools.pairwise(watts))


def test_composite_does_not_use_sprint_curve_after_an_early_intersection() -> None:
    rider = _make_rider(jgh_sprint_curve_intersection_with_cp_w_prime_curve_seconds=12.0)

    # 20 s is before the fixed 30 s handover but after the intersection, so the CP/W' curve applies
    assert rider.get_n_second_curvefit_watts(20.0) == pytest.approx(rider.get_cp_wprime_watts(20.0))


def test_composite_uses_sprint_curve_after_30_seconds_when_the_intersection_is_later() -> None:
    rider = _make_rider(jgh_sprint_curve_intersection_with_cp_w_prime_curve_seconds=40.0)

    assert rider.get_n_second_curvefit_watts(35.0) == pytest.approx(rider.get_sprint_watts(35.0))
    assert rider.get_n_second_curvefit_watts(45.0) == pytest.approx(rider.get_cp_wprime_watts(45.0))


def test_composite_uses_cp_wprime_when_sprint_curve_is_not_recommended() -> None:
    rider = _make_rider(
        sprint_curve_is_recommended=False,
        jgh_sprint_curve_intersection_with_cp_w_prime_curve_seconds=40.0,
    )

    assert rider.get_n_second_curvefit_watts(10.0) == pytest.approx(rider.get_cp_wprime_watts(10.0))


def test_composite_uses_cp_wprime_when_intersection_is_shorter_than_the_shortest_curve_duration() -> None:
    rider = _make_rider(jgh_sprint_curve_intersection_with_cp_w_prime_curve_seconds=3.0)

    assert rider.get_n_second_curvefit_watts(1.0) == pytest.approx(
        rider.get_cp_wprime_watts(PEAK_WATTS_CLAMP_ZONE_X_ORD)
    )


def test_composite_falls_back_to_fixed_handover_for_legacy_riders() -> None:
    rider = _make_rider()

    assert rider.get_n_second_curvefit_watts(SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD) == pytest.approx(
        rider.get_sprint_watts(SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD)
    )
    assert rider.get_n_second_curvefit_watts(SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD + 1) == pytest.approx(
        rider.get_cp_wprime_watts(SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD + 1)
    )


def test_delta_at_transition_is_measured_at_fixed_handover_even_when_an_intersection_is_recorded() -> None:
    rider = _make_rider()
    rider = replace(rider, jgh_sprint_curve_intersection_with_cp_w_prime_curve_seconds=_intersection_seconds(rider))

    expected = rider.get_sprint_watts(SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD) - rider.get_cp_wprime_watts(
        SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD
    )

    assert rider.get_delta_at_transition_from_sprint_to_cp_wprime_watts() == pytest.approx(expected)


def test_delta_at_transition_without_intersection_is_measured_at_fixed_handover() -> None:
    rider = _make_rider()

    expected = rider.get_sprint_watts(SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD) - rider.get_cp_wprime_watts(
        SPRINT_TO_CP_WPRIME_HANDOVER_X_ORD
    )

    assert rider.get_delta_at_transition_from_sprint_to_cp_wprime_watts() == pytest.approx(expected)


def test_intersection_is_persisted_in_data_transfer_object() -> None:
    rider = _make_rider(jgh_sprint_curve_intersection_with_cp_w_prime_curve_seconds=27.25)

    round_tripped = RiderComputeItem.from_dataTransferObject(RiderComputeItem.to_dataTransferObject(rider))

    assert round_tripped.jgh_sprint_curve_intersection_with_cp_w_prime_curve_seconds == 27.25
