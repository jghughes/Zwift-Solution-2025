import pytest

from paceline_modelling_items import PacelineIngredientsItem
from paceline_rotation_planning_formulae import (
    generate_all_suitable_paceline_rotation_sequences_in_the_search_space,
    order_paceline_by_desired_order_of_riders,
    select_n_riders_at_the_top_of_the_list,
)
from rider_compute_item import RiderComputeItem
from zwift_id_base import lookup_items_by_zwift_id


def _make_rider(zwift_id: str, name: str, weight_kg: float, zftp_watts: float) -> RiderComputeItem:
    # fmt: off
    return RiderComputeItem(
        zwift_id                        = zwift_id,
        name                            = name,
        weight_kg                       = weight_kg,
        height_cm                       = 180.0,
        zwiftpower_ftp_watts            = zftp_watts,
        sprint_curve_p_max_watts        = 900.0,
        sprint_curve_p_vo2max_watts = 500.0,
        sprint_curve_tau_seconds    = 10.0,
        cp_w_prime_curve_critical_power_watts = zftp_watts,
        cp_w_prime_curve_w_prime_joules       = 20_000.0,
        endurance_curve_coefficient = zftp_watts * 1.3,
        endurance_curve_exponent    = -0.07,
    )
    # fmt: on


TONY = _make_rider("1", "tony", 70.0, 300.0)
BOB = _make_rider("2", "bob", 75.0, 250.0)
AL = _make_rider("3", "al", 80.0, 220.0)


def _make_ingredients(riders: list[RiderComputeItem]) -> PacelineIngredientsItem:
    # fmt: off
    return PacelineIngredientsItem(
        riders_list                   = riders,
        pull_speeds_kph               = [1.0] * len(riders),
        max_exertion_intensity_factor = 1.0,
        pull_durations_seconds        = [30.0, 60.0],
        slope_percent                 = 0.0,
    )
    # fmt: on


def test_paceline_repeat_entry_index_defaults_to_zero() -> None:
    assert TONY.paceline_repeat_entry_index == 0


def test_with_slots_assigned_leaves_riders_without_repeats_unchanged() -> None:
    riders = [TONY, BOB, AL]

    result = RiderComputeItem.with_paceline_repeat_entry_indexes_assigned_to_repeated_riders(riders)

    assert result == riders
    assert all(rider.paceline_repeat_entry_index == 0 for rider in result)


def test_with_slots_assigned_numbers_repeats_and_preserves_order() -> None:
    result = RiderComputeItem.with_paceline_repeat_entry_indexes_assigned_to_repeated_riders(
        [TONY, BOB, TONY, AL, TONY, BOB]
    )

    assert [rider.zwift_id for rider in result] == ["1", "2", "1", "3", "1", "2"]
    assert [rider.paceline_repeat_entry_index for rider in result] == [0, 0, 1, 0, 2, 1]
    assert [rider.name for rider in result] == ["tony", "bob", "tony (2)", "al", "tony (3)", "bob (2)"]


def test_with_slots_assigned_makes_every_repeat_a_distinct_key() -> None:
    result = RiderComputeItem.with_paceline_repeat_entry_indexes_assigned_to_repeated_riders([TONY, TONY, TONY])

    assert len(set(result)) == 3
    assert len(dict.fromkeys(result)) == 3


def test_with_slots_assigned_does_not_modify_the_input_riders() -> None:
    RiderComputeItem.with_paceline_repeat_entry_indexes_assigned_to_repeated_riders([TONY, TONY])

    assert TONY.paceline_repeat_entry_index == 0
    assert TONY.name == "tony"


def test_with_slots_assigned_handles_empty_list() -> None:
    assert RiderComputeItem.with_paceline_repeat_entry_indexes_assigned_to_repeated_riders([]) == []


def test_slot_is_persisted_in_data_transfer_object() -> None:
    repeat = RiderComputeItem.with_paceline_repeat_entry_indexes_assigned_to_repeated_riders([TONY, TONY])[1]

    round_tripped = RiderComputeItem.from_dataTransferObject(RiderComputeItem.to_dataTransferObject(repeat))

    assert round_tripped.paceline_repeat_entry_index == 1
    assert round_tripped.name == "tony (2)"


def test_lookup_preserves_repeated_ids_in_roster_order() -> None:
    mapping = {"1": TONY, "2": BOB, "3": AL}

    result = lookup_items_by_zwift_id(["1", "2", "1", "3", "1"], mapping, RiderComputeItem)

    assert [rider.zwift_id for rider in result] == ["1", "2", "1", "3", "1"]


def test_lookup_skips_unknown_ids() -> None:
    result = lookup_items_by_zwift_id(["1", "999", "1"], {"1": TONY}, RiderComputeItem)

    assert [rider.zwift_id for rider in result] == ["1", "1"]


def test_ordering_and_top_n_selection_keep_all_repeats() -> None:
    team = RiderComputeItem.with_paceline_repeat_entry_indexes_assigned_to_repeated_riders(
        [TONY, BOB, TONY, AL, TONY, BOB]
    )

    ordered = order_paceline_by_desired_order_of_riders(team)
    top_five = select_n_riders_at_the_top_of_the_list(ordered, 5)

    assert [rider.name for rider in ordered] == ["tony", "tony (2)", "tony (3)", "bob", "bob (2)", "al"]
    assert len(set(ordered)) == 6
    assert [rider.name for rider in top_five] == ["tony", "tony (2)", "tony (3)", "bob", "bob (2)"]


def test_rotation_sequences_accept_repeats_that_have_slots() -> None:
    team = RiderComputeItem.with_paceline_repeat_entry_indexes_assigned_to_repeated_riders([TONY, TONY, BOB])

    sequences = generate_all_suitable_paceline_rotation_sequences_in_the_search_space(_make_ingredients(team))

    assert sequences.shape[1] == 3
    assert sequences.shape[0] > 0


def test_rotation_sequences_reject_repeats_without_slots() -> None:
    with pytest.raises(ValueError, match="paceline_repeat_entry_index"):
        generate_all_suitable_paceline_rotation_sequences_in_the_search_space(_make_ingredients([TONY, TONY, BOB]))
