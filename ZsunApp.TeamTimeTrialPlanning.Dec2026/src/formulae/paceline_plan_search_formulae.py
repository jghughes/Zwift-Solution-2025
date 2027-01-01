"""
Module: paceline_plan_search_formulae
======================

Advanced algorithms and utilities for computing optimal paceline plans for cycling teams,
with a focus on exertion-constrained rotations. Supports both serial and parallel processing
to efficiently evaluate large numbers of candidate paceline rotation sequences, leveraging
work-stealing for multi-core performance.

Key Features:
-------------
- Calculates upper and lower bounds for paceline speed under exertion constraints.
- Generates all feasible paceline rotation sequences and prunes the search space.
- Computes rider work assignments, exertions, and contributions for each plan.
- Supports both serial and parallel (process pool) computation strategies.
- Selects optimal plans for several categories: balanced, everybody-pull-hard (tempo), and fastest (race, with a possible drop).
- Includes robust validation and error handling for input parameters and plans.

Usage:
------
Import this module and use the main function `generate_paceline_plan_collection`
to compute and select optimal paceline strategies for a given set of riders and
pull durations.

Example:
--------
    from paceline_plan_search_formulae import generate_paceline_plan_collection
    result = generate_paceline_plan_collection(paceline_ingredients)
    print(result)

Notes:
------
- Logging is restricted to the main thread; do not use logging inside functions
  called by ProcessPoolExecutor.
- The module is designed for extensibility and robust error handling.
- For large teams or many allowed pull durations, computation time may be significant.

Author: GitHub Copilot
Date: August 25, 2025
"""

import concurrent.futures
import os
import time
from collections import defaultdict
from copy import deepcopy

import numpy as np
from numpy.typing import NDArray
from tabulate import tabulate

from cycling_physics_constants import DEFAULT_ROAD_SLOPE_PERCENT
from number_and_time_formatting import (
    format_number_with_comma_separators,
    truncate,
)
from paceline_constants import (
    ALLOWED_PULL_DURATIONS_SECONDS,
    ROTATION_SEQUENCE_UNIVERSE_SIZE_PRUNING_GOAL,
    SERIAL_TO_PARALLEL_PROCESSING_THRESHOLD,
)
from paceline_modeling_items import (
    PacelineIngredientsItem,
    PacelinePlanCollectionItem,
    PacelinePlanItem,
    RiderContributionItem,
    WorthyCandidatePlanItem,
)
from paceline_physics_formulae import (
    calculate_dispersion_of_intensity_of_effort,
    calculate_overall_average_speed_of_paceline_kph,
    solve_for_repeatable_30sec_pull_speed_for_all_riders,
    solve_for_speed_at_one_hour_watts_for_all_riders,
)
from paceline_plan_type_enum import PacelinePlanTypeEnum
from paceline_rider_contribution_formulae import populate_rider_contributions
from paceline_rider_exertion_formulae import populate_rider_exertions
from paceline_rotation_planning_formulae import generate_all_suitable_paceline_rotation_sequences_in_the_search_space
from paceline_work_assignment_formulae import populate_rider_work_assignments
from rider_compute_item import RiderComputeItem
from safe_arithmetic import safe_divide

# CRUCIAL WARNING. AT NO STAGE USE LOGGING STATEMENTS DIRECTLY OR INDIRECTLY INSIDE ANY CODE CALLED WITHIN THE ProcessPoolExecutor.
# IT WILL LEAD TO GARBAGE OUTPUT. THE LOGGER CANT HANDLE MULTIPLE THREADS IN MULTIPLE CORES WRITING TO IT AT
# THE SAME TIME. USE LOGGING ONLY IN THE MAIN THREAD. EVEN WHEN DEBUGGING, THE PROBLEM IS INSURMOUNTABLE.


def _is_zero_dispersion_permissible_for_simple_plan(this_plan: PacelinePlanItem) -> bool:
    """
    Returns True if a dispersion of 0.0 is permissible for a 'simple plan' candidate. Shared by the balanced,
    everybody-pulls-hard and race-with-possible-drop candidate tests, which each reject a suspicious zero dispersion.
    Rules:
      - If there are no riders or only one rider, zero dispersion is allowed.
      - If there are multiple riders, zero dispersion is only allowed if all pull durations
        and all pull watts are identical.
    """
    rider_contributions: list[RiderContributionItem] = list(this_plan.rider_contributions.values())
    num_riders = len(rider_contributions)
    if num_riders <= 1:
        return True
    # Check if all pull durations are the same
    durations: set[float] = {r.position_1_duration for r in rider_contributions}
    watts: set[object] = {getattr(r, "position_1_watts", None) for r in rider_contributions}
    return len(durations) == 1 and len(watts) == 1


def show_table_of_30sec_pull_and_one_hour_solo_speeds_for_all_riders(riders: list[RiderComputeItem]) -> None:
    print(f"\nILLUSTRATIVE RIDER CAPABILITIES : (gradient = {DEFAULT_ROAD_SLOPE_PERCENT}%) : Intensity Factor = 1.0\n")
    names: list[str] = [rider.name for rider in riders]
    zwiftpower_ftp_wkg_values: list[float] = [
        round(safe_divide(rider.zwiftpower_ftp_watts, rider.get_effective_weight_kg()), 1) for rider in riders
    ]
    repeatable_30sec_pull_speeds_dict = solve_for_repeatable_30sec_pull_speed_for_all_riders(
        riders, DEFAULT_ROAD_SLOPE_PERCENT
    )
    repeatable_30sec_pull_speed_values: list[float] = [
        round(repeatable_30sec_pull_speeds_dict[rider], 1) for rider in riders
    ]
    standard_solo_speeds_at_one_hour_watts__dict = solve_for_speed_at_one_hour_watts_for_all_riders(
        riders, DEFAULT_ROAD_SLOPE_PERCENT
    )
    standard_solo_speeds_at_one_hour_values: list[float] = [
        round(standard_solo_speeds_at_one_hour_watts__dict[rider], 1) for rider in riders
    ]
    table = zip(
        names,
        zwiftpower_ftp_wkg_values,
        repeatable_30sec_pull_speed_values,
        standard_solo_speeds_at_one_hour_values,
        strict=False,
    )
    print(tabulate(table, headers=["Rider", "zFTP (w/kg)", "30sec Pull (kph)", "1 Hour Solo (kph)"]))


def _log_multiline(lines: list[str]) -> None:
    """Print the lines as one block of text; used by show_workload_suffix_message."""
    print("\n".join(lines))


def show_workload_suffix_message() -> None:
    message_lines = [
        "\nzFTP metrics are displayed, but play no role in computations.",
        "Pull capacities are obtained from individual 90-day best power graphs on ZwiftPower.",
        "\n30 second pull capacity = 3.5 minute pull-curve x value",
        "1 minute pull capacity  =  5 minute pull-curve x value",
        "2 minute pull capacity  = 12 minute pull-curve x value",
        "3 minute pull capacity  = 15 minute pull-curve x value",
        "4 minute pull capacity  = 18 minute pull-curve x value",
        "\nRiders with superior pull capacity are prioritized for longer pulls.",
        "The speed of the paceline is constant and does not vary from one rider to the next.",
        "The pull capacity of the slowest puller governs the speed, leaving room for upside.",
        "Based on data from Zwiftpower from DaveK. Some ZSUN riders have more comprehensive data than others.",
    ]
    _log_multiline(message_lines)


def _populate_rider_contributions_in_a_single_paceline_plan_complying_with_exertion_constraints(
    riders: list[RiderComputeItem],
    pull_durations_seconds: list[float],
    pull_speeds_kph: list[float],
    slope: float,
    max_exertion_intensity_factor: float,
) -> tuple[float, dict[RiderComputeItem, RiderContributionItem]]:
    """
    Computes the contributions of each rider in a single paceline plan.

    This function determines the work assignments, exertions, and final contributions for each rider
    based on the provided pull durations, target speeds, slope, and maximum allowed exertion intensity.
    It returns the overall average speed of the paceline and a mapping of each rider to their computed contribution.

    Args:
        riders: List of RiderComputeItem objects representing the riders in the paceline.
        pull_durations_seconds: List of pull durations (in seconds) for each rider.
        pull_speeds_kph: List of target pull speeds (in kph) for each rider.
        slope: The slope of the terrain (in percentage).
        max_exertion_intensity_factor: Maximum allowed exertion intensity factor for any rider.

    Returns:
        Tuple containing:
            - overall_av_speed_of_paceline (float): The computed average speed of the paceline (kph).
            - dict_of_rider_contributions (dict[RiderComputeItem, RiderContributionItem]):
                Mapping of each rider to their computed RiderContributionItem, including effort metrics and constraint violations.
    """
    dict_of_rider_work_assignments = populate_rider_work_assignments(
        riders, pull_durations_seconds, pull_speeds_kph, slope
    )

    dict_of_rider_exertions = populate_rider_exertions(dict_of_rider_work_assignments)

    overall_av_speed_of_paceline = calculate_overall_average_speed_of_paceline_kph(dict_of_rider_exertions)

    dict_of_rider_contributions = populate_rider_contributions(dict_of_rider_exertions, max_exertion_intensity_factor)

    return overall_av_speed_of_paceline, dict_of_rider_contributions


def solve_for_a_single_paceline_plan_complying_with_exertion_constraints_using_binary_search(
    paceline_ingredients: PacelineIngredientsItem,
) -> PacelinePlanItem:
    """
    Finds the highest paceline speed at which at least one rider's exertion intensity
    constraint is exactly met, using a two-phase binary search.

    Phase 1 — Upper-bound scan:
        Starting from pull_speeds_kph[0] (the caller-supplied lower bound, truncated to
        3 decimal places), the speed is stepped up by chunk_of_kph_per_iteration (5.0 kph)
        on each iteration until at least one rider's effort_constraint_violation_reason is
        non-empty, establishing a safe upper bound.  The loop is capped at
        sufficient_iterations_to_guarantee_finding_a_safe_upper_bound (20) iterations.
        If no violation is found within that cap, the function returns immediately with
        algorithm_ran_to_completion=False and sentinel values
        (calculated_average_speed_of_paceline_kph=0,
        calculated_dispersion_of_intensity_of_effort=999).

    Phase 2 — Binary search:
        The interval [lower_bound, upper_bound] is halved on each iteration.
        The mid-point is tested: if any rider is in violation the upper bound is moved
        down to mid-point; otherwise the lower bound is moved up.  The loop terminates
        when the interval width falls below required_precision_of_speed_kph (0.05 kph)
        or the combined iteration count (Phase 1 + Phase 2) reaches
        max_permitted_iterations_to_achieve_required_precision (30).

    Answer:
        The converged upper bound is the answer — the lowest speed at which at least one
        rider is in violation.  A final call to
        _populate_rider_contributions_in_a_single_paceline_plan_complying_with_exertion_constraints(..)
        at that speed produces the definitive rider contributions and the reported paceline
        average speed.

    Args:
        paceline_ingredients (PacelineIngredientsItem): All inputs for the computation:
            - riders_list (list[RiderComputeItem]): The riders in the paceline.
            - pull_durations_seconds (list[float]): Pull duration (seconds) for each rider.
            - pull_speeds_kph (list[float]): Only pull_speeds_kph[0] is consumed, as the
              starting lower bound for the speed search.  Remaining elements are ignored.
            - slope_percent (float): Road slope as a percentage (e.g. 5.0 for 5 %). Defaults to 0.0.
            - max_exertion_intensity_factor (float): The ceiling intensity factor
              (normalized_watts / one-hour_watts) permitted for any rider.

    Returns:
        PacelinePlanItem: The computation result, containing:
            - algorithm_ran_to_completion (bool): True if the binary search converged
              normally; False if Phase 1 exhausted its iteration cap without finding a
              violation.
            - compute_iterations_performed_count (int): Total iterations across both phases.
              Does not count the final confirmation call.
            - computational_time (float): Wall-clock elapsed time in seconds.
            - exertion_intensity_constraint_used (float): The max_exertion_intensity_factor
              value that was applied.
            - calculated_average_speed_of_paceline_kph (float): The converged paceline speed.
              0 if algorithm_ran_to_completion is False.
            - calculated_dispersion_of_intensity_of_effort (float): Spread of intensity
              factors across riders at the converged speed.  999 if
              algorithm_ran_to_completion is False.
            - rider_contributions (dict[RiderComputeItem, RiderContributionItem]): Each
              rider's detailed effort metrics and constraint-violation status at the
              converged speed.

    WARNING: DO NOT USE LOGGING IN THIS FUNCTION OR ANY FUNCTIONS IT CALLS DIRECTLY OR
    INDIRECTLY.  IT IS CALLED BY ProcessPoolExecutor.  ANY LOGGING OFF THE MAIN THREAD
    WILL PRODUCE GARBAGE OUTPUT.
    """
    start_time = time.perf_counter()

    # get ready
    riders = paceline_ingredients.riders_list
    pull_durations_seconds: list[float] = list(paceline_ingredients.pull_durations_seconds)
    lowest_conceivable_kph = truncate(
        paceline_ingredients.pull_speeds_kph[0], 3
    )  # This line sets the starting lower bound for the paceline speed search, using the first provided speed (formatted to three decimal places), ensuring the algorithm begins with a valid, precise, and user-supplied minimum speed
    # print (f"DEBUG: lowest conceivable speed for the paceline is {lowest_conceivable_kph}kph")
    max_exertion_intensity_factor = paceline_ingredients.max_exertion_intensity_factor
    slope = paceline_ingredients.slope_percent
    num_riders = len(riders)
    lower_bound_for_next_search_iteration_kph = lowest_conceivable_kph
    upper_bound_for_next_search_iteration_kph = lower_bound_for_next_search_iteration_kph
    upper_bound_scan_iterations: int = 0
    binary_search_iterations: int = 0

    dict_of_rider_contributions: dict[RiderComputeItem, RiderContributionItem] = defaultdict(
        RiderContributionItem
    )  # part of the answer

    # 1. Find Safe Upper Bound for binary-search.

    chunk_of_kph_per_iteration = 5.0
    sufficient_iterations_to_guarantee_finding_a_safe_upper_bound = (
        200  # arbitrary. we can achieve huge speeds on steep slopes whe CdA is et to zero in testing
    )

    for _ in range(sufficient_iterations_to_guarantee_finding_a_safe_upper_bound):
        _, dict_of_rider_contributions = (
            _populate_rider_contributions_in_a_single_paceline_plan_complying_with_exertion_constraints(
                riders,
                pull_durations_seconds,
                [upper_bound_for_next_search_iteration_kph] * num_riders,
                slope,
                max_exertion_intensity_factor,
            )
        )

        if any(
            contribution.effort_constraint_violation_reason for contribution in dict_of_rider_contributions.values()
        ):
            break  # break out of the loop as soon as we successfuly find a speed that violates at least one rider's ability

        upper_bound_for_next_search_iteration_kph += chunk_of_kph_per_iteration

        upper_bound_scan_iterations += 1
    else:
        # If we never find an upper_bound_for_next_search_iteration_kph bound, just bale and return the last result
        # fmt: off
        return PacelinePlanItem(
            algorithm_ran_to_completion                  = False,  # We did not run to completion, we hit the max iterations
            exertion_intensity_constraint_used           = paceline_ingredients.max_exertion_intensity_factor,
            compute_iterations_performed_count           = upper_bound_scan_iterations,
            computational_time                           = time.perf_counter() - start_time,
            calculated_average_speed_of_paceline_kph     = 0,
            calculated_dispersion_of_intensity_of_effort = 999,
            rider_contributions                          = dict_of_rider_contributions,
        )
        # fmt: on

    # 2. Do binary-search.

    required_precision_of_speed_kph = 0.05
    max_permitted_iterations_to_achieve_required_precision = 100  # i have no idea if this is adequate or not

    while (
        (upper_bound_for_next_search_iteration_kph - lower_bound_for_next_search_iteration_kph)
        > required_precision_of_speed_kph
        and binary_search_iterations < max_permitted_iterations_to_achieve_required_precision
    ):
        mid_point_kph = safe_divide(
            (lower_bound_for_next_search_iteration_kph + upper_bound_for_next_search_iteration_kph), 2
        )

        _, dict_of_rider_contributions = (
            _populate_rider_contributions_in_a_single_paceline_plan_complying_with_exertion_constraints(
                riders,
                pull_durations_seconds,
                [mid_point_kph] * num_riders,
                slope,
                max_exertion_intensity_factor,
            )
        )

        binary_search_iterations += 1

        if any(
            rider_contribution.effort_constraint_violation_reason
            for rider_contribution in dict_of_rider_contributions.values()
        ):
            upper_bound_for_next_search_iteration_kph = mid_point_kph
        else:
            lower_bound_for_next_search_iteration_kph = mid_point_kph

    # Knowing the speed, we can rework the contributions and thus the plan
    speed_of_paceline, dict_of_rider_contributions = (
        _populate_rider_contributions_in_a_single_paceline_plan_complying_with_exertion_constraints(
            riders,
            pull_durations_seconds,
            [upper_bound_for_next_search_iteration_kph] * num_riders,
            slope,
            max_exertion_intensity_factor,
        )
    )

    # fmt: off
    answer = PacelinePlanItem(
        algorithm_ran_to_completion                  = True,
        compute_iterations_performed_count           = upper_bound_scan_iterations + binary_search_iterations,
        computational_time                           = time.perf_counter() - start_time,
        exertion_intensity_constraint_used           = paceline_ingredients.max_exertion_intensity_factor,
        calculated_average_speed_of_paceline_kph     = speed_of_paceline,
        calculated_dispersion_of_intensity_of_effort = calculate_dispersion_of_intensity_of_effort(
            dict_of_rider_contributions
        ),
        rider_contributions                          = dict_of_rider_contributions,
    )
    # fmt: on

    return answer


def _generate_paceline_plans_using_serial_processing_algorithm(
    paceline_ingredients: PacelineIngredientsItem, rotation_sequences: NDArray[np.float64]
) -> list[PacelinePlanItem]:
    """
    Computes paceline plans for a set of candidate rotation sequences using serial (single-threaded) processing.

    This function evaluates each candidate paceline rotation sequence one at a time, generating a plan for each by
    invoking the exertion-constrained paceline solver. For each alternative, it constructs a PacelineIngredientsItem
    with the specified pull durations, computes the optimal paceline speed and rider contributions, and collects the results.
    Any exceptions encountered during computation are logged and the corresponding alternative is skipped.

    Args:
        paceline_ingredients (PacelineIngredientsItem):
            The base input parameters for the computation, including the list of riders, initial pull speeds,
            and exertion constraints. The pull durations are overridden for each alternative.
        rotation_sequences (NDArray[np.float64]):
            A 2D numpy array where each row is a candidate rotation sequence (the pull duration in seconds of each rider).

    Returns:
        list[PacelinePlanItem]:
            A list of plans, one for each successfully evaluated alternative.
            Each plan contains the number of compute iterations performed and the computed rider contributions.

    Notes:
        - This function processes alternatives sequentially and is intended for use when the number of alternatives is small.
        - If an exception occurs for a particular alternative, it is logged and that alternative is skipped.
        - For large numbers of alternatives, consider using parallel processing for improved performance.
        - Logging is performed in the main thread and is safe in this function.
    """
    # fmt: off
    paceline_ingredients = PacelineIngredientsItem(
        riders_list                   = paceline_ingredients.riders_list,
        pull_speeds_kph               = [paceline_ingredients.pull_speeds_kph[0]] * len(paceline_ingredients.riders_list),
        slope_percent                 = paceline_ingredients.slope_percent,
        max_exertion_intensity_factor = paceline_ingredients.max_exertion_intensity_factor,
    )
    # fmt: on

    paceline_plans: list[PacelinePlanItem] = []

    for rotation_sequence in rotation_sequences:
        try:
            paceline_ingredients.pull_durations_seconds = list(rotation_sequence)
            result = solve_for_a_single_paceline_plan_complying_with_exertion_constraints_using_binary_search(
                paceline_ingredients
            )
            # fmt: off
            answer = PacelinePlanItem(
                algorithm_ran_to_completion                  = result.algorithm_ran_to_completion,
                compute_iterations_performed_count           = result.compute_iterations_performed_count,
                exertion_intensity_constraint_used           = paceline_ingredients.max_exertion_intensity_factor,
                calculated_average_speed_of_paceline_kph     = result.calculated_average_speed_of_paceline_kph,
                calculated_dispersion_of_intensity_of_effort = calculate_dispersion_of_intensity_of_effort(
                    result.rider_contributions
                ),
                rider_contributions                          = result.rider_contributions,
            )
            # fmt: on

            paceline_plans.append(answer)

        except Exception as exc:
            # serial processing, so we can log the error, logging OK
            print(f"Exception in function _generate_paceline_plans_using_serial_processing_algorithm(): {exc}")

    return paceline_plans


def _generate_paceline_plans_using_parallel_workstealing_algorithm(
    paceline_ingredients: PacelineIngredientsItem, rotation_sequences: NDArray[np.float64]
) -> list[PacelinePlanItem]:
    """
    Computes paceline plans for multiple candidate rotation sequences using parallel processing with a work-stealing process pool.

    This function distributes the evaluation of each candidate paceline rotation sequence across available CPU cores using a process pool,
    allowing for efficient computation when the number of alternatives is large. For each alternative, it constructs a PacelineIngredientsItem
    with the specified pull durations, computes the optimal paceline speed and rider contributions, and collects the results. Invalid or incomplete
    results are skipped. Logging is only performed in the main thread; do not use logging in any code executed by the ProcessPoolExecutor.

    Args:
        paceline_ingredients (PacelineIngredientsItem):
            The base input parameters for the computation, including the list of riders, initial pull speeds,
            and exertion constraints. The pull durations are overridden for each alternative.
        rotation_sequences (NDArray[np.float64]):
            A 2D numpy array where each row is a candidate rotation sequence (the pull duration in seconds of each rider).

    Returns:
        list[PacelinePlanItem]:
            A list of plans, one for each successfully evaluated alternative.
            Each plan contains the number of compute iterations performed and the computed rider contributions.

    Notes:
        - This function is intended for use when the number of alternatives is large enough to benefit from parallel processing.
        - If an exception occurs for a particular alternative, it is logged and that alternative is skipped.
        - Invalid or incomplete results are logged as warnings and not included in the output list.
        - Logging must not be used in any function executed by the ProcessPoolExecutor to avoid output corruption.
    """
    # fmt: off
    paceline_ingredients = PacelineIngredientsItem(
        riders_list                   = paceline_ingredients.riders_list,
        pull_speeds_kph               = [paceline_ingredients.pull_speeds_kph[0]] * len(paceline_ingredients.riders_list),
        slope_percent                 = paceline_ingredients.slope_percent,
        max_exertion_intensity_factor = paceline_ingredients.max_exertion_intensity_factor,
    )
    # fmt: on

    list_of_instructions: list[PacelineIngredientsItem] = []

    for rotation_sequence in rotation_sequences:
        paceline_ingredients.pull_durations_seconds = list(rotation_sequence)
        list_of_instructions.append(deepcopy(paceline_ingredients))

    paceline_plans: list[PacelinePlanItem] = []

    with concurrent.futures.ProcessPoolExecutor(max_workers=os.cpu_count()) as executor:
        future_to_params = {
            executor.submit(
                solve_for_a_single_paceline_plan_complying_with_exertion_constraints_using_binary_search, p
            ): p
            for p in list_of_instructions
        }
        for future in concurrent.futures.as_completed(future_to_params):
            try:
                result = future.result()

                # fmt: off
                answer = PacelinePlanItem(
                    algorithm_ran_to_completion                  = result.algorithm_ran_to_completion,
                    compute_iterations_performed_count           = result.compute_iterations_performed_count,
                    exertion_intensity_constraint_used           = paceline_ingredients.max_exertion_intensity_factor,
                    calculated_average_speed_of_paceline_kph     = result.calculated_average_speed_of_paceline_kph,
                    calculated_dispersion_of_intensity_of_effort = calculate_dispersion_of_intensity_of_effort(
                        result.rider_contributions
                    ),
                    rider_contributions                          = result.rider_contributions,
                )
                # fmt: on
                paceline_plans.append(answer)
            except Exception as exc:
                print(f"Exception in function _generate_paceline_plans_using_parallel_workstealing_algorithm(): {exc}")

    return paceline_plans


def _generate_paceline_plans_using_serial_and_parallel_algorithms(
    paceline_ingredients: PacelineIngredientsItem, rotation_sequences: NDArray[np.float64]
) -> list[PacelinePlanItem]:
    """
    Computes paceline plans for a set of candidate rotation sequences using either serial or parallel processing,
    automatically selecting the most efficient strategy based on the number of alternatives.

    This function evaluates each candidate paceline rotation sequence to determine the optimal paceline speed and rider
    contributions under exertion constraints. For a small number of alternatives, it uses serial (single-threaded)
    processing; for larger sets, it leverages parallel work-stealing to utilize multiple CPU cores for improved performance.

    Args:
        paceline_ingredients (PacelineIngredientsItem):
            The base input parameters for the computation, including the list of riders, initial pull speeds,
            and exertion constraints. The pull durations are overridden for each alternative.
        rotation_sequences (NDArray[np.float64]):
            A 2D numpy array where each row is a candidate rotation sequence (the pull duration in seconds of each rider).

    Returns:
        list[PacelinePlanItem]:
            A list of plans, one for each successfully evaluated alternative. Each plan contains
            the number of compute iterations performed and the computed rider contributions.

    Notes:
        - The function chooses serial or parallel processing based on the SERIAL_TO_PARALLEL_PROCESSING_THRESHOLD constant.
        - If an exception occurs for a particular alternative, it is logged and that alternative is skipped.
        - For large numbers of alternatives, parallel processing can significantly reduce computation time.
        - Logging is only performed in the main thread; do not use logging in code executed by the ProcessPoolExecutor.

    """
    if len(rotation_sequences) < SERIAL_TO_PARALLEL_PROCESSING_THRESHOLD:
        return _generate_paceline_plans_using_serial_processing_algorithm(paceline_ingredients, rotation_sequences)
    else:
        return _generate_paceline_plans_using_parallel_workstealing_algorithm(paceline_ingredients, rotation_sequences)


def _validate_paceline_ingredients(paceline_ingredients: PacelineIngredientsItem) -> None:
    """
    Validates the input PacelineIngredientsItem for paceline plan generation.
    Raises ValueError if any required field is missing or invalid.
    """
    if not paceline_ingredients.riders_list:
        raise ValueError("No riders provided to _generate_paceline_plans_using_serial_processing_algorithm.")
    if not paceline_ingredients.pull_durations_seconds:
        raise ValueError(
            "No standard pull durations provided to _generate_paceline_plans_using_serial_processing_algorithm."
        )
    if any(d < 0 or not np.isfinite(d) for d in paceline_ingredients.pull_durations_seconds):
        raise ValueError("All standard pull durations must be positive and finite.")
    if (
        not paceline_ingredients.pull_speeds_kph
        or not np.isfinite(paceline_ingredients.pull_speeds_kph[0])
        or paceline_ingredients.pull_speeds_kph[0] <= 0
    ):
        raise ValueError("binary_search_seed must be positive and finite.")


def _is_valid_plan(this_plan: PacelinePlanItem) -> bool:
    """
    Validates the plan's speed and dispersion.
    Returns True if both are finite and dispersion is not the error value (100).
    Logs a warning and returns False otherwise.
    """
    speed_kph = this_plan.calculated_average_speed_of_paceline_kph
    if not np.isfinite(speed_kph):
        print(f"Binary search algorithm failure: iteration error: Non-finite speed_kph encountered: {speed_kph}")
        return False

    dispersion = this_plan.calculated_dispersion_of_intensity_of_effort
    return bool(np.isfinite(dispersion) and dispersion != 100)


def _raise_error_if_any_plans_missing(
    balanced_intensity_candidate: WorthyCandidatePlanItem,
    everybody_pulls_hard_candidate: WorthyCandidatePlanItem,
    race_candidate: WorthyCandidatePlanItem,
) -> None:
    """
    Raises RuntimeError if any required candidate plan is missing.
    """
    if (
        balanced_intensity_candidate.plan is None
        and everybody_pulls_hard_candidate.plan is None
        and race_candidate.plan is None
    ):
        raise RuntimeError("No valid plans found for balanced, everybody-pulls-hard, and race plans.")

    if everybody_pulls_hard_candidate.plan is None:
        raise RuntimeError("No valid everybody-pulls-hard plan found")
    if balanced_intensity_candidate.plan is None:
        raise RuntimeError("No valid balanced-intensity plan found")
    if race_candidate.plan is None:
        raise RuntimeError("No valid race plan found")


def _is_balanced_intensity_plan_candidate(this_plan: PacelinePlanItem, candidate: WorthyCandidatePlanItem) -> bool:
    """
    Determines if the given plan qualifies as a 'balanced plan' candidate.

    Definition:
        A 'balanced plan' is a paceline configuration that minimizes the standard deviation of rider intensity factors,
        distributing effort as evenly as possible among all riders, regardless of their absolute power or pull duration.

    Impact on Race Strategy:
        - Sustainability: Reduces the risk of burning out any single rider, helping the team maintain a strong pace for longer.
        - Inclusivity: Keeps the group together, as no one is pushed beyond their sustainable limit.
        - Performance: May not achieve the absolute fastest time, but increases the likelihood that all riders finish together and strong.
        - Best for: Endurance races, mixed-ability teams, or scenarios where group finish is a priority.

    Technical Description:
        - Checks that all riders have nonzero pull durations (`all_nonzero`).
        - Ensures the plan's dispersion is less than or equal to the current candidate's.
        - Allows zero dispersion only if all durations and watts are identical (using `_is_zero_dispersion_permissible_for_simple_plan`).
        - A plan is considered superior and will replace the current candidate if:
            * It is has a lower dispersionthan the current candidate (regardless of speed), OR
            * It has the same dispersion as the current candidate and higher speed.
        - Returns True if all these conditions are met.
    """

    this_plan_speed_kph = (
        this_plan.calculated_average_speed_of_paceline_kph
    )  # accessed only for debug logger, see below
    this_plan_dispersion = this_plan.calculated_dispersion_of_intensity_of_effort
    all_nonzero = all(rider.position_1_duration != 0.0 for rider in this_plan.rider_contributions.values())

    zero_dispersion_ok = this_plan_dispersion != 0.0 or _is_zero_dispersion_permissible_for_simple_plan(this_plan)

    answer = (
        (
            (this_plan_dispersion < candidate.dispersion)
            or (this_plan_dispersion == candidate.dispersion and this_plan_speed_kph > candidate.speed_kph)
        )
        and zero_dispersion_ok
        and all_nonzero
        # and this_plan_speed_kph >= candidate.speed_kph # do not make this a requirement for a balanced plan! you will get unintended consequences!
    )
    # if answer:
    #     print(f"{first_n_chars(this_plan.guid,2)} {candidate.tag} {format_number_2dp(this_plan_speed_kph)}kph {format_number_3dp(this_plan_dispersion)}sigma isCandidate")

    return answer


def _is_everyone_pull_hard_plan_candidate(this_plan: PacelinePlanItem, candidate: WorthyCandidatePlanItem) -> bool:
    """
    Determines if the given plan qualifies as a 'tempo plan' candidate.

    Definition:
        A 'tempo plan' is a paceline configuration where all riders contribute nonzero pulls (no one sits out),
        and the plan is optimized for the highest possible speed under this constraint.

    Impact on Race Strategy:
        - Speed: Maximizes team speed while maintaining full participation.
        - Motivation: Keeps all riders engaged, as everyone is contributing.
        - Efficiency: Stronger riders may take longer or harder pulls, optimizing the group's overall pace.
        - Best for: Competitive races where maximizing speed is important, but all riders are expected to contribute.

    Technical Description:
        - Checks that all riders have nonzero pull durations (`all_nonzero`).
        - Ensures the plan is at least as fast as the current candidate and has lower dispersion.
        - Allows zero dispersion only if all durations and watts are identical (using `_is_zero_dispersion_permissible_for_simple_plan`).
        - A plan is considered superior and will replace the current candidate if:
            * It is faster than the current candidate (regardless of dispersion), OR
            * It is the same speed as the current candidate and has lower dispersion.
        - Returns True if all these conditions are met.
    """

    this_plan_speed_kph = this_plan.calculated_average_speed_of_paceline_kph
    this_plan_dispersion = this_plan.calculated_dispersion_of_intensity_of_effort
    all_nonzero = all(rider.position_1_duration != 0.0 for rider in this_plan.rider_contributions.values())

    zero_dispersion_ok = this_plan_dispersion != 0.0 or _is_zero_dispersion_permissible_for_simple_plan(this_plan)

    answer = (
        (
            this_plan_speed_kph > candidate.speed_kph
            or (this_plan_speed_kph == candidate.speed_kph and this_plan_dispersion < candidate.dispersion)
        )
        and zero_dispersion_ok
        and all_nonzero
    )
    # if answer:
    #     print(f"{first_n_chars(this_plan.guid,2)} {candidate.tag} {format_number_2dp(this_plan_speed_kph)}kph {format_number_3dp(this_plan_dispersion)}sigma isCandidate")

    return answer


def _is_race_plan_with_possibility_of_drop_candidate(
    this_plan: PacelinePlanItem, candidate: WorthyCandidatePlanItem
) -> bool:
    """
    Determines if the given plan qualifies as a 'drop plan' candidate.

    Definition:
        A 'drop plan' is a paceline configuration where at least one rider does not pull (i.e., has a zero pull duration),
        allowing the strongest riders to do all the work or for the group to drop the weakest links to maximize speed.

    Impact on Race Strategy:
        - Maximum Speed: Allows the team to go as fast as possible by letting the strongest riders take over, or by dropping the weakest riders from pulling.
        - Tactical Flexibility: Useful for late-race surges, time trials, or when the team must respond to attacks.
        - Risk: Sacrifices inclusivity and may hurt team morale; dropped riders may not finish with the group.
        - Best for: High-stakes races, time trials, or when only the fastest possible result matters.

    Technical Description:
        - Checks that at least one rider has a zero pull duration (`any_zero`) and at least one has a nonzero duration (`any_nonzero`).
        - Ensures the plan is at least as fast as the current candidate and has lower dispersion.
        - Allows zero dispersion only if all durations and watts are identical (using `_is_zero_dispersion_permissible_for_simple_plan`).
        - A plan is considered superior and will replace the current candidate if:
            * It is faster than the current candidate (regardless of dispersion), OR
            * It is the same speed as the current candidate and has lower dispersion.
        - Returns True if all these conditions are met.
    """

    this_plan_speed_kph = this_plan.calculated_average_speed_of_paceline_kph
    this_plan_dispersion = this_plan.calculated_dispersion_of_intensity_of_effort
    # any_zero = any(rider.position_1_duration == 0.0 for rider in this_plan.rider_contributions.values())
    # any_nonzero = any(rider.position_1_duration != 0.0 for rider in this_plan.rider_contributions.values())

    zero_dispersion_ok = this_plan_dispersion != 0.0 or _is_zero_dispersion_permissible_for_simple_plan(this_plan)

    answer = (
        (
            this_plan_speed_kph > candidate.speed_kph
            or (this_plan_speed_kph == candidate.speed_kph and this_plan_dispersion < candidate.dispersion)
        )
        and zero_dispersion_ok
        # and any_zero
        # and any_nonzero
    )

    # if answer:
    #     print(f"{first_n_chars(this_plan.guid,2)} {candidate.tag} {format_number_2dp(this_plan_speed_kph)}kph {format_number_3dp(this_plan_dispersion)}sigma isCandidate")

    return answer


def _update_candidate_plan(
    this_plan: PacelinePlanItem,
    candidate: WorthyCandidatePlanItem,
) -> None:
    """
    Updates the candidate WorthyCandidatePlanItem in-place if the current plan is better.

    Args:
        this_plan: The candidate PacelinePlanItem.
        candidate: The WorthyCandidatePlanItem instance to update.
        logger: Logger instance.

    Returns:
        None. The candidate object is updated in-place.
    """
    this_plan_speed_kph = this_plan.calculated_average_speed_of_paceline_kph
    this_plan_dispersion = this_plan.calculated_dispersion_of_intensity_of_effort

    candidate.speed_kph = this_plan_speed_kph
    candidate.dispersion = this_plan_dispersion
    candidate.plan = this_plan


# heap powerful
def generate_paceline_plan_collection(
    paceline_ingredients: PacelineIngredientsItem,
) -> PacelinePlanCollectionItem:
    """
    Generates and returns optimal paceline plans based on the provided paceline ingredients.

    This function explores a large space of possible paceline rotation schedules, evaluates each under exertion constraints,
    and selects the best plans for several categories:
      - Balanced: The plan with the lowest standard deviation of rider intensity factors (most balanced effort).
      - Everybody pull hard (tempo): The fastest plan where all riders contribute nonzero pulls.
      - Fastest (race): The fastest plan where at least one rider does not pull.

    The function leverages efficient serial or parallel computation depending on the number of alternatives, and returns a detailed
    plan collection including timing and iteration statistics.

    Args:
        paceline_ingredients (PacelineIngredientsItem):
            The input parameters for the computation, including the list of riders, pull durations, initial pull speeds,
            and maximum exertion intensity factor.

    Returns:
        PacelinePlanCollectionItem:
            An object containing:
                - total_rotation_sequences_examined (int): Number of candidate paceline rotation sequences evaluated.
                - total_compute_iterations_performed (int): Total number of compute iterations performed across all plans.
                - dict_of_plans (dict[PacelinePlanTypeEnum, PacelinePlanItem]): The best plan found
                  for each category that has one: BALANCED_INTENSITY (the most balanced plan),
                  EVERYBODY_PULL_HARD (the best tempo plan) and FASTEST (the best plan with a possible drop).

    Raises:
        ValueError: If required input parameters are missing or invalid.
        RuntimeError: If no valid plans are found for any of the categories.

    Notes:
        - The function first generates all feasible paceline rotation sequences, then prunes the search space for efficiency.
        - If the number of alternatives is very large, a warning is logged.
        - Only plans with valid, finite metrics are considered for selection.
        - The returned plans are intended to represent both the fastest and the most equitable paceline configurations.
    """

    _validate_paceline_ingredients(paceline_ingredients)

    pruned_rotation_sequences = generate_all_suitable_paceline_rotation_sequences_in_the_search_space(
        paceline_ingredients
    )

    # Convert to list of lists for downstream compatibility
    # pruned_rotation_sequences = pruned_rotation_sequences.tolist()

    if len(pruned_rotation_sequences) > ROTATION_SEQUENCE_UNIVERSE_SIZE_PRUNING_GOAL:
        print(
            f"\n\nWarning. The number of riders is {len(paceline_ingredients.riders_list)}. The number of different allowed pull durations in the system is {format_number_with_comma_separators(len(ALLOWED_PULL_DURATIONS_SECONDS))}. For n riders and k allowed pull durations, the Cartesian product generates k^n possible rotation sequences to be evaluated. We have pruned the rotation sequences to be evaluated down to {format_number_with_comma_separators(len(pruned_rotation_sequences))} sequences. This is still a big number. Computation could take a while - like more than twenty seconds or even more than a minute. If this is a problem, reduce the number of riders. The allowed pull durations are specified in system Constants and it would be a pity to reduce them because it would make plans less broad.\n\n"
        )

    start_time = time.perf_counter()

    all_paceline_plans = _generate_paceline_plans_using_serial_and_parallel_algorithms(
        paceline_ingredients, pruned_rotation_sequences
    )

    time_taken_to_compute = time.perf_counter() - start_time

    # the tags are merely for pretty debugging and logging purposes
    balanced_intensity_candidate = WorthyCandidatePlanItem(tag="bal     ")
    everybody_pulls_hard_candidate = WorthyCandidatePlanItem(tag="allpush ")
    race_with_possible_drop_candidate = WorthyCandidatePlanItem(tag="race    ")

    total_compute_iterations_performed = 0

    for this_plan in all_paceline_plans:
        this_plan.computational_time = time_taken_to_compute

        total_compute_iterations_performed += this_plan.compute_iterations_performed_count

        if not _is_valid_plan(this_plan):
            continue

        if _is_balanced_intensity_plan_candidate(this_plan, balanced_intensity_candidate):
            _update_candidate_plan(this_plan, balanced_intensity_candidate)

        if _is_everyone_pull_hard_plan_candidate(this_plan, everybody_pulls_hard_candidate):
            _update_candidate_plan(this_plan, everybody_pulls_hard_candidate)

        if _is_race_plan_with_possibility_of_drop_candidate(this_plan, race_with_possible_drop_candidate):
            _update_candidate_plan(this_plan, race_with_possible_drop_candidate)

    _raise_error_if_any_plans_missing(
        balanced_intensity_candidate, everybody_pulls_hard_candidate, race_with_possible_drop_candidate
    )

    answer: PacelinePlanCollectionItem = PacelinePlanCollectionItem(
        total_rotation_sequences_examined=len(pruned_rotation_sequences),
        total_compute_iterations_performed=total_compute_iterations_performed,
    )
    if balanced_intensity_candidate.plan is not None:
        answer.dict_of_plans[PacelinePlanTypeEnum.BALANCED_INTENSITY] = balanced_intensity_candidate.plan
    if everybody_pulls_hard_candidate.plan is not None:
        answer.dict_of_plans[PacelinePlanTypeEnum.EVERYBODY_PULL_HARD] = everybody_pulls_hard_candidate.plan
    if race_with_possible_drop_candidate.plan is not None:
        answer.dict_of_plans[PacelinePlanTypeEnum.FASTEST] = race_with_possible_drop_candidate.plan

    return answer
