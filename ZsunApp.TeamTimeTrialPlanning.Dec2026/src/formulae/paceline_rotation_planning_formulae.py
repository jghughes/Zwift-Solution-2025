import numpy as np
from numpy.typing import NDArray

from chainable_list import ChainableList
from paceline_constants import ROTATION_SEQUENCE_UNIVERSE_SIZE_PRUNING_GOAL
from paceline_modeling_items import PacelineIngredientsItem
from rider_compute_item import RiderComputeItem

# All of these functions are called during parallel processing. Logging forbidden


def _arrange_riders_by_zwiftpower_ftp_strength(riders: list[RiderComputeItem]) -> ChainableList[RiderComputeItem]:
    """Order riders strongest first by ZwiftPower FTP w/kg, used by order_paceline_by_desired_order_of_riders."""
    sorted_riders = (
        ChainableList(riders)
        .order_by(lambda rider: rider.get_zwiftpower_ftp_wkg(), descending=True)
        .then_by(lambda rider: rider.get_repeatable_1_minute_pull_wkg(), descending=True)
        .then_by(lambda rider: rider.name.casefold())
    )
    return sorted_riders


def order_paceline_by_desired_order_of_riders(riders: list[RiderComputeItem]) -> ChainableList[RiderComputeItem]:
    """
    Reorder the list of riders to match the desired order.
    """
    return _arrange_riders_by_zwiftpower_ftp_strength(riders=riders)


def _arrange_riders_by_1_minute_strength(
    riders: list[RiderComputeItem], slope_percent: float = 0.0
) -> ChainableList[RiderComputeItem]:
    sorted_riders = (
        ChainableList(riders)
        .order_by(lambda rider: rider.get_repeatable_1_minute_pull_wkg(), descending=True)
        .then_by(lambda rider: rider.get_zwiftpower_ftp_wkg(), descending=True)
        .then_by(lambda rider: rider.name.casefold())
    )
    return sorted_riders


def _arrange_riders_by_1_minute_strength_interleaved(
    riders: list[RiderComputeItem], slope_percent: float = 0.0
) -> ChainableList[RiderComputeItem]:
    """
    Arrange the riders in an optimal order based on their strength metric.

    Riders are ranked according to their strength, from strongest to weakest.
    The strongest rider is ranked 1, and the weakest rider is ranked n.
    The strength of a rider is determined by the value returned from the
    `RiderComputeItem.get_repeatable_1_minute_pull_wkg()` method.

    To arrange the riders in optimal order, the riders are interleaved as follows:
    - The strongest rider is placed at the front (position 1).
    - The second strongest rider is placed at the back (position n).
    - The third strongest rider is placed behind the front (position 2).
    - The fourth strongest rider is placed ahead of the second strongest (position n-1).
    - This pattern continues until all riders are placed.

    Returns:
        ChainableList[RiderComputeItem]: The list of riders arranged in the optimal interleaved order.
    """
    # Step 1: Calculate the strength of each rider and sort them in descending order
    sorted_riders = (
        ChainableList(riders)
        .order_by(lambda rider: rider.get_repeatable_1_minute_pull_wkg(), descending=True)
        .then_by(lambda rider: rider.get_zwiftpower_ftp_wkg(), descending=True)
        .then_by(lambda rider: rider.name.casefold())
    )

    # Step 2: Odd positions (1st, 3rd, 5th, ...) fill from the front; even positions (2nd, 4th, 6th, ...) fill from the back
    front_riders = sorted_riders[0::2]
    back_riders = sorted_riders[1::2]
    optimal_order = front_riders + back_riders[::-1]

    return optimal_order


def select_n_riders_at_the_top_of_the_list(riders: list[RiderComputeItem], n: int) -> ChainableList[RiderComputeItem]:
    # we assume the riders have already been sorted from best to worst. we just take the top n
    return ChainableList(riders).take(n)


def prune_all_paceline_rotation_sequences_in_the_total_search_space(
    rotation_sequences_being_pruned: NDArray[np.float64], riders: list[RiderComputeItem]
) -> NDArray[np.float64]:
    """
    Efficiently prunes a large set of paceline rotation sequences (a pull duration assigned to each rider) using empirical rules
    based on rider strength, to reduce the search space for further computation.

    This function applies two main filters:
      1. No rider (except the second weakest) can have a pull duration shorter than the weakest rider's pull duration.
      2. For n in 1..12 (or up to the number of riders), no rider (except the top n-1 strongest) can have a pull
         duration longer than the nth strongest rider's pull duration.

    Filtering stops as soon as the number of remaining rotation sequences drops below the configured search space constraint.

    Args:
        rotation_sequences_being_pruned (NDArray[np.float_]):
            2D NumPy array of paceline rotation sequences, where each row holds the pull duration (seconds)
            for each rider.
        riders (list[RiderComputeItem]):
            List of rider objects, used to determine rider strength order for filtering.

    Returns:
        NDArray[np.float_]:
            The filtered 2D NumPy array of paceline rotation sequences, reduced according to empirical rules.

    Notes:
        - Filtering is only applied if the number of input sequences exceeds the search space size constraint.
        - Uses NumPy for efficient vectorized filtering.
        - Intended to improve computational performance by discarding unlikely or suboptimal sequences before
          more expensive computations are performed.
    """
    if len(rotation_sequences_being_pruned) < ROTATION_SEQUENCE_UNIVERSE_SIZE_PRUNING_GOAL + 1:
        return rotation_sequences_being_pruned

    arr: NDArray[np.float64] = rotation_sequences_being_pruned
    strengths: NDArray[np.float64] = np.array([r.get_repeatable_1_minute_pull_wkg() for r in riders])
    sorted_indices: NDArray[np.intp] = np.argsort(strengths)
    weakest_idx = sorted_indices[0]
    second_weakest_idx = sorted_indices[1] if len(sorted_indices) > 1 else None

    # Filter 1: No rider (except 2nd weakest) can have a pull shorter than the weakest
    weakest_values = arr[:, weakest_idx][:, np.newaxis]
    mask = np.ones(arr.shape[0], dtype=bool)
    for reorder_index in range(arr.shape[1]):
        if reorder_index == second_weakest_idx:
            continue
        mask &= arr[:, reorder_index] >= weakest_values[:, 0]
    arr = arr[mask]
    if len(arr) < ROTATION_SEQUENCE_UNIVERSE_SIZE_PRUNING_GOAL:
        return arr

    # Filter 2: For n in 1..12, no rider (except top n-1) can have a pull longer than the nth strongest
    strengths_desc = np.argsort(-strengths)
    for n in range(1, min(13, len(riders) + 1)):
        indices = strengths_desc[:n]
        nth_strongest_idx = strengths_desc[n - 1]
        nth_values = arr[:, nth_strongest_idx][:, np.newaxis]
        mask = np.ones(arr.shape[0], dtype=bool)
        for reorder_index in range(arr.shape[1]):
            if reorder_index in indices[:-1]:
                continue
            mask &= arr[:, reorder_index] <= nth_values[:, 0]
        arr = arr[mask]
        if len(arr) < ROTATION_SEQUENCE_UNIVERSE_SIZE_PRUNING_GOAL:
            return arr

    return arr


def generate_all_paceline_rotation_sequences_in_the_total_search_space(
    num_riders: int, allowed_pull_durations_seconds: list[float]
) -> NDArray[np.float64]:
    """
    Generate all possible assignments of pull durations to a paceline as a NumPy array.

    This function produces the Cartesian product of the allowed pull durations for each rider.
    For n riders and k allowed pull durations, it generates k^n possible rotation sequences.
    Each row in the returned array is a rotation sequence: one pull duration per rider, in paceline order.

    Six allowed pull durations and eight riders generates 6^8 = 1,679,616 possible rotation sequences.
    This is a large number, but it is manageable for the algorithm to process within
    a reasonable time frame, especially with the filtering applied later in the process.

    Args:
        num_riders (int): Number of riders in the paceline.
        allowed_pull_durations_seconds (list[float]): Allowed pull durations (in seconds).

    Returns:
        NDArray[np.float64]: All possible paceline rotation sequences as a 2D NumPy array.
    """
    # Create a meshgrid for all possible pull duration assignments
    grids: tuple[NDArray[np.float64], ...] = np.meshgrid(
        *([allowed_pull_durations_seconds] * num_riders), indexing="ij"
    )
    # Stack and reshape to get all combinations as rows
    complete_sequences: NDArray[np.float64] = np.stack(grids, axis=-1).reshape(-1, num_riders)

    return complete_sequences


def generate_all_suitable_paceline_rotation_sequences_in_the_search_space(
    paceline_ingredients: PacelineIngredientsItem,
) -> NDArray[np.float64]:
    """
    This function constructs a NumPy array of all possible permutations of assignments of pull durations to
    each and every rider in a paceline. The matrix is populated such that each rider is ultimately assigned every pull from the allowed
    set e.g. 30s, 60s, 120s etc. Basically we are generating a cross-product of all possible pull durations for all riders.
    Only those combinations are included where no riders do stronger pulls than riders who are
    stronger than them. To put it another way, for an ordered set of riders, the pull durations are non-increasing in order
    of diminishing rider strength. For this purpose, the input rider list is temporarily ordered by
    descending 1-minute strength (strongest to weakest) so that each rider does not exceed
    the pull duration of the preceding rider in the list. The rider list is restored to
    its original input order before the final output is returned.

    Args:
        paceline_ingredients (PacelineIngredientsItem):
            An object containing:
                - riders_list: List of RiderComputeItem, the riders in the paceline.
                - pull_durations_seconds: list[float], allowed pull durations (in seconds).

    Returns:
        NDArray[np.float64]: 2D NumPy array of valid paceline rotation sequences.
            Each row is a rotation sequence (length = number of riders), satisfying the
            non-increasing constraint and mapped to the ordered rider list.

    Notes:
        - The function ensures that the mapping between pull durations and riders is consistent,
          even if the input rider list is not ordered by strength.
        - Returns an empty array if input lists are empty or if no valid combinations exist.
    """
    num_riders = len(paceline_ingredients.riders_list)
    allowed_pull_durations_seconds = (
        paceline_ingredients.pull_durations_seconds
    )  # this is the normally standard sequence, but modifiable by the user

    # Error handling: Check for empty lists
    if num_riders == 0 or not allowed_pull_durations_seconds:
        return np.empty((0, num_riders), dtype=np.float64)

    # Error handling: fn to check for non-unique riders. Riders are compared by value, as they are dictionary keys downstream.
    # A rider legitimately filling more than one slot must have been given distinct paceline_repeat_entry_index values beforehand
    # by paceline_rider_entry_formulae.with_paceline_repeat_entry_indexes_assigned_to_repeated_riders
    def has_duplicates(riders_list: list[RiderComputeItem]) -> bool:
        return len(riders_list) != len(set(riders_list))

    if has_duplicates(paceline_ingredients.riders_list):
        raise ValueError(
            "Duplicate riders found in paceline_ingredients.riders_list. Repeated riders must be given distinct paceline_repeat_entry_index values, see paceline_rider_entry_formulae.with_paceline_repeat_entry_indexes_assigned_to_repeated_riders."
        )

    # Build up the universe of all sets of pulls, only including non-increasing sequences.
    # This is done by building up the sets one pull at a time, and
    # adding pulls one by one that are less than or equal to the last pull in the growing set.
    # This ensures that the final sequence of pulls in a set is non-increasing.
    rotation_sequences_being_built: list[list[float]] = [[]]
    for _ in range(num_riders):
        extended_sequences: list[list[float]] = []
        for rotation_sequence_being_built in rotation_sequences_being_built:
            for pull_duration in allowed_pull_durations_seconds:
                if rotation_sequence_being_built and pull_duration > rotation_sequence_being_built[-1]:
                    continue  # enforce non-increasing constraint
                extended_seq = [*rotation_sequence_being_built, pull_duration]
                extended_sequences.append(extended_seq)
        rotation_sequences_being_built = extended_sequences

    # --- transition: all sequences are now fully formed ---
    complete_rotation_sequences: list[list[float]] = rotation_sequences_being_built

    # Error handling: Check for empty sets
    if not complete_rotation_sequences:
        return np.empty((0, num_riders), dtype=np.float64)

    # Prepare rider lists
    input_list_of_riders = paceline_ingredients.riders_list
    riders_strongest_first = order_paceline_by_desired_order_of_riders(input_list_of_riders)

    # Error handling: Check for NaN or Inf in complete_sequences
    rotation_sequences_array = np.array(complete_rotation_sequences, dtype=np.float64)
    if np.isnan(rotation_sequences_array).any() or np.isinf(rotation_sequences_array).any():
        raise ValueError("NaN or infinite value found in rotation_sequences_array.")

    # If the order is already the same, return as is (no-op)
    riders_are_already_ordered_by_strength = all(
        ordered_rider is original_rider
        for ordered_rider, original_rider in zip(riders_strongest_first, input_list_of_riders, strict=False)
    )
    if riders_are_already_ordered_by_strength:
        return rotation_sequences_array

    # Build index map for reordering
    try:
        reorder_indices = [riders_strongest_first.index(rider) for rider in input_list_of_riders]
    except ValueError as e:
        raise ValueError("A rider in paceline_ingredients.riders_list was not found in riders_strongest_first.") from e

    # For each rotation sequence, reorder the pull durations to match the original input order of riders
    sequences_in_original_order = [
        [rotation_sequence[reorder_index] for reorder_index in reorder_indices]
        for rotation_sequence in rotation_sequences_array
    ]
    return np.array(sequences_in_original_order, dtype=np.float64)
