from collections import defaultdict
from dataclasses import dataclass, field

from number_and_time_formatting import (
    format_number_1dp,
    format_number_2dp,
    format_number_with_comma_separators,
    round_to_nearest_10,
)
from paceline_modelling_items import (
    PacelinePlanCollectionItem,
    PacelinePlanItem,
    RiderContributionItem,
)
from paceline_plan_type_enum import PacelinePlanTypeEnum
from rider_compute_item import RiderComputeItem
from safe_arithmetic import safe_divide
from text_helpers import first_n_chars


@dataclass
class RiderContributionDisplayObject:
    index: int = 0
    name: str = ""
    pretty_concatenated_racing_cat_descriptor: str = ""
    zwift_racing_score: float = 0.0
    zwift_zrs_cat: str = ""
    zwift_cat_open: str = ""
    zwiftracingapp_pretty_cat_descriptor: str = ""
    velo_zpftp_watts: float = 0.0
    zwiftracingapp_zpFTP_wkg: float = 0.0
    pretty_zwiftracingapp_zpFTP_wkg: str = ""
    speed_kph: float = 0.0
    p1_duration: float = 0.0
    p1_wkg: float = 0.0
    pretty_pull: str = ""
    pretty_pull_comparison: str = ""
    p1_ratio_to_1hr_w: float = 0.0
    p1_ratio_to_zwiftracingapp_zpFTP: float = 0.0
    p1_w: float = 0.0
    p2_w: float = 0.0
    p3_w: float = 0.0
    p4_w: float = 0.0
    pretty_p1_2_3_4_w: str = ""
    curvefit_60_min_watts: float = 0.0
    average_watts: float = 0.0
    average_wkg: float = 0.0
    pretty_average_watts: str = ""
    normalised_power_watts: float = 0.0
    pretty_normalised_power_watts: str = ""
    intensity_factor: float = 0.0
    pretty_intensity_factor: str = ""
    effort_constraint_violation_reason: str = ""
    pretty_effort_constraint_violation_reason: str = ""

    @staticmethod
    def calculate_zwift_racing_score_cat(rider: RiderComputeItem) -> str:
        if rider.zwift_racing_score < 180:
            return "E"
        elif rider.zwift_racing_score < 350:
            return "D"
        elif rider.zwift_racing_score < 520:
            return "C"
        elif rider.zwift_racing_score < 690:
            return "B"
        else:
            return "A"

    @staticmethod
    def get_zwift_cat_open(rider: RiderComputeItem) -> str:
        return rider.zwift_cat_open

    @staticmethod
    def calculate_zwiftracingapp_zpFTP_wkg(rider: RiderComputeItem) -> float:
        return safe_divide(rider.zwiftpower_ftp_watts, rider.get_effective_weight_kg())

    @staticmethod
    def make_pretty_zwiftracingapp_cat(rider: RiderComputeItem) -> str:
        return f"{rider.velo_cat_num_30_days}-{rider.velo_cat_name_30_days}"

    @staticmethod
    def make_pretty_consolidated_racing_cat_descriptor(rider: RiderComputeItem) -> str:
        if rider.zwift_cat_open:
            answer = f"{rider.zwift_cat_open} {RiderContributionDisplayObject.make_pretty_zwiftracingapp_cat(rider)}"
        else:
            answer = f"{' '} {RiderContributionDisplayObject.make_pretty_zwiftracingapp_cat(rider)}"
        return answer

    @staticmethod
    def make_pretty_zwiftracingapp_zpFTP_wkg(rider: RiderComputeItem) -> str:
        xx = RiderContributionDisplayObject.calculate_zwiftracingapp_zpFTP_wkg(rider)
        return f"{format_number_2dp(xx)}wkg"

    @staticmethod
    def make_pretty_pull(rider: RiderComputeItem, plan: RiderContributionItem) -> str:
        if plan.position_1_duration == 0:
            return "------"
        duration_str = f"{round(plan.position_1_duration):3d}sec"
        return duration_str

    @staticmethod
    def make_pretty_pull_comparison(rider: RiderComputeItem, plan: RiderContributionItem) -> str:
        my_ftp_wkg: float = RiderContributionDisplayObject.calculate_zwiftracingapp_zpFTP_wkg(rider)
        my_ftp_wkg_rounded_as_str = f"{round(my_ftp_wkg, 1)}wkg"
        if plan.position_1_duration == 0:
            return my_ftp_wkg_rounded_as_str + " " + "-----------"
        p1_wkg = f"{round(rider.get_watts_per_kg(plan.position_1_watts), 1)}wkg"
        p1_over_zFtp_ratio = (
            f"{round(100 * safe_divide(plan.position_1_watts, rider.zwiftpower_ftp_watts)):>4}%"
            if rider.zwiftpower_ftp_watts != 0
            else "N/A"
        )
        return f"{my_ftp_wkg_rounded_as_str} {p1_wkg} {p1_over_zFtp_ratio}"

    @staticmethod
    def make_pretty_p1_2_3_4_w(p1_w: float, p2_w: float, p3_w: float, p4_w: float) -> str:
        def pretty(val: float) -> str:
            return "---" if round_to_nearest_10(val) == 0 else str(round_to_nearest_10(val))

        return f"{pretty(p1_w)} {pretty(p2_w)} {pretty(p3_w)} {pretty(p4_w)}"

    @staticmethod
    def make_pretty_average_watts(rider: RiderComputeItem, contribution: RiderContributionItem) -> str:
        av_wkg = rider.get_watts_per_kg(contribution.average_watts)

        return f"{round(av_wkg, 1)}wkg {round(contribution.average_watts)}w"

    @staticmethod
    def from_rider_contribution_item(
        rider: RiderComputeItem, contribution: RiderContributionItem | None
    ) -> "RiderContributionDisplayObject":
        if contribution is None:
            return RiderContributionDisplayObject()
        # fmt: off
        return RiderContributionDisplayObject(
            name                                      = rider.name,
            pretty_concatenated_racing_cat_descriptor = RiderContributionDisplayObject.make_pretty_consolidated_racing_cat_descriptor(
                rider
            ),
            zwift_racing_score                        = rider.zwift_racing_score,
            zwift_zrs_cat                             = RiderContributionDisplayObject.calculate_zwift_racing_score_cat(rider),
            zwift_cat_open                            = RiderContributionDisplayObject.get_zwift_cat_open(rider),
            zwiftracingapp_pretty_cat_descriptor      = RiderContributionDisplayObject.make_pretty_zwiftracingapp_cat(rider),
            velo_zpftp_watts                          = rider.zwiftpower_ftp_watts,
            zwiftracingapp_zpFTP_wkg                  = RiderContributionDisplayObject.calculate_zwiftracingapp_zpFTP_wkg(rider),
            pretty_zwiftracingapp_zpFTP_wkg           = RiderContributionDisplayObject.make_pretty_zwiftracingapp_zpFTP_wkg(rider),
            p1_duration                               = contribution.position_1_duration,
            p1_wkg                                    = safe_divide(contribution.position_1_watts, rider.get_effective_weight_kg()),
            pretty_pull                               = RiderContributionDisplayObject.make_pretty_pull(rider, contribution),
            pretty_pull_comparison                    = RiderContributionDisplayObject.make_pretty_pull_comparison(rider, contribution),
            p1_ratio_to_1hr_w                         = safe_divide(contribution.position_1_watts, rider.get_1_hour_curvefit_watts()),
            p1_ratio_to_zwiftracingapp_zpFTP          = safe_divide(contribution.position_1_watts, rider.zwiftpower_ftp_watts),
            p1_w                                      = contribution.position_1_watts,
            p2_w                                      = contribution.position_2_watts,
            p3_w                                      = contribution.position_3_watts,
            p4_w                                      = contribution.position_4_watts,
            pretty_p1_2_3_4_w                         = RiderContributionDisplayObject.make_pretty_p1_2_3_4_w(
                contribution.position_1_watts,
                contribution.position_2_watts,
                contribution.position_3_watts,
                contribution.position_4_watts,
            ),
            curvefit_60_min_watts                     = rider.get_1_hour_curvefit_watts(),
            average_watts                             = contribution.average_watts,
            average_wkg                               = safe_divide(contribution.average_watts, rider.get_effective_weight_kg()),
            pretty_average_watts                      = RiderContributionDisplayObject.make_pretty_average_watts(rider, contribution),
            normalised_power_watts                    = contribution.normalized_watts,
            pretty_normalised_power_watts             = f"{round(contribution.normalized_watts)}w",
            intensity_factor                          = contribution.intensity_factor,
            pretty_intensity_factor                   = f"{round(100 * contribution.intensity_factor)}%",
            effort_constraint_violation_reason        = contribution.effort_constraint_violation_reason,
            pretty_effort_constraint_violation_reason = contribution.effort_constraint_violation_reason or "",
        )
        # fmt: on

    @staticmethod
    def from_rider_contribution_items(
        riders: dict[RiderComputeItem, RiderContributionItem],
    ) -> dict[RiderComputeItem, "RiderContributionDisplayObject"]:
        if not riders:
            return {}

        answer: dict[RiderComputeItem, RiderContributionDisplayObject] = defaultdict(RiderContributionDisplayObject)

        for rider, item in riders.items():
            rider_contribution_display_object = RiderContributionDisplayObject.from_rider_contribution_item(rider, item)
            answer[rider] = rider_contribution_display_object

        index = 1
        for contribution_display_object in answer.values():
            contribution_display_object.index = index
            index += 1

        return answer


@dataclass
class PacelinePlanDisplayObject:
    guid: str = ""
    display_caption_left_aligned: str = ""
    display_caption_right_aligned: str = ""
    algorithm_ran_to_completion: bool = False
    compute_iterations_performed_count: int = 0
    computational_time: float = 0.0
    exertion_intensity_constraint_used: float = 0.95  # Default to 95% of one hour power, can be overridden by caller
    calculated_average_speed_of_paceline_kph: float = 0.0
    calculated_dispersion_of_intensity_of_effort: float = 0.0
    rider_contributions_display_objects: dict[RiderComputeItem, RiderContributionDisplayObject] = field(
        default_factory=lambda: defaultdict(RiderContributionDisplayObject)
    )

    @staticmethod
    def from_paceline_plan_item(
        plan: PacelinePlanItem | None,
    ) -> "PacelinePlanDisplayObject":
        if plan is None:
            return PacelinePlanDisplayObject()

        rider_contributions_display_objects: dict[RiderComputeItem, RiderContributionDisplayObject] = (
            RiderContributionDisplayObject.from_rider_contribution_items(plan.rider_contributions)
            if plan.rider_contributions
            else defaultdict(RiderContributionDisplayObject)
        )

        # fmt: off
        answer = PacelinePlanDisplayObject(
            guid                                         = plan.guid,
            algorithm_ran_to_completion                  = plan.algorithm_ran_to_completion,
            compute_iterations_performed_count           = plan.compute_iterations_performed_count,
            computational_time                           = plan.computational_time,
            exertion_intensity_constraint_used           = plan.exertion_intensity_constraint_used,
            calculated_average_speed_of_paceline_kph     = plan.calculated_average_speed_of_paceline_kph,
            calculated_dispersion_of_intensity_of_effort = plan.calculated_dispersion_of_intensity_of_effort,
            rider_contributions_display_objects          = rider_contributions_display_objects,
        )
        # fmt: on
        return answer

    @staticmethod
    def from_paceline_plan_items(
        plans: list[PacelinePlanItem] | None,
    ) -> list["PacelinePlanDisplayObject"]:
        if not plans:
            return []
        return [PacelinePlanDisplayObject.from_paceline_plan_item(plan) for plan in plans]


@dataclass
class PacelinePlanCollectionDisplayObject:
    caption: str = ""
    total_rotation_sequences_examined: int = 0
    total_compute_iterations_performed: int = 0
    dict_of_plans: dict[PacelinePlanTypeEnum, PacelinePlanDisplayObject] = field(
        default_factory=lambda: defaultdict(PacelinePlanDisplayObject)
    )

    @staticmethod
    def from_paceline_plan_collection_item(
        plan_collection: "PacelinePlanCollectionItem | None",
    ) -> "PacelinePlanCollectionDisplayObject":
        """
        Factory method to create a display object for all paceline plans from a plan collection item.
        Missing plans will be present as empty PacelinePlanDisplayObject instances.
        """
        if plan_collection is None:
            return PacelinePlanCollectionDisplayObject()

        dict_of_plans: dict[PacelinePlanTypeEnum, PacelinePlanDisplayObject] = defaultdict(PacelinePlanDisplayObject)

        for plan_type in PacelinePlanTypeEnum:
            plan_item = plan_collection.dict_of_plans.get(plan_type)
            dict_of_plans[plan_type] = PacelinePlanDisplayObject.from_paceline_plan_item(plan_item)

        # fmt: off
        return PacelinePlanCollectionDisplayObject(
            total_rotation_sequences_examined  = plan_collection.total_rotation_sequences_examined,
            total_compute_iterations_performed = plan_collection.total_compute_iterations_performed,
            dict_of_plans                      = dict_of_plans,
        )
        # fmt: on


DICT_OF_CAPTION_PARTS_FOREACH_PACELINE_PLAN: dict[PacelinePlanTypeEnum, tuple[str, str]] = defaultdict(
    lambda: ("", ""),
    {
        PacelinePlanTypeEnum.THIRTY_SECOND_PULL: ("Scenario #1:", "THIRTY-SECOND PULLS"),
        PacelinePlanTypeEnum.SIXTY_SECOND_PULL: ("Scenario #2:", "ONE-MINUTE PULLS"),
        PacelinePlanTypeEnum.BALANCED_INTENSITY: ("Scenario #3:", "MOST BALANCED INTENSITY"),
        PacelinePlanTypeEnum.EVERYBODY_PULL_HARD: ("Scenario #4:", "HARD, EVERYBODY PULLS, NO-DROP"),
        PacelinePlanTypeEnum.FASTEST: ("Scenario #5:", "FASTEST (FULL-TEAM) "),
        PacelinePlanTypeEnum.FASTEST_STRONGEST_FIVE: ("Scenario #6:", "FASTEST (STRONGEST-FIVE) "),
        PacelinePlanTypeEnum.FASTEST_STRONGEST_FOUR: ("Scenario #7:", "FASTEST (STRONGEST-FOUR) "),
    },
)


def populate_title_for_paceline_plan(
    plan_type_enum: PacelinePlanTypeEnum,
    plan_display_object: PacelinePlanDisplayObject,
) -> None:
    caption_part_a, caption_part_b = DICT_OF_CAPTION_PARTS_FOREACH_PACELINE_PLAN[plan_type_enum]
    plan_display_object.display_caption_left_aligned = f"{caption_part_a} {caption_part_b} : {format_number_1dp(plan_display_object.calculated_average_speed_of_paceline_kph)}kph"


def populate_compute_statistics_for_paceline_plan(
    total_rotation_sequences_examined: int,
    plan_display_object: PacelinePlanDisplayObject,
) -> None:
    plan_display_object.display_caption_right_aligned = f"[sigma={format_number_1dp(100 * plan_display_object.calculated_dispersion_of_intensity_of_effort)}%  variations={total_rotation_sequences_examined}  compute={format_number_with_comma_separators(plan_display_object.computational_time)}sec  ID={first_n_chars(plan_display_object.guid, 3)}]"
