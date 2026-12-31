"""
Paceline Plan Generation and Analysis Tool for Cycling Teams

This module generates, analyzes, and exports detailed paceline plans for a specified cycling team,
focusing on exertion-constrained and optimal strategies for team time trial (TTT) scenarios.

Key Features:
- Loads and arranges rider data for a given team, supporting multiple rider selection and ordering strategies.
- Computes paceline plans under various pull durations (e.g., 30s, 60s) and exertion constraints.
- Generates advanced paceline plans for full teams and reduced team sizes (e.g., strongest five or four riders).
- Applies combinatorial optimization to identify balanced, fastest, and high-intensity pacing strategies.
- Summarizes results in display objects and exports and uploads a consolidated HTML report.
"""

import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Any

from cycling_physics_constants import DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PERCENT
from jgh_azure_storage_service_client import AzureStorageServiceClient
from jgh_exceptions import AlertMessageError
from jgh_internet_helpers import throw_if_no_internet_connection
from jgh_path_helpers import throw_if_any_dirpath_invalid_or_not_exists, throw_if_any_filename_invalid
from jgh_read_write import write_text_with_html_file_extension
from jgh_string import capitalize_first_letter, make_pretty_count_of_bytes
from paceline_constants import ALLOWED_PULL_DURATIONS_SECONDS
from paceline_display_objects import (
    PacelinePlanCollectionDisplayObject,
    PacelinePlanDisplayObject,
    populate_compute_statistics_for_paceline_plan,
    populate_title_for_paceline_plan,
)
from paceline_html_renderer import (
    format_paceline_plans_as_one_page_html_doc,
    make_filename_for_one_page_summary_html_doc,
)
from paceline_modelling_items import PacelineIngredientsItem, PacelinePlanItem
from paceline_physics_formulae import solve_for_safe_lower_bound_speed_to_kick_off_binary_search_algorithm_kph
from paceline_plan_search_formulae import (
    generate_paceline_plan_collection,
    show_table_of_30sec_pull_and_one_hour_solo_speeds_for_all_riders,
    show_workload_suffix_message,
    solve_for_a_single_paceline_plan_complying_with_exertion_constraints_using_binary_search,
)
from paceline_plan_type_enum import PacelinePlanTypeEnum
from paceline_rider_entry_formulae import with_paceline_repeat_entry_indexes_assigned_to_repeated_riders
from paceline_rotation_planning_formulae import (
    order_paceline_by_desired_order_of_riders,
    select_n_riders_at_the_top_of_the_list,
)
from repository_of_team_rosters import RepositoryOfTeamRosters
from rider_compute_dto import RiderComputeDTO, RiderComputeDtoListModel
from rider_compute_item import RiderComputeItem
from storage_config import (
    AZURE_ACCOUNTNAME_ZSUN,
    AZURE_BLOBNAME_RIDER_COMPUTE_DTO_LIST,
    AZURE_CONTAINERNAME_ZSUN,
    DIRPATH_VISUAL_STUDIO_PYTHON_PROJECT,
    FILENAME_RIDER_COMPUTE_DTO_JSON_DICT,
    FILEPATH_AZURE_CONNECTION_STRINGS,
)
from team_exertion_intensity_factors import get_exertion_intensity_factor_for_team
from team_time_trial_storage_config import (
    AZURE_CONTAINERNAME_TEAM_TIME_TRIAL_PLANS,
    DIRPATH_TEAM_TIME_TRIAL_PUBLIC_DOCUMENTS,
)
from zwift_id_base import lookup_items_by_zwift_id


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
    azure_client = AzureStorageServiceClient(Path(FILEPATH_AZURE_CONNECTION_STRINGS))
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
async def generate_team_time_trial_scenarios(team_name: str) -> None:
    print("Tool starting")
    try:
        throw_if_any_dirpath_invalid_or_not_exists(
            [Path(DIRPATH_VISUAL_STUDIO_PYTHON_PROJECT), Path(DIRPATH_TEAM_TIME_TRIAL_PUBLIC_DOCUMENTS)]
        )
        throw_if_any_filename_invalid([FILENAME_RIDER_COMPUTE_DTO_JSON_DICT])

        _rider_zwift_ids: list[str] = RepositoryOfTeamRosters.get_zwift_ids_of_riders_on_a_team(team_name)
        _intensity_factor = get_exertion_intensity_factor_for_team(team_name)

        # ===========================
        print(
            f"\nDownloading file from Azure\n   Account: {AZURE_ACCOUNTNAME_ZSUN}\n   Container: {AZURE_CONTAINERNAME_ZSUN}\n   Blob: {AZURE_BLOBNAME_RIDER_COMPUTE_DTO_LIST}"
        )
        # ===========================
        azure_client = AzureStorageServiceClient(Path(FILEPATH_AZURE_CONNECTION_STRINGS))

        blob_as_bytes: bytes = await azure_client.download_block_blob_as_bytes_async(
            AZURE_ACCOUNTNAME_ZSUN, AZURE_CONTAINERNAME_ZSUN, AZURE_BLOBNAME_RIDER_COMPUTE_DTO_LIST
        )
        blob_size = make_pretty_count_of_bytes(len(blob_as_bytes))
        print(f"downloaded : {blob_size}")

        blob_as_text = blob_as_bytes.decode("utf-8")
        something = json.loads(blob_as_text)
        list_of_rider_dto: list[RiderComputeDTO] = RiderComputeDtoListModel.model_validate(something, strict=True).root
        list_of_rider_item: list[RiderComputeItem] = RiderComputeItem.from_dataTransferObjects(list_of_rider_dto)

        dict_of_rider_item: dict[str, RiderComputeItem] = {
            rider_dataclasses.zwift_id: rider_dataclasses for rider_dataclasses in list_of_rider_item
        }
        print(f"count of riders : {len(list_of_rider_dto)}")
    except Exception as e:
        print(f"rider data not obtained.\n - Error message: {e}")
        return

    try:
        full_team_of_riders: list[RiderComputeItem] = lookup_items_by_zwift_id(
            _rider_zwift_ids, dict_of_rider_item, RiderComputeItem
        )
        full_team_of_riders = with_paceline_repeat_entry_indexes_assigned_to_repeated_riders(full_team_of_riders)
    except Exception as e:
        print(f"Team '{team_name}' not found:\n - Error message:\n - {e}")
        return

    riders = order_paceline_by_desired_order_of_riders(full_team_of_riders)
    show_table_of_30sec_pull_and_one_hour_solo_speeds_for_all_riders(riders)
    show_workload_suffix_message()

    # ===========================
    print("\nTask #1: computing 1st scenario - 30_sec pull full team")
    # ===========================

    riders = order_paceline_by_desired_order_of_riders(full_team_of_riders)
    pull_durations_seconds: list[float] = [30.0] * len(riders)
    paceline_ingredients = PacelineIngredientsItem(
        riders_list=riders,
        pull_speeds_kph=[
            solve_for_safe_lower_bound_speed_to_kick_off_binary_search_algorithm_kph(
                riders, DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PERCENT
            )
        ]
        * len(riders),
        max_exertion_intensity_factor=_intensity_factor,
        pull_durations_seconds=pull_durations_seconds,
        slope_percent=DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PERCENT,
    )
    plan_30sec: PacelinePlanItem = (
        solve_for_a_single_paceline_plan_complying_with_exertion_constraints_using_binary_search(paceline_ingredients)
    )
    plan_30sec_display_object = PacelinePlanDisplayObject.from_paceline_plan_item(plan_30sec)
    populate_title_for_paceline_plan(PacelinePlanTypeEnum.THIRTY_SECOND_PULL, plan_30sec_display_object)
    populate_compute_statistics_for_paceline_plan(1, plan_30sec_display_object)

    # ===========================
    print("Task #2: computing 2nd scenario - 60_sec pull full team")
    # ===========================

    riders = order_paceline_by_desired_order_of_riders(full_team_of_riders)
    pull_durations_seconds = [60.0] * len(riders)
    paceline_ingredients = PacelineIngredientsItem(
        riders_list=riders,
        pull_speeds_kph=[
            solve_for_safe_lower_bound_speed_to_kick_off_binary_search_algorithm_kph(
                riders, DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PERCENT
            )
        ]
        * len(riders),
        max_exertion_intensity_factor=_intensity_factor,
        pull_durations_seconds=pull_durations_seconds,
        slope_percent=DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PERCENT,
    )
    plan_60sec: PacelinePlanItem = (
        solve_for_a_single_paceline_plan_complying_with_exertion_constraints_using_binary_search(paceline_ingredients)
    )
    plan_60sec_display_object = PacelinePlanDisplayObject.from_paceline_plan_item(plan_60sec)
    populate_title_for_paceline_plan(PacelinePlanTypeEnum.SIXTY_SECOND_PULL, plan_60sec_display_object)
    populate_compute_statistics_for_paceline_plan(1, plan_60sec_display_object)

    # ===========================
    print("Task #3: computing 3rd to 5th scenarios - full team")
    # ===========================
    riders = order_paceline_by_desired_order_of_riders(full_team_of_riders)
    pull_durations_seconds = ALLOWED_PULL_DURATIONS_SECONDS
    ingredients: PacelineIngredientsItem = PacelineIngredientsItem(
        riders_list=riders,
        pull_speeds_kph=[
            solve_for_safe_lower_bound_speed_to_kick_off_binary_search_algorithm_kph(
                riders, DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PERCENT
            )
        ]
        * len(riders),
        pull_durations_seconds=pull_durations_seconds,
        max_exertion_intensity_factor=_intensity_factor,
        slope_percent=DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PERCENT,
    )
    plan_collection: Any = generate_paceline_plan_collection(ingredients)

    plan_balanced_intensity = plan_collection.dict_of_plans[PacelinePlanTypeEnum.BALANCED_INTENSITY]
    plan_balanced_intensity_display_object = PacelinePlanDisplayObject.from_paceline_plan_item(plan_balanced_intensity)
    populate_title_for_paceline_plan(PacelinePlanTypeEnum.BALANCED_INTENSITY, plan_balanced_intensity_display_object)
    populate_compute_statistics_for_paceline_plan(
        plan_collection.total_rotation_sequences_examined, plan_balanced_intensity_display_object
    )

    plan_everybody_pull_hard = plan_collection.dict_of_plans[PacelinePlanTypeEnum.EVERYBODY_PULL_HARD]
    plan_everybody_pull_hard_display_object = PacelinePlanDisplayObject.from_paceline_plan_item(
        plan_everybody_pull_hard
    )
    populate_title_for_paceline_plan(PacelinePlanTypeEnum.EVERYBODY_PULL_HARD, plan_everybody_pull_hard_display_object)
    populate_compute_statistics_for_paceline_plan(
        plan_collection.total_rotation_sequences_examined, plan_everybody_pull_hard_display_object
    )

    plan_fastest_full_team = plan_collection.dict_of_plans[PacelinePlanTypeEnum.FASTEST]
    plan_fastest_full_team_display_object = PacelinePlanDisplayObject.from_paceline_plan_item(plan_fastest_full_team)
    populate_title_for_paceline_plan(PacelinePlanTypeEnum.FASTEST, plan_fastest_full_team_display_object)
    populate_compute_statistics_for_paceline_plan(
        plan_collection.total_rotation_sequences_examined, plan_fastest_full_team_display_object
    )

    # ===========================
    print("Task #4: computing 6th scenario - strongest five riders")
    # ===========================
    riders = order_paceline_by_desired_order_of_riders(full_team_of_riders)
    riders = select_n_riders_at_the_top_of_the_list(riders, 5)

    pull_durations_seconds = ALLOWED_PULL_DURATIONS_SECONDS
    ingredients = PacelineIngredientsItem(
        riders_list=riders,
        pull_speeds_kph=[
            solve_for_safe_lower_bound_speed_to_kick_off_binary_search_algorithm_kph(
                riders, DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PERCENT
            )
        ]
        * len(riders),
        pull_durations_seconds=pull_durations_seconds,
        max_exertion_intensity_factor=_intensity_factor,
        slope_percent=DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PERCENT,
    )

    plan_collection = generate_paceline_plan_collection(ingredients)
    plan_fastest_strongest_five = plan_collection.dict_of_plans[PacelinePlanTypeEnum.FASTEST]
    plan_fastest_strongest_five_display_object = PacelinePlanDisplayObject.from_paceline_plan_item(
        plan_fastest_strongest_five
    )
    populate_title_for_paceline_plan(
        PacelinePlanTypeEnum.FASTEST_STRONGEST_FIVE, plan_fastest_strongest_five_display_object
    )
    populate_compute_statistics_for_paceline_plan(
        plan_collection.total_rotation_sequences_examined, plan_fastest_strongest_five_display_object
    )

    # ===========================
    print("Task #5: computing 7th scenario - strongest four riders")
    # ===========================
    riders = order_paceline_by_desired_order_of_riders(full_team_of_riders)
    riders = select_n_riders_at_the_top_of_the_list(riders, 4)

    pull_durations_seconds = ALLOWED_PULL_DURATIONS_SECONDS
    ingredients = PacelineIngredientsItem(
        riders_list=riders,
        pull_speeds_kph=[
            solve_for_safe_lower_bound_speed_to_kick_off_binary_search_algorithm_kph(
                riders, DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PERCENT
            )
        ]
        * len(riders),
        pull_durations_seconds=pull_durations_seconds,
        max_exertion_intensity_factor=_intensity_factor,
        slope_percent=DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PERCENT,
    )
    plan_collection = generate_paceline_plan_collection(ingredients)
    plan_fastest_strongest_four = plan_collection.dict_of_plans[PacelinePlanTypeEnum.FASTEST]
    plan_fastest_strongest_four_display_object = PacelinePlanDisplayObject.from_paceline_plan_item(
        plan_fastest_strongest_four
    )
    populate_title_for_paceline_plan(
        PacelinePlanTypeEnum.FASTEST_STRONGEST_FOUR, plan_fastest_strongest_four_display_object
    )
    populate_compute_statistics_for_paceline_plan(
        plan_collection.total_rotation_sequences_examined, plan_fastest_strongest_four_display_object
    )

    # ===========================
    print("Task #6: publishing to html doc")
    # ===========================

    plan_collection_display_object = PacelinePlanCollectionDisplayObject()

    # gather all the display objects into the dict of plan display objects
    plan_collection_display_object.dict_of_plans[PacelinePlanTypeEnum.THIRTY_SECOND_PULL] = plan_30sec_display_object
    plan_collection_display_object.dict_of_plans[PacelinePlanTypeEnum.SIXTY_SECOND_PULL] = plan_60sec_display_object
    plan_collection_display_object.dict_of_plans[PacelinePlanTypeEnum.BALANCED_INTENSITY] = (
        plan_balanced_intensity_display_object
    )
    plan_collection_display_object.dict_of_plans[PacelinePlanTypeEnum.EVERYBODY_PULL_HARD] = (
        plan_everybody_pull_hard_display_object
    )
    plan_collection_display_object.dict_of_plans[PacelinePlanTypeEnum.FASTEST] = plan_fastest_full_team_display_object
    plan_collection_display_object.dict_of_plans[PacelinePlanTypeEnum.FASTEST_STRONGEST_FIVE] = (
        plan_fastest_strongest_five_display_object
    )
    plan_collection_display_object.dict_of_plans[PacelinePlanTypeEnum.FASTEST_STRONGEST_FOUR] = (
        plan_fastest_strongest_four_display_object
    )

    plan_collection_display_object.caption = f"TTT scenarios for {capitalize_first_letter(team_name)} : Constant gradient = {DEFAULT_SLOPE_FOR_ALL_PACELINE_CALCULATIONS_PERCENT}% : Intensity factor limit = {_intensity_factor}"
    plan_collection_display_object.total_rotation_sequences_examined = 999  # dummy value. not currently used
    plan_collection_display_object.total_compute_iterations_performed = 99999  # dummy value. not currently used

    html_file_and_blob_name = f"{make_filename_for_one_page_summary_html_doc(team_name)}"

    summary_html_doc = format_paceline_plans_as_one_page_html_doc(plan_collection_display_object)
    saved_file_path = _save_html_document_to_hard_drive(
        Path(DIRPATH_TEAM_TIME_TRIAL_PUBLIC_DOCUMENTS), html_file_and_blob_name, summary_html_doc
    )

    print(f"\nDistributing paceline scenarios HTML document:\n Name : {html_file_and_blob_name}")
    url_of_uploaded_blob = await _upload_text_to_blob_storage_in_azure(
        AZURE_ACCOUNTNAME_ZSUN, AZURE_CONTAINERNAME_TEAM_TIME_TRIAL_PLANS, html_file_and_blob_name, summary_html_doc
    )
    print(f" URL : {url_of_uploaded_blob}")
    print(f" PATH : {saved_file_path}")


if __name__ == "__main__":
    from jgh_logging import log_event, setup_json_logging
    from storage_config import DIRPATH_LOGGING

    setup_json_logging(DIRPATH_LOGGING)
    logger = logging.getLogger()

    try:
        team_name = "rangers"

        start_time = time.time()
        throw_if_no_internet_connection()
        asyncio.run(generate_team_time_trial_scenarios(team_name))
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
