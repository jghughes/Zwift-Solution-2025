"""
Paceline Rider Contribution Formulae
====================================

This module provides functions for calculating and managing rider
contributions in cycling paceline simulations. It aggregates rider
exertion data into summary metrics, including average and normalized
power, intensity factor, and constraint violation status for each
rider's effort in a paceline rotation.

Key Features:
-------------
- Aggregates exertion data into contribution records for each rider,
  including speed, duration, power at each paceline position, and
  summary metrics.
- Calculates average and normalized watts, intensity factor, and
  flags constraint violations based on exertion limits.
- Supports tabular logging of rider contributions for analysis and
  debugging.

Functions:
----------
- populate_rider_contributions(riders, max_exertion_intensity_factor):
  Generate contribution records for each rider from exertion data.
- log_rider_contributions(test_description, result): Log rider
  contribution data in a tabular format.

Notes:
------
- Logging is forbidden in functions called during parallel processing.
- All content is UTF-8 compliant. Line widths are limited to 79
  characters for Python style compliance.

Example Usage:
--------------
    contributions = populate_rider_contributions(exertions, 0.95)
    log_rider_contributions("Contribution report", contributions)
"""

from collections import defaultdict

from tabulate import tabulate

from paceline_modelling_items import RiderContributionItem, RiderExertionItem
from paceline_physics_formulae import calculate_overall_average_watts, calculate_overall_normalized_watts
from paceline_rider_entry_formulae import get_repeatable_pull_watts
from rider_compute_item import RiderComputeItem
from safe_arithmetic import safe_divide


# This function called during parallel processing. Logging forbidden
def populate_rider_contributions(
    riders: dict[RiderComputeItem, list[RiderExertionItem]], max_exertion_intensity_factor: float
) -> dict[RiderComputeItem, RiderContributionItem]:
    def extract_watts_sequentially(
        exertions: list[RiderExertionItem],
    ) -> tuple[float, float, float, float, float, float, float, float]:
        if not exertions:
            return 0, 0, 0, 0, 0, 0, 0, 0

        dict_wattages: dict[int, float] = {
            exertion.current_location_in_paceline: exertion.wattage for exertion in exertions
        }

        p1 = dict_wattages.get(1, 0)
        p2 = dict_wattages.get(2, 0)
        p3 = dict_wattages.get(3, 0)
        p4 = dict_wattages.get(4, 0)
        p5 = dict_wattages.get(5, 0)
        p6 = dict_wattages.get(6, 0)
        p7 = dict_wattages.get(7, 0)
        p8 = dict_wattages.get(8, 0)

        return p1, p2, p3, p4, p5, p6, p7, p8

    def extract_pull_metrics(exertions: list[RiderExertionItem]) -> tuple[float, float]:
        if not exertions:
            return 0, 0

        position_1_speed_kph: float = 0.0
        position_1_duration: float = 0

        dict_positions: dict[int, RiderExertionItem] = {
            exertion.current_location_in_paceline: exertion for exertion in exertions
        }

        pull_exertion = dict_positions.get(1)

        if pull_exertion is None:
            return 0, 0

        position_1_speed_kph = pull_exertion.speed_kph
        position_1_duration = pull_exertion.duration

        return position_1_speed_kph, position_1_duration

    answer: dict[RiderComputeItem, RiderContributionItem] = defaultdict(RiderContributionItem)

    for rider, exertions in riders.items():
        p1w, p2w, p3w, p4w, p5w, p6w, p7w, p8w = extract_watts_sequentially(exertions)
        position_1_speed_kph, position_1_duration = extract_pull_metrics(exertions)
        # fmt: off
        rider_contribution = RiderContributionItem(
            speed_kph           = position_1_speed_kph,
            position_1_duration = position_1_duration,
            position_1_watts    = p1w,
            position_2_watts    = p2w,
            position_3_watts    = p3w,
            position_4_watts    = p4w,
            position_5_watts    = p5w,
            position_6_watts    = p6w,
            position_7_watts    = p7w,
            position_8_watts    = p8w,
            average_watts       = calculate_overall_average_watts(exertions),
            normalized_watts    = calculate_overall_normalized_watts(exertions),
        )
        # fmt: on
        rider_contribution.intensity_factor = safe_divide(
            rider_contribution.normalized_watts, rider.get_1_hour_curvefit_watts()
        )

        if rider_contribution.position_1_duration != 0.0:
            msg = ""
            if rider_contribution.intensity_factor >= max_exertion_intensity_factor:
                msg += f" IF>{round(100 * max_exertion_intensity_factor)}%"

            if rider_contribution.position_1_watts >= get_repeatable_pull_watts(
                rider, rider_contribution.position_1_duration
            ):
                msg += " pull>max W"

            rider_contribution.effort_constraint_violation_reason = msg

        answer[rider] = rider_contribution

    return answer


def log_rider_contributions(test_description: str, result: dict[RiderComputeItem, RiderContributionItem]) -> None:
    print(test_description)
    table: list[list[object]] = []
    for rider, z in result.items():
        table.append(
            [
                rider.name,
                z.position_1_duration,
                round(z.position_1_watts),
                round(z.position_2_watts),
                round(z.position_3_watts),
                round(z.position_4_watts),
                round(z.position_5_watts),
                # round(z.position_6_watts),
                # round(z.position_7_watts),
                # round(z.position_8_watts),
                round(z.average_watts),
                round(z.normalized_watts),
                z.effort_constraint_violation_reason,
            ]
        )
    headers = ["name", "p1_sec", "p1_w", "p2", "p3", "p4", "p5", "ave_w", "NP_w", "limit"]
    print(tabulate(table, headers=headers, tablefmt="simple", disable_numparse=True))
