from pathlib import Path

from application_exceptions import AlertMessageError
from repository_of_team_rosters import RepositoryOfTeamRosters
from storage_config import DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES
from zwiftid_named_file_reader import read_zwiftpower_90_day_best_watts_dto_files_to_item_dict_sync
from zwiftpower_90_day_best_watts_item import (
    SELECTED_ZWIFTPOWER_GRAPH_WINDOW_KEY,
    ZwiftPower90DayBestWattsItem,
)


def validate_that_riders_are_on_team_in_repository(zwift_ids: list[str], team_name: str) -> None:
    team_member_zwift_ids = RepositoryOfTeamRosters.get_unique_zwift_ids_of_riders_on_a_team(team_name)
    for rider_zwift_id in zwift_ids:
        if rider_zwift_id not in team_member_zwift_ids:
            raise AlertMessageError(
                f"You made a boo-boo. Rider {rider_zwift_id} is not on team '{team_name}'. Team members: {list(team_member_zwift_ids)}"
            )


def load_zwiftpower_90_day_best_watts_for_team(team_name: str) -> dict[str, ZwiftPower90DayBestWattsItem]:
    team_member_zwift_ids: list[str] = RepositoryOfTeamRosters.get_unique_zwift_ids_of_riders_on_a_team(team_name)
    item_dict = read_zwiftpower_90_day_best_watts_dto_files_to_item_dict_sync(
        Path(DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES), team_member_zwift_ids
    )
    print(
        f"\nRead {len(item_dict)} ZwiftPower {SELECTED_ZWIFTPOWER_GRAPH_WINDOW_KEY}-best power graph files for team {team_name}.\n"
    )
    return item_dict


def validate_that_riders_have_zwiftpower_90_day_best_watts(
    zwift_ids: list[str], zwiftpower_90_day_best_watts_by_zwift_id: dict[str, ZwiftPower90DayBestWattsItem]
) -> None:
    for rider_zwift_id in zwift_ids:
        if rider_zwift_id not in zwiftpower_90_day_best_watts_by_zwift_id:
            raise AlertMessageError(
                f"Oh oh! No ZwiftPower {SELECTED_ZWIFTPOWER_GRAPH_WINDOW_KEY}-best power graph was loaded for rider {rider_zwift_id}."
            )


def get_rider_nick_name_from_zwift_id(team_name: str, zwift_id: str) -> str:
    nick_name = RepositoryOfTeamRosters.get_rider_nick_name(team_name, zwift_id)
    return nick_name
