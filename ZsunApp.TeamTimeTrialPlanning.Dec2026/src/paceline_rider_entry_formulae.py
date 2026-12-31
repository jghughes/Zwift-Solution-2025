from dataclasses import replace

from paceline_constants import ALLOWED_PULL_DURATIONS_SECONDS
from rider_compute_item import RiderComputeItem


def with_paceline_repeat_entry_indexes_assigned_to_repeated_riders(
    riders: list[RiderComputeItem],
) -> list[RiderComputeItem]:
    """
    Returns the riders in the same order, with each repeat of a rider given a distinct paceline_repeat_entry_index
    (1, 2, ...) and a display name suffix, e.g. 'tony_chang (2)'. A rider's first entry is
    returned unchanged. This makes each repeat a distinct dictionary key.
    """
    entries_seen_per_zwift_id: dict[str, int] = {}
    answer: list[RiderComputeItem] = []
    for rider in riders:
        paceline_repeat_entry_index = entries_seen_per_zwift_id.get(rider.zwift_id, 0)
        entries_seen_per_zwift_id[rider.zwift_id] = paceline_repeat_entry_index + 1
        if paceline_repeat_entry_index == 0:
            answer.append(rider)
        else:
            answer.append(
                replace(
                    rider,
                    paceline_repeat_entry_index=paceline_repeat_entry_index,
                    name=f"{rider.name} ({paceline_repeat_entry_index + 1})",
                )
            )
    return answer


def get_repeatable_pull_watts(rider: RiderComputeItem, seconds: float) -> float:
    """
    The watts the rider can repeat on every pull of the given duration in a rotating paceline.
    A pull is far shorter than a rider's all-out effort of that length because the rider must recover in the
    paceline and then pull again, so each pull duration is mapped to the rider's curve-fitted watts for a
    longer duration (for example a 30 second pull uses the 3.5 minute watts).
    """

    if seconds not in ALLOWED_PULL_DURATIONS_SECONDS:
        raise ValueError(
            f"Error calculating repeatable_pull_watts: Invalid value. {seconds} seconds is not one of the permissable values {ALLOWED_PULL_DURATIONS_SECONDS} seconds."
        )
    if seconds == 0:
        permissable_watts = 0.0  # a rider who takes no pull
    elif seconds == 30:
        permissable_watts = rider.get_repeatable_30sec_pull_watts()
    elif seconds == 60:
        permissable_watts = rider.get_repeatable_1_minute_pull_watts()
    elif seconds == 120:
        permissable_watts = rider.get_repeatable_2_minute_pull_watts()
    elif seconds == 180:
        permissable_watts = rider.get_repeatable_3_minute_pull_watts()
    elif seconds == 240:
        permissable_watts = rider.get_repeatable_4_minute_pull_watts()
    else:
        raise ValueError(
            f"Error calculating repeatable_pull_watts: no repeatable watts are defined for {seconds} seconds. "
            "Add a branch here when adding a value to ALLOWED_PULL_DURATIONS_SECONDS."
        )

    return permissable_watts
