import logging
import time

from tabulate import tabulate

from brute07_analyse_sprint_curve_fit import (
    validate_dirpaths_and_filenames,
)
from jgh_exceptions import AlertMessageError
from jgh_logging import log_event, setup_json_logging
from jgh_string import format_seconds_to_hh_mm_ss
from repository_of_riders import RepositoryOfRiders
from rider_compute_item import RiderComputeItem
from storage_config import (
    DIRPATH_LOGGING,
    DIRPATH_TEAM_MEMBER_DTO,
    DIRPATH_ZWIFT_FILES,
    DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES,
    DIRPATH_ZWIFTRACINGAPP_FILES,
    FILENAME_TEAM_MEMBER_DTO_JSON_LIST,
)

SAVE_FILENAME_STEM = "montonicity_of_combined_curve_fit_analysis"

TRANSITION_TABLE_HEADERS = ["Rider", "Delta Sprint->CP W' (w)", "Delta CP W'->Endurance (w)"]


def load_rider_compute_items_and_names_of_active_racers() -> tuple[dict[str, RiderComputeItem], dict[str, str]]:
    start_time = time.time()
    rider_repository: RepositoryOfRiders = RepositoryOfRiders()
    rider_repository.populate_repository(
        None,
        DIRPATH_ZWIFT_FILES,
        DIRPATH_ZWIFTRACINGAPP_FILES,
        DIRPATH_ZWIFTPOWER_90_DAY_BEST_FILES,
        DIRPATH_TEAM_MEMBER_DTO,
        FILENAME_TEAM_MEMBER_DTO_JSON_LIST,
        None,
    )
    elapsed = time.time() - start_time
    print(f"\nrider_repository populated in: {format_seconds_to_hh_mm_ss(elapsed)}")
    print(f"ended up with {rider_repository.get_count_of_RiderComputeItems()} active racers.")

    active_racers = rider_repository.get_dict_of_RiderComputeItem_by_ids(None)
    zwiftIDs_of_active_racers: list[str] = list(active_racers.keys())
    names_by_zwiftID: dict[str, str] = {zwiftID: item.name for zwiftID, item in active_racers.items()}

    # An empty ID list would make the repository return every rider, not none
    if not zwiftIDs_of_active_racers:
        return {}, names_by_zwiftID

    return rider_repository.get_dict_of_RiderComputeItem_by_ids(zwiftIDs_of_active_racers), names_by_zwiftID


def find_transition_from_sprint_to_cp_wprime_watts(all_riders: list[RiderComputeItem]) -> list[RiderComputeItem]:
    """Largest problems first. A positive answer is non-monotonic and therefore serious problem."""
    non_monotonic_rinders = [
        r for r in all_riders if r.get_delta_across_transition_from_sprint_to_cp_wprime_watts() > 0
    ]
    return sorted(
        non_monotonic_rinders,
        key=lambda r: r.get_delta_across_transition_from_sprint_to_cp_wprime_watts(),
        reverse=False,
    )
    # return sorted(all_riders, key=lambda r: r.get_delta_across_transition_from_sprint_to_cp_wprime_watts(), reverse=False)[:20]


def find_transition_from_cp_wprime_to_endurance_watts(all_riders: list[RiderComputeItem]) -> list[RiderComputeItem]:
    """Largest problems first. A positive answer is non-monotonic and therefore serious problem."""
    non_monotonic_rinders = [
        r for r in all_riders if r.get_delta_across_transition_from_cp_wprime_to_endurance_watts() > 0
    ]
    return sorted(
        non_monotonic_rinders,
        key=lambda r: r.get_delta_across_transition_from_cp_wprime_to_endurance_watts(),
        reverse=False,
    )
    # return sorted(all_riders, key=lambda r: r.get_delta_across_transition_from_cp_wprime_to_endurance_watts(), reverse=False)[:20]


def format_transitions_table(riders: list[RiderComputeItem]) -> str:
    """Tabulate the riders in the order given."""
    table: list[list[object]] = [
        [
            rider.name,
            f"{round(rider.get_delta_across_transition_from_sprint_to_cp_wprime_watts(), 1)}",
            f"{round(rider.get_delta_across_transition_from_cp_wprime_to_endurance_watts(), 1)}",
        ]
        for rider in riders
    ]
    return tabulate(table, headers=TRANSITION_TABLE_HEADERS, tablefmt="plain", disable_numparse=True)


def print_all_transitions_from_sprint_to_cp_wprime(riders: list[RiderComputeItem]) -> None:
    """Print the riders in the order given."""
    print("\n\nRiders with non-monotonic transitions from Sprint to CP W' (Watts) (>0 is bad):")
    if len(riders) == 0:
        print("Success! No riders found with non-monotonic transitions from Sprint to CP W' (Watts).")
    else:
        print(f"Found {len(riders)} riders with non-monotonic transitions from Sprint to CP W' (Watts).")
        print(format_transitions_table(riders))


def print_all_transitions_from_cp_wprime_to_endurance(riders: list[RiderComputeItem]) -> None:
    """Print the riders in the order given."""
    print("\n\nRiders with non-monotonic transitions from CP W' to Endurance (Watts) (>0 is bad):")
    if len(riders) == 0:
        print("Success! No riders found with non-monotonic transitions from CP W' to Endurance (Watts).")
    else:
        print(f"Found {len(riders)} riders with non-monotonic transitions from CP W' to Endurance (Watts).")
        print(format_transitions_table(riders))


def main() -> None:
    """
    Main function to run the monotonicty anlysis for the combined curve fit.
    """
    validate_dirpaths_and_filenames()
    dict_of_compute_items_by_zwiftID, _names_by_zwiftID = load_rider_compute_items_and_names_of_active_racers()
    list_of_compute_items = list(dict_of_compute_items_by_zwiftID.values())

    print(
        f"\nWorking. Evaluating monotonicty for {len(dict_of_compute_items_by_zwiftID)} riders. This will take a while..."
    )
    print_all_transitions_from_sprint_to_cp_wprime(
        find_transition_from_sprint_to_cp_wprime_watts(list_of_compute_items)
    )
    print_all_transitions_from_cp_wprime_to_endurance(
        find_transition_from_cp_wprime_to_endurance_watts(list_of_compute_items)
    )


# main runner
if __name__ == "__main__":
    import logging

    from jgh_exceptions import AlertMessageError
    from jgh_logging import log_event, setup_json_logging
    from storage_config import DIRPATH_LOGGING

    setup_json_logging(DIRPATH_LOGGING)
    logger = logging.getLogger()

    try:
        start_time = time.time()
        main()
        end_time = time.time()
        success_msg = f"Success: main execution completed successfully in {end_time - start_time:.2f} seconds."
        log_event(logger, message=success_msg, level=logging.INFO)
        print(f"\n{success_msg}\n")
    except AlertMessageError as alert_err:
        log_event(logger, message=alert_err.message, level=logging.INFO, exception=alert_err)
        print(f"\n{alert_err.message}\n")
    except Exception as ex:
        log_event(
            logger, message=f"Unhandled Exception: {ex}", level=logging.ERROR, exception=ex
        )  # Pass the original exception object
        print(f"\nUnhandled Exception: {ex}\n\nPlease check the logs for details.\n\nDirpath: {DIRPATH_LOGGING}\n\n")
