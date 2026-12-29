"""
Paceline Plan Generation and Analysis Tool for Cycling Teams

This module generates, analyzes, and exports detailed paceline plans for a specified cycling team,
focusing on exertion-constrained and optimal strategies for team time trial (TTT) scenarios.

Key Features:
- Loads and arranges rider data for a given team, supporting multiple rider selection and ordering strategies.
- Computes paceline plans under various pull durations (e.g., 30s, 60s) and exertion constraints.
- Generates advanced paceline solutions for full teams and reduced team sizes (e.g., strongest five or four riders).
- Applies combinatorial optimization to identify balanced, fastest, and high-intensity pacing strategies.
- Summarizes results in display objects and exports and uploads a consolidated HTML report.
"""

import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Any

from constants import DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PC, PULL_DURATION_OPTIONS_SEC
from jgh_azure_storage_service_client import AzureStorageServiceClient
from jgh_enums import PacelinePlanTypeEnum
from jgh_exceptions import AlertMessageError
from jgh_internet_helpers import throw_if_no_internet_connection
from jgh_path_helpers import throw_if_any_dirpath_invalid_or_not_exists, throw_if_any_filename_invalid
from jgh_read_write import write_text_with_html_file_extension
from jgh_string import capitalize_first_letter, make_pretty_count_of_bytes
from paceline_display_objects import (
    PacelineComputationReportDisplayObject,
    PackageOfPacelineComputationReportDisplayObject,
    populate_compute_statistics_for_pace_plan,
    populate_title_for_pace_plan,
)

# from jgh_formulae09 import (
#     populate_title_for_pace_plan,
#     populate_compute_statistics_for_pace_plan,
# )
from paceline_html_renderer import (
    format_paceline_plans_as_one_page_html_doc,
    make_filename_for_one_page_summary_html_doc,
)
from paceline_modelling_items import PacelineComputationReportItem, PacelineIngredientsItem
from paceline_physics_formulae import solve_for_safe_lower_bound_speed_to_kick_off_binary_search_algorithm_kph
from paceline_rotation_planning_formulae import (
    order_paceline_by_desired_order_of_riders,
    select_n_riders_at_the_top_of_the_list,
)
from paceline_solution_search_formulae import (
    generate_package_of_paceline_solutions,
    show_table_of_standard_proxy_speeds_for_all_riders,
    show_workload_suffix_message,
    solve_for_a_single_paceline_solution_complying_with_exertion_constraints_using_binary_search,
)
from repository_of_team_rosters import RepositoryOfTeamRosters
from rider_compute_dto import RiderComputeDTO, RiderComputeDtoListModel
from rider_compute_item import RiderComputeItem
from storage_config import (
    AZURE_ACCOUNTNAME_ZSUN,
    AZURE_BLOBNAME_RIDER_COMPUTE_DTO_LIST,
    AZURE_CONTAINERNAME_BRUTE,
    AZURE_CONTAINERNAME_ZSUN,
    DIRPATH_BRUTE_TTT_DOCS,
    DIRPATH_VISUAL_STUDIO_PYTHON_PROJECT,
    FILENAME_RIDER_COMPUTE_DTO_JSON_DICT,
)
from zwift_id_base import lookup_Items_by_ZwiftID


def _save_html_document_to_hard_drive(
    dir_path: Path,
    filename: str,
    hml_doc: str,
) -> Path:
    write_text_with_html_file_extension(dir_path, filename, hml_doc)
    file_path = Path(dir_path) / Path(filename)
    return file_path


async def _upload_text_to_blob_storage_in_azure(
    storage_account_name: str,
    container_name: str,
    blob_name: str,
    text: str,
) -> str:
    azure_client = AzureStorageServiceClient()
    url_of_uploaded_blob = await azure_client.upload_string_to_block_blob_async(
        storage_account_name,
        container_name,
        blob_name,
        text,
        True,
        False,
    )
    return url_of_uploaded_blob


# HEAP POWERFUL
async def generate_ttt_scenarios_with_brute(codeNameOfTeam: str) -> None:
    print("Tool starting")
    try:
        throw_if_any_dirpath_invalid_or_not_exists(
            [Path(DIRPATH_VISUAL_STUDIO_PYTHON_PROJECT), Path(DIRPATH_BRUTE_TTT_DOCS)]
        )
        throw_if_any_filename_invalid([FILENAME_RIDER_COMPUTE_DTO_JSON_DICT])

        _riderIDs: list[str] = RepositoryOfTeamRosters.get_IDs_of_riders_on_a_team(codeNameOfTeam)
        _intensity_factor = RepositoryOfTeamRosters.get_exertion_intensity_factor_for_team(codeNameOfTeam)

        # ===========================
        print(
            f"\nDownloading file from Azure\n   Account: {AZURE_ACCOUNTNAME_ZSUN}\n   Container: {AZURE_CONTAINERNAME_ZSUN}\n   Blob: {AZURE_BLOBNAME_RIDER_COMPUTE_DTO_LIST}"
        )
        # ===========================
        azure_client = AzureStorageServiceClient()

        blob_as_bytes: bytes = await azure_client.download_block_blob_as_bytes_async(
            AZURE_ACCOUNTNAME_ZSUN, AZURE_CONTAINERNAME_ZSUN, AZURE_BLOBNAME_RIDER_COMPUTE_DTO_LIST
        )
        blob_size = make_pretty_count_of_bytes(len(blob_as_bytes))
        print(f"downloaded : {blob_size}")

        blob_as_text = blob_as_bytes.decode("utf-8")
        something = json.loads(blob_as_text)
        list_of_RiderDTO: list[RiderComputeDTO] = RiderComputeDtoListModel.model_validate(something, strict=True).root
        list_of_RiderItem: list[RiderComputeItem] = RiderComputeItem.from_dataTransferObjects(list_of_RiderDTO)

        dict_of_RiderItem: dict[str, RiderComputeItem] = {
            rider_dataclasses.zwift_id: rider_dataclasses for rider_dataclasses in list_of_RiderItem
        }
        print(f"count of riders : {len(list_of_RiderDTO)}")
    except Exception as e:
        print(f"rider data not obtained.\n - Error message: {e}")
        return

    try:
        full_team_of_riders: list[RiderComputeItem] = lookup_Items_by_ZwiftID(
            _riderIDs, dict_of_RiderItem, RiderComputeItem
        )
        full_team_of_riders = RiderComputeItem.with_ttt_paceline_slots_assigned_to_repeated_riders(full_team_of_riders)
    except Exception as e:
        print(f"Team '{codeNameOfTeam}' not found:\n - Error message:\n - {e}")
        return

    riders = order_paceline_by_desired_order_of_riders(full_team_of_riders)
    show_table_of_standard_proxy_speeds_for_all_riders(riders)
    show_workload_suffix_message()

    # BRUTE_FOOTNOTES_HTML = read_text_from_path(Path(FILEPATH_OF_PACELINE_PLAN_FOOTNOTES_HTML))

    # ===========================
    print("\nTask #1: computing 1st scenario - 30_sec pull full team")
    # ===========================

    riders = order_paceline_by_desired_order_of_riders(full_team_of_riders)
    pull_periods_sec_as_list: list[float] = [30.0] * len(riders)
    paceline_ingredients = PacelineIngredientsItem(
        riders_list=riders,
        pull_speeds_kph=[
            solve_for_safe_lower_bound_speed_to_kick_off_binary_search_algorithm_kph(
                riders, DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PC
            )
        ]
        * len(riders),
        max_exertion_intensity_factor=_intensity_factor,
        sequence_of_pull_periods_sec=pull_periods_sec_as_list,
        slope_pc=DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PC,
    )
    report_30sec_plan: PacelineComputationReportItem = (
        solve_for_a_single_paceline_solution_complying_with_exertion_constraints_using_binary_search(
            paceline_ingredients
        )
    )
    report_30sec_plan_display_object = PacelineComputationReportDisplayObject.from_PacelineComputationReportItem(
        report_30sec_plan
    )
    populate_title_for_pace_plan(PacelinePlanTypeEnum.THIRTY_SEC_PULL, report_30sec_plan_display_object)
    populate_compute_statistics_for_pace_plan(1, report_30sec_plan_display_object)

    # ===========================
    # log_single_paceline_plan_as_pretty_table(report_30sec_plan_display_object)
    # filename = format_save_filename_for_document_of_single_paceline_plan(codeNameOfTeam, PacelinePlanTypeEnum.THIRTY_SEC_PULL)
    # html_doc = format_single_paceline_plan_as_html_document(report_30sec_plan_display_object, BRUTE_FOOTNOTES_HTML, True)
    # saved_file_path = save_html_document_to_hard_drive(Path(DIRPATH_BRUTE_TTT_DOCS), filename, html_doc)
    # print(f"\nPaceline plan saved to:\n{saved_file_path}\n")
    # ===========================

    # ===========================
    print("Task #2: computing 2nd scenario - 60_sec pull full team")
    # ===========================

    riders = order_paceline_by_desired_order_of_riders(full_team_of_riders)
    pull_periods_sec_as_list = [60.0] * len(riders)
    paceline_ingredients = PacelineIngredientsItem(
        riders_list=riders,
        pull_speeds_kph=[
            solve_for_safe_lower_bound_speed_to_kick_off_binary_search_algorithm_kph(
                riders, DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PC
            )
        ]
        * len(riders),
        max_exertion_intensity_factor=_intensity_factor,
        sequence_of_pull_periods_sec=pull_periods_sec_as_list,
        slope_pc=DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PC,
    )
    report_60sec_plan: PacelineComputationReportItem = (
        solve_for_a_single_paceline_solution_complying_with_exertion_constraints_using_binary_search(
            paceline_ingredients
        )
    )
    report_60sec_plan_display_object = PacelineComputationReportDisplayObject.from_PacelineComputationReportItem(
        report_60sec_plan
    )
    populate_title_for_pace_plan(PacelinePlanTypeEnum.SIXTY_SEC_PULL, report_60sec_plan_display_object)
    populate_compute_statistics_for_pace_plan(1, report_60sec_plan_display_object)

    # ===========================
    # log_single_paceline_plan_as_pretty_table(report_60sec_plan_display_object)
    # filename = format_save_filename_for_document_of_single_paceline_plan(codeNameOfTeam, PacelinePlanTypeEnum.SIXTY_SEC_PULL)
    # html_doc = format_single_paceline_plan_as_html_document(report_60sec_plan_display_object, BRUTE_FOOTNOTES_HTML, True)
    # saved_file_path = save_html_document_to_hard_drive(Path(DIRPATH_BRUTE_TTT_DOCS), filename, html_doc)
    # print(f"\nPaceline plan saved to:\n{saved_file_path}\n")
    # ===========================

    # ===========================
    print("Task #3: computing 3rd to 5th scenarios - full team")
    # ===========================
    riders = order_paceline_by_desired_order_of_riders(full_team_of_riders)
    pull_periods_sec_as_list = PULL_DURATION_OPTIONS_SEC
    ingredients: PacelineIngredientsItem = PacelineIngredientsItem(
        riders_list=riders,
        pull_speeds_kph=[
            solve_for_safe_lower_bound_speed_to_kick_off_binary_search_algorithm_kph(
                riders, DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PC
            )
        ]
        * len(riders),
        sequence_of_pull_periods_sec=pull_periods_sec_as_list,
        max_exertion_intensity_factor=_intensity_factor,
        slope_pc=DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PC,
    )
    package: Any = generate_package_of_paceline_solutions(ingredients)

    report_balanced_intensity_plan = package.dict_of_solutions[PacelinePlanTypeEnum.BALANCED_INTENSITY]
    report_balanced_intensity_plan_display_object = (
        PacelineComputationReportDisplayObject.from_PacelineComputationReportItem(report_balanced_intensity_plan)
    )
    populate_title_for_pace_plan(PacelinePlanTypeEnum.BALANCED_INTENSITY, report_balanced_intensity_plan_display_object)
    populate_compute_statistics_for_pace_plan(
        package.total_pull_sequences_examined, report_balanced_intensity_plan_display_object
    )

    report_everybody_pull_hard_plan = package.dict_of_solutions[PacelinePlanTypeEnum.EVERYBODY_PULL_HARD]
    report_everybody_pull_hard_plan_display_object = (
        PacelineComputationReportDisplayObject.from_PacelineComputationReportItem(report_everybody_pull_hard_plan)
    )
    populate_title_for_pace_plan(
        PacelinePlanTypeEnum.EVERYBODY_PULL_HARD, report_everybody_pull_hard_plan_display_object
    )
    populate_compute_statistics_for_pace_plan(
        package.total_pull_sequences_examined, report_everybody_pull_hard_plan_display_object
    )

    report_fastest_full_team_plan = package.dict_of_solutions[PacelinePlanTypeEnum.FASTEST]
    report_fastest_full_team_plan_display_object = (
        PacelineComputationReportDisplayObject.from_PacelineComputationReportItem(report_fastest_full_team_plan)
    )
    populate_title_for_pace_plan(PacelinePlanTypeEnum.FASTEST, report_fastest_full_team_plan_display_object)
    populate_compute_statistics_for_pace_plan(
        package.total_pull_sequences_examined, report_fastest_full_team_plan_display_object
    )

    # ===========================
    print("Task #4: computing 6th scenario - strongest five riders")
    # ===========================
    riders = order_paceline_by_desired_order_of_riders(full_team_of_riders)
    riders = select_n_riders_at_the_top_of_the_list(riders, 5)

    pull_periods_sec_as_list = PULL_DURATION_OPTIONS_SEC
    ingredients = PacelineIngredientsItem(
        riders_list=riders,
        pull_speeds_kph=[
            solve_for_safe_lower_bound_speed_to_kick_off_binary_search_algorithm_kph(
                riders, DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PC
            )
        ]
        * len(riders),
        sequence_of_pull_periods_sec=pull_periods_sec_as_list,
        max_exertion_intensity_factor=_intensity_factor,
        slope_pc=DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PC,
    )

    package = generate_package_of_paceline_solutions(ingredients)
    report_fastest_strongest_five_plan = package.dict_of_solutions[PacelinePlanTypeEnum.FASTEST]
    report_fastest_strongest_five_plan_display_object = (
        PacelineComputationReportDisplayObject.from_PacelineComputationReportItem(report_fastest_strongest_five_plan)
    )
    populate_title_for_pace_plan(
        PacelinePlanTypeEnum.FASTEST_STRONGEST_FIVE, report_fastest_strongest_five_plan_display_object
    )
    populate_compute_statistics_for_pace_plan(
        package.total_pull_sequences_examined, report_fastest_strongest_five_plan_display_object
    )

    # ===========================
    print("Task #5: computing 7th scenario - strongest four riders")
    # ===========================
    riders = order_paceline_by_desired_order_of_riders(full_team_of_riders)
    riders = select_n_riders_at_the_top_of_the_list(riders, 4)

    pull_periods_sec_as_list = PULL_DURATION_OPTIONS_SEC
    ingredients = PacelineIngredientsItem(
        riders_list=riders,
        pull_speeds_kph=[
            solve_for_safe_lower_bound_speed_to_kick_off_binary_search_algorithm_kph(
                riders, DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PC
            )
        ]
        * len(riders),
        sequence_of_pull_periods_sec=pull_periods_sec_as_list,
        max_exertion_intensity_factor=_intensity_factor,
        slope_pc=DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PC,
    )
    package = generate_package_of_paceline_solutions(ingredients)
    report_fastest_strongest_four_plan = package.dict_of_solutions[PacelinePlanTypeEnum.FASTEST]
    report_fastest_strongest_four_plan_display_object = (
        PacelineComputationReportDisplayObject.from_PacelineComputationReportItem(report_fastest_strongest_four_plan)
    )
    populate_title_for_pace_plan(
        PacelinePlanTypeEnum.FASTEST_STRONGEST_FOUR, report_fastest_strongest_four_plan_display_object
    )
    populate_compute_statistics_for_pace_plan(
        package.total_pull_sequences_examined, report_fastest_strongest_four_plan_display_object
    )

    # ===========================
    print("Task #6: publishing to html doc")
    # ===========================

    package_report_optimised_plans_displayobject = PackageOfPacelineComputationReportDisplayObject()

    # gather all the display objects into the dict of solution display objects
    package_report_optimised_plans_displayobject.solutions[PacelinePlanTypeEnum.THIRTY_SEC_PULL] = (
        report_30sec_plan_display_object
    )
    package_report_optimised_plans_displayobject.solutions[PacelinePlanTypeEnum.SIXTY_SEC_PULL] = (
        report_60sec_plan_display_object
    )
    package_report_optimised_plans_displayobject.solutions[PacelinePlanTypeEnum.BALANCED_INTENSITY] = (
        report_balanced_intensity_plan_display_object
    )
    package_report_optimised_plans_displayobject.solutions[PacelinePlanTypeEnum.EVERYBODY_PULL_HARD] = (
        report_everybody_pull_hard_plan_display_object
    )
    package_report_optimised_plans_displayobject.solutions[PacelinePlanTypeEnum.FASTEST] = (
        report_fastest_full_team_plan_display_object
    )
    package_report_optimised_plans_displayobject.solutions[PacelinePlanTypeEnum.FASTEST_STRONGEST_FIVE] = (
        report_fastest_strongest_five_plan_display_object
    )
    package_report_optimised_plans_displayobject.solutions[PacelinePlanTypeEnum.FASTEST_STRONGEST_FOUR] = (
        report_fastest_strongest_four_plan_display_object
    )

    package_report_optimised_plans_displayobject.caption = f"TTT scenarios for {capitalize_first_letter(codeNameOfTeam)} : Constant gradient = {DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PC}% : Intensity factor limit = {_intensity_factor}"
    package_report_optimised_plans_displayobject.total_pull_sequences_examined = 999  # dummy value. not currently used
    package_report_optimised_plans_displayobject.total_compute_iterations_performed = (
        99999  # dummy value. not currently used
    )

    html_file_and_blob_name = f"{make_filename_for_one_page_summary_html_doc(codeNameOfTeam)}"

    summary_html_doc = format_paceline_plans_as_one_page_html_doc(package_report_optimised_plans_displayobject)
    saved_file_path = _save_html_document_to_hard_drive(
        Path(DIRPATH_BRUTE_TTT_DOCS), html_file_and_blob_name, summary_html_doc
    )

    print(f"\nDistributing paceline scenarios HTML document:\n Name : {html_file_and_blob_name}")
    url_of_uploaded_blob = await _upload_text_to_blob_storage_in_azure(
        AZURE_ACCOUNTNAME_ZSUN, AZURE_CONTAINERNAME_BRUTE, html_file_and_blob_name, summary_html_doc
    )
    print(f" URL : {url_of_uploaded_blob}")
    print(f" PATH : {saved_file_path}")


if __name__ == "__main__":
    from jgh_logging import log_event, setup_json_logging
    from storage_config import DIRPATH_LOGGING

    setup_json_logging(DIRPATH_LOGGING)
    logger = logging.getLogger()

    try:
        codeNameOfTeam = "rangers"

        start_time = time.time()
        throw_if_no_internet_connection()
        asyncio.run(generate_ttt_scenarios_with_brute(codeNameOfTeam))
        end_time = time.time()

        success_msg = f"Success: Main execution completed successfully in {end_time - start_time:.2f} seconds. All tests executed without error."
        log_event(logger, message=success_msg, level=logging.INFO)
        print(f"\n{success_msg}\n")
    except AlertMessageError as alert_err:
        log_event(logger, message=alert_err.message, level=logging.INFO, exception=alert_err)
        print(f"{alert_err.message}\n")
    except Exception as ex:
        log_event(
            logger, message=f"Unhandled Exception: {ex}", level=logging.ERROR, exception=ex
        )  # Pass the original exception object
        print(f"Unhandled Exception: {ex}\n\nPlease check the logs for details.\n\nDirpath: {DIRPATH_LOGGING}\n")
